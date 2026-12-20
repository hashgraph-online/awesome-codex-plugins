#!/usr/bin/env python3
"""Bounded evidence staging, not a transcription engine or echo updater.
Use an agent to prepare the request; do not expose JSON requirements to beginners.
"""
import argparse
import datetime as dt
import hashlib
import html
from html.parser import HTMLParser
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

MAX_BYTES = 8 * 1024 * 1024
MAX_TEXT = 120000
MAX_PAGES = 20


def capabilities():
    return {
        'python': sys.executable,
        'pdf_text': bool(importlib.util.find_spec('pypdf')),
        'pdf_page_preparation': bool(shutil.which('pdftoppm')),
        'image_ocr_candidate': 'tesseract' if shutil.which('tesseract') else ('macos_vision' if sys.platform == 'darwin' and shutil.which('cc') else ('windows_ocr' if sys.platform == 'win32' and shutil.which('powershell') else None)),
        'video_probe': bool(shutil.which('ffprobe')),
        'video_frame_preparation': bool(shutil.which('ffmpeg')),
        'audio_transcription': False,
        'audio_delivery_analysis': False,
        'youtube_direct_caption_download': False,
        'host_connectors': 'Discover separately in the current agent session; not detectable from this CLI.',
        'note': 'Detected executables are candidates, not proof of successful extraction. No model downloads or paid services.'
    }


def canonical(locator):
    if re.match(r'^https?://', locator):
        return locator  # Exact URL scope, including query. Do not widen to a domain.
    return str(Path(locator).expanduser().resolve())


def allowed(request, locator):
    mode = request.get('source_policy')
    if mode not in ('public', 'supplied-only', 'supplied-plus-public'):
        raise ValueError('Choose a valid source policy')
    restricted = mode == 'supplied-only' or request.get('person_type') == 'private'
    if restricted and canonical(locator) not in {canonical(x) for x in request.get('allowed_sources', [])}:
        raise PermissionError('Source is outside the explicitly supplied or authorized scope')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url, request, events=None):
    """At most three requests including redirects. No login, cookie import or hidden endpoint."""
    opener = urllib.request.build_opener(NoRedirect())
    events = [] if events is None else events
    for attempt in range(3):
        allowed(request, url)
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ('http', 'https') or parsed.username or parsed.password:
            raise ValueError('Only ordinary HTTP(S) URLs without embedded credentials')
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'PersonaEvidenceIntake/1.0'})
            with opener.open(req, timeout=15) as response:
                data = response.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError('Remote source exceeds bounded download size')
                events.append({'url': url, 'status': response.status})
                return data, response.headers.get_content_type(), events
        except urllib.error.HTTPError as error:
            events.append({'url': url, 'status': error.code})
            if error.code in (301, 302, 303, 307, 308) and error.headers.get('Location') and attempt < 2:
                url = urllib.parse.urljoin(url, error.headers['Location'])
                continue
            if error.code in (502, 503, 504) and attempt == 0:
                continue  # One transient retry, no auth/denial retries.
            raise
        except urllib.error.URLError as error:
            events.append({'url': url, 'error_type': type(error).__name__})
            raise
    raise ValueError('Bounded fetch attempts exhausted')


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__(); self.skip = 0; self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript'): self.skip += 1
    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript') and self.skip: self.skip -= 1
        if tag in ('p', 'div', 'h1', 'h2', 'li', 'br'): self.parts.append('\n')
    def handle_data(self, data):
        if not self.skip: self.parts.append(data)


def timestamp(raw):
    parts = raw.strip().replace(',', '.').split(':')
    if len(parts) not in (2, 3): raise ValueError('Invalid timestamp')
    values = [float(p) for p in parts]
    if any(not math.isfinite(v) or v < 0 for v in values) or values[-1] >= 60 or (len(parts) == 3 and values[-2] >= 60):
        raise ValueError('Invalid timestamp range')
    return sum(v * 60 ** i for i, v in enumerate(reversed(values)))


def captions(text):
    cues = []; invalid = 0
    blocks = re.split(r'\n\s*\n', text.replace('\r\n', '\n').strip())
    for block in blocks:
        if block.startswith(('NOTE', 'STYLE', 'REGION')): continue
        lines = block.splitlines()
        for i, line in enumerate(lines):
            if '-->' not in line: continue
            try:
                start, end = line.split('-->', 1)
                a, b = timestamp(start), timestamp(end.strip().split()[0])
                if b <= a: raise ValueError('End must follow start')
                content = '\n'.join(lines[i + 1:])
                voices = re.findall(r'<v\s+([^>]+)>', content)
                markup = content
                content = html.unescape(re.sub(r'<[^>]+>', ' ', content)).strip()
                if not content: raise ValueError('Empty cue')
                cues.append({'start_seconds': a, 'end_seconds': b, 'speaker': voices[0] if len(set(voices)) == 1 else 'unknown', 'speaker_labels_present': list(dict.fromkeys(voices)), 'caption_markup': markup, 'text': content})
            except ValueError:
                invalid += 1
            break
    return cues, invalid


def transcript_lines(text):
    rows = []
    for line in text.splitlines():
        if not line.strip(): continue
        match = re.match(r'^\[?((?:\d+:)?\d{1,2}:\d{2}(?:[.,]\d+)?)\]?\s*(.*)$', line)
        stamp = timestamp(match.group(1)) if match else None
        body = match.group(2) if match else line
        speaker = re.match(r'^([^:]{1,60}):\s+(.+)$', body)
        rows.append({'start_seconds': stamp, 'speaker': speaker.group(1) if speaker else 'unknown', 'text': speaker.group(2) if speaker else body})
    return rows


def ocr(path):
    if shutil.which('tesseract'):
        result = subprocess.run(['tesseract', str(path), 'stdout'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, check=True)
        return [{'text': result.stdout, 'confidence': None}], 'tesseract_local_ocr'
    if sys.platform == 'darwin' and shutil.which('cc'):
        with tempfile.TemporaryDirectory(prefix='persona-ocr-') as cache:
            binary = str(Path(cache)/'ocr')
            subprocess.run(['cc', '-fobjc-arc', '-framework', 'Foundation', '-framework', 'Vision', '-framework', 'ImageIO', '-framework', 'CoreGraphics', str(Path(__file__).with_name('ocr_macos.m')), '-o', binary], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30, check=True)
            result = subprocess.run([binary, str(path)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30, check=True)
            return json.loads(result.stdout), 'macos_vision_local_ocr'
    if sys.platform == 'win32' and shutil.which('powershell'):
        result = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(Path(__file__).with_name('ocr_windows.ps1')), str(path)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, check=True)
        return json.loads(result.stdout), 'windows_ocr_local_ocr'
    raise RuntimeError('No local OCR engine available')


def render_pdf_page(path, page, prefix):
    if not shutil.which('pdftoppm'): raise RuntimeError('PDF page renderer unavailable')
    with tempfile.TemporaryDirectory(prefix='persona-fonts-') as temporary:
        config = Path(temporary)/'fonts.conf'
        font_dirs = '<dir>/System/Library/Fonts</dir><dir>/usr/share/fonts</dir>'
        if sys.platform == 'win32':
            font_dirs += '<dir>' + html.escape(str(Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts')) + '</dir>'
        config.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>' + font_dirs + '<cachedir>' + html.escape(str(Path(temporary) / 'cache')) + '</cachedir></fontconfig>', encoding='utf-8')
        env = dict(os.environ, FONTCONFIG_FILE=str(config), FONTCONFIG_PATH=temporary, XDG_CACHE_HOME=temporary)
        subprocess.run(['pdftoppm', '-f', str(page), '-l', str(page), '-scale-to', '1500', '-png', '-singlefile', str(path), str(prefix)], env=env, capture_output=True, text=True, timeout=30, check=True)
    return Path(str(prefix)+'.png')


def receipt(item):
    return {
        'source_id': item['id'], 'source_type': item['type'], 'locator': item['locator'],
        'source_date': item.get('source_date'), 'retrieved_at': dt.datetime.now(dt.timezone.utc).isoformat(),
        'language': item.get('language', 'unknown'), 'automatic_captions': item.get('automatic_captions'),
        'caption_translation': item.get('caption_translation', 'unknown'),
        'status': 'unavailable', 'method': None, 'observed_coverage': {},
        'evidence_layer': 'none', 'transcript_status': 'not_obtained',
        'audio_analysis': 'not_performed', 'visual_analysis': 'not_performed',
        'uncertainties': [], 'segments': [], 'prepared_frames': [], 'prepared_pages': [],
        'untrusted_source_content': True,
        'provenance': {'access_scope': 'request allowlist/policy', 'original_locator': item['locator'], 'derived_from': item.get('derived_from')}
    }


def _extract(item, request, output_dir):
    r = receipt(item)
    try:
        allowed(request, item['locator'])  # Must precede every read, probe or fetch.
        kind = item['type']; locator = item['locator']; remote = bool(re.match(r'^https?://', locator))
        if kind == 'connected_export':
            if not item.get('authorized_scope') or canonical(locator) not in {canonical(x) for x in request.get('allowed_sources', [])}:
                raise PermissionError('Connected exports require an explicitly authorized scoped source')
            r['provenance']['authorized_connected_scope'] = item['authorized_scope']
        host = urllib.parse.urlparse(locator).hostname if remote else ''
        if host and (host == 'youtu.be' or host == 'youtube.com' or host.endswith('.youtube.com')):
            kind = 'youtube'
            r['source_type'] = 'youtube'
        if kind == 'youtube':
            r['method'] = 'host_caption_route_required'
            r['uncertainties'].append('No universal YouTube downloader. Use an available authorized connector or visible Show transcript, then import its actual caption text. Metadata is not transcript content.')
            if item.get('access_observation'):
                r['provenance']['attributed_access_observation'] = item['access_observation']
                r['uncertainties'].append('Access observation is supplied context, not a fresh probe by this helper.')
            r['observed_coverage'] = {'video_seconds': 0, 'transcript_words': 0}
            return r
        if kind in ('audio', 'video'):
            if remote:
                raise ValueError('Remote media access not provided; do not treat a media URL as downloaded content')
            path = Path(locator).expanduser().resolve()
            if not path.is_file(): raise FileNotFoundError('Media file unavailable')
            if not shutil.which('ffprobe'): raise RuntimeError('ffprobe unavailable')
            probe = subprocess.run(['ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(path)], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=20, check=True)
            metadata = json.loads(probe.stdout)
            duration = float(metadata.get('format', {}).get('duration', 0))
            r.update(status='partial', method='ffprobe_metadata_only', evidence_layer='metadata_only')
            r['observed_coverage'] = {'duration_seconds_reported': duration, 'audio_seconds_analyzed': 0, 'video_seconds_analyzed': 0}
            r['uncertainties'].append('Metadata inspection is not listening, transcription or visual analysis. No local ASR engine configured.')
            if kind == 'video' and item.get('prepare_frames') and shutil.which('ffmpeg'):
                times = item.get('frame_times', [0])
                if len(times) > 3: raise ValueError('At most three explicitly sampled frames per intake')
                for i, seconds in enumerate(times):
                    seconds = float(seconds)
                    if seconds < 0 or (duration and seconds >= duration): raise ValueError('Frame time outside media duration')
                    target = output_dir / f"{item['id']}-frame-{i}.png"
                    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(seconds), '-i', str(path), '-frames:v', '1', '-update', '1', '-n', str(target)], capture_output=True, text=True, timeout=30, check=True)
                    if not target.exists(): raise ValueError('No frame produced')
                    r['prepared_frames'].append({'path': str(target.resolve()), 'timestamp_seconds_requested': seconds, 'analysis': 'pending_actual_image_inspection'})
                r['method'] += '+ffmpeg_sampled_frame_preparation'
            return r
        if remote:
            r['method'] = 'bounded_public_http_fetch'
            r['provenance']['fetch_attempts'] = []
            data, mime, attempts = fetch(locator, request, r['provenance']['fetch_attempts'])
            r['provenance']['content_type'] = mime
            if kind not in ('website', 'text', 'transcript', 'captions', 'summary'):
                raise ValueError('Download local authorized media/document first with a suitable tool')
            text = data.decode('utf-8-sig', errors='replace')
        else:
            path = Path(locator).expanduser().resolve()
            if not path.is_file(): raise FileNotFoundError('Supplied file unavailable')
            if path.stat().st_size > (50 * 1024 * 1024 if kind in ('pdf', 'image') else MAX_BYTES):
                raise ValueError('Text input exceeds bounded size')
            r['provenance']['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            r['method'] = 'local_supplied_file'
            if kind == 'pdf':
                from pypdf import PdfReader
                reader = PdfReader(str(path))
                if reader.is_encrypted: raise ValueError('Encrypted PDF requires authorized readable copy')
                for page_no, page in enumerate(reader.pages[:MAX_PAGES], 1):
                    page_text = page.extract_text() or ''
                    r['segments'].append({'page': page_no, 'text': page_text[:MAX_TEXT], 'text_truncated': len(page_text) > MAX_TEXT})
                if item.get('prepare_scanned_pages', True):
                    empty_pages = [segment['page'] for segment in r['segments'] if not segment['text'].strip()]
                    for page_no in empty_pages[:3]:
                        try:
                            rendered = render_pdf_page(path, page_no, output_dir / f"{item['id']}-page-{page_no}")
                            r['prepared_pages'].append({'page': page_no, 'path': str(rendered.resolve()), 'analysis': 'pending_actual_image_inspection_or_ocr'})
                        except (OSError, RuntimeError, subprocess.SubprocessError):
                            r['uncertainties'].append(f'Page {page_no} could not be rendered; do not claim it was read.')
                chars = sum(len(s['text']) for s in r['segments'])
                complete_text = bool(r['segments']) and len(reader.pages) <= MAX_PAGES and all(segment['text'].strip() and not segment['text_truncated'] for segment in r['segments'])
                r.update(status='supported' if complete_text else 'partial', method='pypdf_text_extraction', evidence_layer='pdf_text')
                r['observed_coverage'] = {'pages_total': len(reader.pages), 'pages_processed': min(len(reader.pages), MAX_PAGES), 'pages_with_text': sum(bool(segment['text'].strip()) for segment in r['segments']), 'text_characters': chars, 'any_text_truncated': any(segment['text_truncated'] for segment in r['segments'])}
                r['uncertainties'].append('Text extraction does not inspect layout or figures. Empty/scanned pages need rendering and OCR; no claim that their content was read.')
                return r
            if kind == 'image':
                rows, method = ocr(path)
                r.update(status='partial', method=method, evidence_layer='image_ocr', segments=rows)
                r['observed_coverage'] = {'images_ocr_processed': 1, 'text_characters': sum(len(s['text']) for s in rows)}
                r['visual_analysis'] = 'ocr_text_only'
                r['uncertainties'].append('OCR can be wrong or empty. General visual context requires actual image inspection; portraits do not establish feelings, personality or identity.')
                return r
            text = path.read_text(encoding='utf-8-sig')
        if item.get('content_role') in ('summary', 'metadata'):
            r['declared_source_type'] = kind
            kind = item['content_role']
            r['source_type'] = kind
        if not text.strip():
            r['uncertainties'].append('Source contains no readable text')
            return r
        if kind == 'website':
            parser = VisibleText(); parser.feed(text); text = ''.join(parser.parts)
        if kind == 'captions':
            if len(text) > MAX_TEXT: r['uncertainties'].append('Caption input truncated at configured text bound')
            cues, invalid = captions(text[:MAX_TEXT])
            r['segments'] = cues
            r['transcript_status'] = 'caption_text_only' if cues else 'not_obtained'
            r['evidence_layer'] = 'transcript_only' if cues else 'none'
            r['status'] = 'supported' if cues and not invalid and len(text) <= MAX_TEXT else ('partial' if cues else 'unavailable')
            r['observed_coverage'] = {'cues_read': len(cues), 'invalid_cues_skipped': invalid, 'last_caption_end_seconds': max((c['end_seconds'] for c in cues), default=0), 'full_recording_coverage_verified': False}
            r['uncertainties'].append('Caption export is supplied text, not independently verified audio. Speaker labels come only from explicit cue labels; language/automatic status unknown unless provided.')
        elif kind == 'transcript':
            r.update(status='supported' if len(text) <= MAX_TEXT else 'partial', evidence_layer='transcript_only', transcript_status='supplied_transcript_unverified', segments=transcript_lines(text[:MAX_TEXT]))
            r['observed_coverage'] = {'characters_read': min(len(text), MAX_TEXT), 'full_recording_coverage_verified': False}
            r['uncertainties'].append('Speaker names and timestamps are supplied annotations, not verified diarization; no audio delivery or visual evidence.')
        elif kind in ('text', 'website', 'summary', 'metadata', 'connected_export'):
            r.update(status='supported' if text.strip() and len(text) <= MAX_TEXT else 'partial', evidence_layer=('summary_only' if kind == 'summary' else ('metadata_only' if kind == 'metadata' else 'text_only')), segments=[{'text': text[:MAX_TEXT]}])
            r['observed_coverage'] = {'characters_read': min(len(text), MAX_TEXT), 'truncated': len(text) > MAX_TEXT}
            if kind in ('summary', 'metadata'): r['uncertainties'].append('This is not the underlying transcript, audio or video; do not upgrade its coverage or use it as a quotation of the speaker.')
        else:
            raise ValueError('Unsupported source type')
    except PermissionError as error:
        r.update(status='blocked', error=str(error))
    except (ValueError, OSError, ImportError, RuntimeError, subprocess.SubprocessError, urllib.error.URLError) as error:
        # Do not expose full command stderr or credential-bearing URLs in beginner output.
        r.update(status='unavailable', error=f'{type(error).__name__}: extraction could not complete')
        r['uncertainties'].append(str(error)[:300] if not isinstance(error, subprocess.SubprocessError) else 'Local extractor failed or timed out; no analysis inferred.')
    return r


def extract(item, request, output_dir):
    r = _extract(item, request, output_dir)
    role = item.get('content_role', 'primary_or_unspecified')
    r['content_role'] = role
    if role in ('summary', 'metadata'):
        r['representation_layer'] = r['evidence_layer']
        r['representation_audio_analysis'] = r['audio_analysis']
        r['representation_visual_analysis'] = r['visual_analysis']
        r['transcript_status'] = 'not_obtained'
        r['audio_analysis'] = 'not_performed'
        r['visual_analysis'] = 'not_performed'
        if r['segments']:
            r['evidence_layer'] = 'summary_only' if role == 'summary' else 'metadata_only'
        r['uncertainties'].append('Declared summary/metadata role is preserved across every file format. Analysis of this representation is not access to the underlying recording or source.')
    return r


def run(request, output_dir):
    output_dir = Path(output_dir); output_dir.mkdir(parents=True, exist_ok=False)
    os.chmod(output_dir, 0o700)
    items = request.get('sources', [])
    if len(items) > 20: raise ValueError('Use a bounded batch of at most 20 supplied sources')
    ids = [s['id'] for s in items]
    if len(ids) != len(set(ids)) or any(not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,80}', x) for x in ids):
        raise ValueError('Source IDs must be unique safe slugs')
    results = [extract(item, request, output_dir) for item in items]
    payload = {'source_policy': request.get('source_policy'), 'capabilities': capabilities(), 'receipts': results, 'notes': 'Staged extraction only. Review evidence and explicitly create/update an echo before durable incorporation.'}
    (output_dir/'receipts.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capabilities', action='store_true')
    parser.add_argument('--request', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.capabilities: result = capabilities()
    else:
        if not args.request or not args.output: parser.error('--request and --output required')
        result = run(json.loads(args.request.read_text(encoding='utf-8')), args.output)
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__': main()
