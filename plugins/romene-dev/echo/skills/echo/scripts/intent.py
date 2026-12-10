#!/usr/bin/env python3
"""Conservative routing for explicit standalone echo requests. Unmatched text stays conversation.
The agent handles richer language; this helper never guesses a switch from a mention.
"""
import json
from pathlib import Path
import re
import unicodedata

PREFIX = r'(?:\$echo|/echo|\$persona|/persona|\$avatar|/avatar|echo|persona|avatar)'
NOUN = r'(?:echo|avatar|persona|twin|digital twin)'
# "an echo of X", "an avatar of X", "a persona for X" -> X
ARTICLE_OF = re.compile(r'^(?:(?:an?|the|my)\s+)?' + NOUN + r'\s+(?:of|for)\s+', re.I)
BLOCKERS = r'\b(if|unless|hypothetically|not|instead of|and then|or|and)\b'
MISSING_QUESTION = "I don't have that echo yet. Should I create it?"


def norm(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def catalog(library):
    """Saved echoes as [{'id','name'}]; unreadable manifests reported separately."""
    items, broken = [], []
    root = Path(library)
    for folder in sorted(root.iterdir()) if root.exists() else []:
        if not folder.is_dir() or folder.name.startswith('.'):
            continue
        manifest = folder / 'manifest.json'
        if not manifest.exists():
            continue
        try:
            items.append({'id': folder.name, 'name': json.loads(manifest.read_text(encoding='utf-8'))['name']})
        except (OSError, ValueError, KeyError):
            broken.append(folder.name)
    return items, broken


def resolve(target, items):
    """Exact id/name first, then a unique run of whole name words."""
    exact = [x for x in items if norm(target) in (norm(x['id']), norm(x['name']))]
    if exact:
        return exact
    wanted = norm(target).split()

    def contains(name):
        words = norm(name).split()
        return any(words[i:i + len(wanted)] == wanted for i in range(len(words) - len(wanted) + 1))
    return [x for x in items if wanted and contains(x['name'])]


def open_drafts(draft_root):
    """Unsaved create drafts as [{'id','name','type'}], from <draft_root>/<chat>/draft.json."""
    found = []
    root = Path(draft_root) if draft_root else None
    for record_path in sorted(root.glob('*/draft.json')) if root and root.is_dir() else []:
        try:
            r = json.loads(record_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if r.get('status') in ('drafting', 'reviewed') and r.get('name'):
            found.append({'id': r.get('persona_id'), 'name': r['name'], 'type': r.get('type')})
    return found


def interpret(text, library, active=False, drafts=None):
    raw = text.strip()
    if not raw or any(mark in raw for mark in ('"', '“', '”', '`', '\n')) or raw.startswith(("'", '‘')):
        return {'action': 'conversation'}
    clean = re.sub(r'[.!?]+$', '', raw).strip()
    prefixed = bool(re.match(PREFIX + r'\s+', clean, re.I))
    clean = re.sub(r'^' + PREFIX + r'\s+', '', clean, flags=re.I)
    clean = re.sub(r'^(?:please|ok(?:ay)?|now)\s*,?\s+', '', clean, flags=re.I)
    clean = re.sub(r'\s*,?\s*please$', '', clean, flags=re.I)
    n = norm(clean)
    items, broken = catalog(library)

    if re.fullmatch(r'(?:list|show|see)(?: me)?(?: all)?(?: of)? (?:my |the |saved )?' + NOUN + r'(?:s|es)?|(?:list|ls)|what ' + NOUN + r'(?:s|es)? do i have|which ' + NOUN + r'(?:s|es)? do i have', n):
        return {'action': 'list', 'echoes': items, 'drafts': open_drafts(drafts),
                'next_step': 'Show names only, one per line, with "(draft)" for unsaved drafts. Offer "Talk to [name]".'}

    # End echo mode. Never deletes anything.
    if n in ('off', 'end', 'stop') or re.fullmatch(
            r'(?:end|stop|exit|quit|leave|close|turn off)\s+(?:the\s+|this\s+|my\s+)?' + NOUN +
            r'(?:\s+(?:mode|conversation|chat|session))?|' + NOUN + r'\s+off|'
            r'(?:end|stop|exit)\s+(?:this|the)\s+(?:conversation|roleplay|simulation)', n):
        return {'action': 'end'}
    stop_talking = re.fullmatch(r'(?:stop talking to|stop|exit|end|bye|goodbye|leave)\s+(.+)', clean, re.I)
    if stop_talking and len(resolve(stop_talking.group(1), items)) == 1:
        return {'action': 'end'}

    if n in ('who am i talking to', 'who am i talking with', 'which echo is active', 'which avatar is active', 'which persona is active',
             'show active echo', 'show active avatar', 'show active persona', 'which knowledge mode is active', 'show world mode'):
        return {'action': 'show'}
    if n in ('modernize', 'modernise') or re.fullmatch(r"get (?:this person|them|him|her) updated(?: to today['’]s world)?", clean, re.I):
        return {'action': 'modernize'}
    if n in ('return to their world', 'back to their world', 'their world', 'go back to their world'):
        return {'action': 'their-world'}

    # Work: put a saved echo's principles to use on the user's task.
    brief = (re.fullmatch(r'(?:export|give me|make|create|generate|get|write)\s+(?:me\s+)?(?:a\s+)?(?:brief|playbook|principles)\s+(?:of|for|from|on)\s+(.+?)', clean, re.I)
             or re.fullmatch(r'(?:export\s+|give me\s+|show me\s+|get\s+)?(.+?)[\'’]s?\s+(?:working\s+)?(?:principles|playbook|brief)(?:\s+as\s+a\s+brief)?(?:\s+for\s+my\s+agents)?', clean, re.I)
             or re.fullmatch(r'export\s+(.+?)(?:\s+(?:for my agents|as a brief))', clean, re.I))
    if brief:
        found = resolve(brief.group(1), items)
        if len(found) == 1:
            return {'action': 'brief', 'persona_id': found[0]['id'], 'name': found[0]['name'], 'executes_tools': False,
                    'next_step': 'Run brief.py on the echo; reply in one line with where the brief is and how to use it.'}
        if len(found) > 1:
            return {'action': 'clarify', 'target': brief.group(1), 'candidates': found}
    # "Your principles as a brief" while an echo is active means the active echo.
    if active and re.fullmatch(r'(?:(?:turn|export|make|write|save|put|give me|get me)\s+)?(?:your|these|his|her|their)\s+(?:working\s+)?(?:principles|playbook)'
                               r'\s+(?:into|as)\s+an?\s+brief(?:\s+for\s+(?:my\s+)?(?:agents?|team|coding agents?|claude\.md|agents\.md))?', clean, re.I):
        return {'action': 'brief', 'use_active': True, 'executes_tools': False,
                'next_step': 'Run brief.py on the active echo; reply in one line with where the brief is.'}
    panel = re.fullmatch(r'(?:get\s+|ask for\s+)?(?:feedback|reviews?|opinions?|thoughts)\s+from\s+(.+?)(?:\s+(?:on|about)\s+(.+))?', clean, re.I)
    if panel:
        names = [x.strip() for x in re.split(r'\s*,\s*|\s+and\s+', panel.group(1)) if x.strip()]
        found = [resolve(x, items) for x in names]
        if len(names) > 1 and all(len(f) == 1 for f in found):
            return {'action': 'panel', 'echoes': [f[0] for f in found], 'task': panel.group(2), 'executes_tools': False,
                    'next_step': 'Consult each echo separately and present each view, then agreements and disagreements. Active echo unchanged.'}
    work = (re.fullmatch(r'ask\s+(.+?)\s+to\s+(review|check|critique|look at|plan|design|write|fix|improve|refactor|coach|help(?: me)?(?: with)?)\b\s*(.*)', clean, re.I)
            or re.fullmatch(r'how\s+would\s+(.+?)\s+(approach|plan|design|write|build|handle|do|fix|structure|review|solve|improve|simplify)\b\s*(.*)', clean, re.I)
            or re.fullmatch(r'what\s+would\s+(.+?)\s+(say|think)\s+(?:about|of)\s+(.+)', clean, re.I))
    if work and not re.match(r'(?:me|us|you|him|her|them|it|my|our|your)\b', work.group(1), re.I):
        found = resolve(work.group(1), items)
        verb = work.group(2).casefold()
        mode = 'review' if verb in ('review', 'check', 'critique', 'look at', 'say', 'think') else ('coach' if verb.startswith(('coach', 'help')) else 'do')
        if len(found) == 1:
            return {'action': 'work', 'mode': mode, 'persona_id': found[0]['id'], 'name': found[0]['name'], 'task': work.group(3) or None,
                    'executes_tools': False, 'next_step': 'Activate the echo and do the task per references/work.md.'}
        if len(found) > 1:
            return {'action': 'clarify', 'target': work.group(1), 'candidates': found}
        if prefixed:
            return {'action': 'missing', 'target': work.group(1), 'requires_creation_consent': True, 'question': MISSING_QUESTION,
                    'next_step': 'After creation, run the original work request.'}
        return {'action': 'conversation'}

    # Custom and fusion creation start a fictional draft, never public research.
    custom = re.fullmatch(r'(?:create|make|build|design)\s+(?:an?\s+|my\s+(?:own\s+)?)?(?:new\s+)?'
                          r'(custom|fictional|original|fusion)\s+(?:fictional\s+|custom\s+)?(?:' + NOUN + r'|character)'
                          r'(?:\s+(?:called|named)\s+(.+?))?(?:\s+(?:using|from|with)\s+(.+))?', clean, re.I)
    if custom:
        kind = 'fusion' if custom.group(1).casefold() == 'fusion' else 'custom'
        return {'action': 'create_' + kind, 'target': custom.group(2), 'creation_request': clean,
                'source_request': custom.group(3), 'executes_tools': False,
                'next_step': 'Open a fictional draft. Collect wanted and unwanted traits across messages; finalize only on clear completion intent.'}

    creation = re.fullmatch(r'(?:create|make|build|generate)\s+(.+)', clean, re.I)
    if creation:
        request = creation.group(1).strip()
        has_noun = bool(ARTICLE_OF.match(request)) or bool(re.match(r'(?:an?\s+)?' + NOUN + r'\s+', request, re.I))
        verb = clean.split()[0].casefold()
        if verb != 'create' and not has_noun:
            return {'action': 'conversation'}  # "make a plan", "build a website"
        request = ARTICLE_OF.sub('', request)
        request = re.sub(r'^(?:an?\s+)?' + NOUN + r'\s+(?:called|named)\s+', '', request, flags=re.I)
        mode = 'their_world'
        suffix = re.search(r'\s+(?:--modernize|(?:and\s+)?moderni[sz]ed?)$', request, re.I)
        if suffix:
            mode = 'modernized'; request = request[:suffix.start()].strip()
        # A description rather than a name ("a calm coach who...") is a custom echo.
        described = re.split(r'\s+(?=(?:using|from)\b)', request, maxsplit=1, flags=re.I)[0]
        if re.match(r'(?:a|an|someone|somebody|my own|my)\b', described, re.I) or len(described.split()) > 6:
            return {'action': 'create_custom', 'target': None, 'creation_request': request, 'source_request': None,
                    'executes_tools': False,
                    'next_step': 'Open a fictional draft from this description. Ask once what to call them if no name was given. '
                                 'Treat following messages as more description; save and start only on "Talk to [name]" or "save".'}
        talk = re.search(r'\s+and\s+(?:let\s+me\s+|let[\'’]s\s+|then\s+)?(?:talk|speak|chat)(?:\s+(?:to|with)\s+(?:it|them|him|her))?$', request, re.I)
        and_talk = bool(talk)
        if talk:
            request = request[:talk.start()].strip()
        if not request or re.search(BLOCKERS, request, re.I):
            return {'action': 'clarify', 'reason': 'Resolve creation identity and conditions before building.'}
        # Scope language is retained verbatim for the agent. The helper never
        # turns supplied-only text into permission for public research.
        split = re.split(r'\s+(?=(?:using|from|with)\b)', request, maxsplit=1, flags=re.I)
        return {'action': 'create', 'target': split[0].strip(), 'creation_request': request,
                'source_request': split[1] if len(split) > 1 else None,
                'default_knowledge_mode': mode, 'then_talk': and_talk, 'executes_tools': False,
                'next_step': 'Enter explicit create draft; accumulate requirements and resolve identity/source constraints. '
                             'Wait for clear completion intent before reviewed publication; activate only if the user asked to talk.'}

    # Narrow imperative maintenance routing, not a general technical-topic classifier.
    maintenance = re.fullmatch(
        r'(?:pull (?:the )?latest changes(?: and update the skill)?|'
        r'(?:update|reinstall|install|upgrade) (?:the |this |installed )?(?:persona |avatar |echo )?skill|'
        r'(?:run|execute) git (?:pull|push|commit))', clean, re.I)
    if maintenance:
        return {'action': 'maintenance_blocked' if active else 'assistant_request',
                'next_step': 'End echo first to update the skill.' if active else
                             'Normal assistant maintenance may proceed within user authorization.',
                'executes_tools': False}

    delete = re.fullmatch(r'(?:delete|remove)\s+(?:the\s+|my\s+)?(?:' + NOUN + r'\s+(?:of\s+|for\s+|called\s+|named\s+)?)?(.+?)(?:\s+' + NOUN + r')?', clean, re.I)
    if delete and not re.search(BLOCKERS, delete.group(1), re.I):
        found = resolve(delete.group(1), items)
        named = bool(re.search(r'\b' + NOUN + r'\b', clean, re.I))
        if len(found) == 1:
            return {'action': 'delete', 'persona_id': found[0]['id'], 'name': found[0]['name'], 'executes_tools': False,
                    'next_step': 'Confirm the exact echo, then use the recoverable deletion flow. End it first if active.'}
        if len(found) > 1:
            return {'action': 'clarify', 'target': delete.group(1), 'candidates': found}
        if named:
            return {'action': 'delete_missing', 'target': delete.group(1)}
        return {'action': 'conversation'}  # "delete the last paragraph"

    restore = re.fullmatch(r'(?:restore|undelete|bring back)\s+(?:the\s+|my\s+)?(?:' + NOUN + r'\s+(?:of\s+|for\s+|called\s+|named\s+)?)?(.+?)(?:\s+' + NOUN + r')?', clean, re.I)
    if restore and not re.search(BLOCKERS, restore.group(1), re.I):
        trash = Path(library) / '.trash'
        deleted = sorted({p.name.rsplit('-', 1)[0] for p in trash.iterdir() if p.is_dir()}) if trash.is_dir() else []
        wanted = norm(restore.group(1)).replace(' ', '-')
        hits = [d for d in deleted if d == wanted or wanted in d.split('-')]
        if len(hits) == 1:
            return {'action': 'restore', 'persona_id': hits[0], 'executes_tools': False,
                    'next_step': 'Restore with library.py restore, then confirm in one line.'}
        if len(hits) > 1:
            return {'action': 'clarify', 'target': restore.group(1), 'candidates': [{'id': h} for h in hits]}
        if re.search(r'\b' + NOUN + r'\b', clean, re.I) or not items:
            return {'action': 'restore_missing', 'target': restore.group(1)}
        return {'action': 'conversation'}

    update = re.fullmatch(r'update\s+(.+)', clean, re.I)
    if update:
        request = ARTICLE_OF.sub('', update.group(1).strip())
        if re.search(r'\b(if|unless|hypothetically|not|instead of|or)\b', request, re.I):
            return {'action': 'clarify', 'reason': 'Resolve update target and conditions before drafting.'}
        split = re.split(r'\s+(?=(?:using|from|with)\b)', request, maxsplit=1, flags=re.I)
        return {'action': 'update_draft', 'target': split[0].strip(), 'update_request': request,
                'source_request': split[1] if len(split) > 1 else None, 'executes_tools': False,
                'next_step': 'Resolve the exact echo then enter explicit update draft. Preserve saved and active versions until reviewed commit and requested adoption.'}

    match = re.fullmatch(r'(start talking to|talk to|talk with|speak to|speak with|let me (?:speak|talk) (?:with|to)|chat with|switch to|start|use|activate)\s+(.+)', clean, re.I)
    if not match:
        return {'action': 'conversation'}
    # Bare "start"/"use" are compatibility aliases, but in ordinary chat they are
    # common verbs ("use bullet points", "start over"). Without a skill prefix they
    # only route when they resolve to a saved echo; they never trigger a
    # creation offer for an unknown phrase.
    bare_alias = match.group(1).casefold() in ('start', 'use', 'activate') and not prefixed
    target = match.group(2).strip()
    if re.match(r'(?:me|us|myself|yourself|you|him|her|them|it)\b', target, re.I):
        return {'action': 'conversation'}  # "talk to me about X" mentions X; it is not a switch.
    # "Talk to Rhea about pricing": the topic is conversation, the name is the target.
    topic = None
    about = re.search(r'\s+(?:about|regarding|on the topic of)\s+', target, re.I)
    if about:
        target, topic = target[:about.start()].strip(), target[about.end():].strip()
    target = ARTICLE_OF.sub('', target)
    # A conditional/negated/compound instruction needs semantic resolution, not a guessed activation.
    if re.search(BLOCKERS, target, re.I):
        return {'action': 'clarify', 'target': target, 'reason': 'conditional, negated or multiple target request'}
    if re.fullmatch(r'(?:my|the|our)\s+' + NOUN + r'(?:s|es)?', target, re.I):
        if len(items) == 1:
            return {'action': 'start', 'persona_id': items[0]['id'], 'name': items[0]['name'], 'topic': topic}
        if items:
            return {'action': 'clarify', 'target': target, 'candidates': items}
        return {'action': 'none_saved', 'next_step': 'No saved echoes yet. Offer to create one.'}
    if norm(target.replace('-', ' ')) in {norm(b.replace('-', ' ')) for b in broken}:
        return {'action': 'invalid', 'target': target, 'reason': 'profile cannot be validated'}
    matches = resolve(target, items)
    if not matches:
        pending = resolve(target, open_drafts(drafts))
        if len(pending) == 1:
            return {'action': 'finish_draft_and_talk', 'persona_id': pending[0]['id'], 'name': pending[0]['name'], 'topic': topic,
                    'next_step': 'Review and finalize the open draft with --after talk, then greet in character.'}
    if len(matches) == 1:
        return {'action': 'start', 'persona_id': matches[0]['id'], 'name': matches[0]['name'], 'topic': topic}
    if len(matches) > 1:
        return {'action': 'clarify', 'target': target, 'candidates': matches}
    if bare_alias:
        return {'action': 'conversation'}
    return {'action': 'missing', 'target': target, 'topic': topic, 'requires_creation_consent': True,
            'question': MISSING_QUESTION,
            'next_step': 'Wait for creation consent. Keep the current echo; after accepted creation and validation succeed, '
                         'fulfill the original talk request. Decline or failure keeps the old echo. '
                         'This helper does not track consent or create profiles.'}


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--library', required=True)
    p.add_argument('--active', action='store_true')
    p.add_argument('--drafts', help='Draft root (echo-drafts/) so "talk to" can finish an open draft')
    p.add_argument('utterance')
    a = p.parse_args()
    print(json.dumps(interpret(a.utterance, a.library, a.active, a.drafts), indent=2))
