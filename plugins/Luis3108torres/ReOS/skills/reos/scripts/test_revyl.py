"""Offline Revyl review regressions. All inputs are synthetic and temporary."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.dont_write_bytecode = True
from revyl_check import verify_revyl


def hashed(data):
    return hashlib.sha256(data).hexdigest()


def image(width=64, height=128):
    def chunk(tag, body):
        return struct.pack('>I', len(body)) + tag + body + struct.pack('>I', zlib.crc32(tag + body))
    head = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    raw = (b'\0' + b'\x10\x80\xee' * width) * height
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', head)
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def node(kind, title, x, y, w, h, *children):
    return dict(type=kind, AXLabel=title, frame=dict(x=x, y=y, width=w, height=h),
                children=list(children))


class RevylReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / 'run'
        self.frames = self.directory / 'frames'
        self.trees = self.directory / 'trees'
        self.frames.mkdir(parents=True)
        self.trees.mkdir()
        self.log = self.directory / 'events.jsonl'
        self.plan = Path(tmp.name) / 'plan.json'
        steps = [dict(requirement_id='start', screen_id='list', state_id='ready', expect='Open item'),
                 dict(requirement_id='item', screen_id='detail', state_id='shown', expect='Example', press='id=open')]
        self.flow = dict(flow_id='sample', bundle_id='test.sample', steps=steps)
        self.plan.write_text(json.dumps(dict(flows=[self.flow])))
        self.events = []
        for n, step in enumerate(steps):
            key = step['requirement_id']
            label = node('StaticText', step['expect'], 4, 10, 20, 8)
            root = node('Application', 'Fixture', 0, 0, 32, 64, label)
            raw = json.dumps([root]).encode()
            frame = image()
            (self.trees / (key + '.json')).write_bytes(raw)
            (self.frames / (key + '.png')).write_bytes(frame)
            self.events.append(dict(session_id='session', build='version', time=n+1,
                                    plan_sha256=hashed(self.plan.read_bytes()), id=key,
                                    action=step.get('press', 'open'), xy=[14, 14] if n else None,
                                    expect=step['expect'], matched=True,
                                    tree_sha256=hashed(raw), frame_sha256=hashed(frame)))
        self.save()

    def save(self):
        self.log.write_text(''.join(json.dumps(r) + '\n' for r in self.events))

    def tree(self, *children):
        raw = json.dumps([node('Application', 'Fixture', 0, 0, 32, 64, *children)]).encode()
        (self.trees / 'item.json').write_bytes(raw)
        self.events[-1]['tree_sha256'] = hashed(raw)
        self.save()

    def review(self, session='session', version='version', app='Fixture'):
        return verify_revyl(self.directory, self.plan, session, version, app)

    def rejected(self, **kwargs):
        self.save()
        with self.assertRaises(ValueError):
            self.review(**kwargs)

    def risk(self, reason):
        report = self.review()
        self.assertEqual((report['matched'], report['geometry_candidates']), (2, 1))
        self.assertIn(reason, report['matrix'][1]['evidence'][0]['risk'])

    def test_valid_two_step_run(self):
        r = self.review()
        self.assertEqual((r['planned'], r['matched'], r['geometry_candidates']), (2, 2, 2))
        self.assertEqual([v['requirement_id'] for v in r['matrix']], ['start', 'item'])
        self.assertEqual(r['events_sha256'], hashed(self.log.read_bytes()))
        self.assertEqual(r['matrix'][1]['xy'], [14, 14])
        self.assertIsNone(r['functional_verdict'])
        self.assertIsNone(r['strict_pixel_verdict'])

    def test_clipped_by_parent(self):
        self.tree(node('Group', '', 0, 0, 8, 32, node('StaticText', 'Example', 4, 10, 20, 8)))
        self.risk('clipped')

    def test_outside_viewport(self):
        self.tree(node('StaticText', 'Example', 4, 80, 20, 8))
        self.risk('outside')

    def test_keyboard_cover(self):
        self.tree(node('StaticText', 'Example', 4, 40, 20, 8), node('Keyboard', '', 0, 36, 32, 28))
        self.risk('overlap')

    def test_tab_bar_cover(self):
        self.tree(node('StaticText', 'Example', 4, 52, 20, 8), node('TabBar', '', 0, 50, 32, 14))
        self.risk('overlap')

    def test_tab_button_is_part_of_bar(self):
        button = node('Button', 'Example', 4, 52, 20, 8)
        button['subrole'] = 'AXTabButton'
        self.tree(node('TabBar', '', 0, 50, 32, 14, button))
        self.assertTrue(self.review()['matrix'][1]['geometry_candidate'])

    def test_duplicate_label_is_ambiguous(self):
        self.tree(node('StaticText', 'Example', 4, 4, 20, 8), node('Button', 'Example', 4, 24, 20, 8))
        row = self.review()['matrix'][1]
        self.assertEqual(len(row['evidence']), 2)
        self.assertFalse(row['geometry_candidate'])

    def test_unmatched_action_stays_failed(self):
        self.events[1]['matched'] = False
        self.save()
        r = self.review()
        self.assertEqual((r['matched'], r['geometry_candidates']), (1, 1))
        self.assertFalse(r['matrix'][1]['tree_match'])

    def test_success_flag_needs_visible_label(self):
        self.tree(node('StaticText', 'Unrelated', 4, 10, 20, 8))
        self.assertFalse(self.review()['matrix'][1]['tree_match'])

    def test_duplicate_event(self):
        self.events.append(self.events[-1])
        self.rejected()

    def test_duplicate_json_key(self):
        self.log.write_text(self.log.read_text().replace('{"session_id":', '{"session_id": "other", "session_id":', 1))
        with self.assertRaises(ValueError):
            self.review()

    def test_wrong_event_id(self):
        self.events[1]['id'] = 'unknown'
        self.rejected()

    def test_wrong_event_order(self):
        self.events.reverse()
        self.rejected()

    def test_incomplete_run(self):
        self.events.pop()
        self.rejected()

    def test_wrong_session(self):
        self.rejected(session='unrelated')

    def test_wrong_build(self):
        self.rejected(version='unrelated')

    def test_wrong_application(self):
        self.rejected(app='Unrelated')

    def test_changed_plan_bytes(self):
        self.plan.write_bytes(self.plan.read_bytes() + b'\n')
        self.rejected()

    def test_changed_action(self):
        self.events[1]['action'] = 'id=other'
        self.rejected()

    def test_changed_condition(self):
        self.events[1]['expect'] = 'Different'
        self.rejected()

    def test_tree_integrity(self):
        (self.trees / 'item.json').write_text('[]')
        self.rejected()

    def test_frame_integrity(self):
        (self.frames / 'item.png').write_bytes(image(32, 64))
        self.rejected()

    def test_invalid_png_with_updated_hash(self):
        corrupt = bytearray(image())
        corrupt[-1] ^= 1
        (self.frames / 'item.png').write_bytes(corrupt)
        self.events[1]['frame_sha256'] = hashed(corrupt)
        self.rejected()

    def test_incompatible_aspect_ratio(self):
        raw = image(64, 64)
        (self.frames / 'item.png').write_bytes(raw)
        self.events[1]['frame_sha256'] = hashed(raw)
        self.rejected()

    def test_tap_outside_screen(self):
        self.events[1]['xy'] = [32, 10]
        self.rejected()

    def test_missing_tap(self):
        self.events[1]['xy'] = None
        self.rejected()

    def test_unexpected_initial_tap(self):
        self.events[0]['xy'] = [14, 14]
        self.rejected()

    def test_link_outside_run(self):
        original = self.frames / 'item.png'
        outside = original.rename(self.directory.parent / 'external.png')
        original.symlink_to(outside)
        self.rejected()


if __name__ == '__main__':
    unittest.main()
