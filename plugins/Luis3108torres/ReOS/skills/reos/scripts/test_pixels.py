"""Testes inteiramente locais. Os pixels e pareceres são sintéticos."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image
import pixels as px


class PixelTests(unittest.TestCase):
    def setUp(self):
        box = tempfile.TemporaryDirectory()
        self.addCleanup(box.cleanup)
        self.root = Path(box.name)
        self.plan = px.plan_rows({'flows': [dict(flow_id='F', bundle_id='dev.reos.test', steps=[
            dict(screen_id='S', state_id='idle', requirement_id='R', expect='Teste')])]})
        self.sha = px.digest(b'plan')
        self.audit = px.template(self.plan, self.sha)
        self.audit['implementer'] = 'author'
        self.row = self.audit['states']['R']
        for side in ('reference', 'candidate'):
            profile = dict.fromkeys(px.PROFILE, 'fixture')
            profile.update(source='synthetic-test', scale='3x')
            self.row[side].update(build='1.0', capture_id=side, profile=profile)
            self.write_image(side, Image.new('RGBA', (1200, 13), (0, 0, 0, 255)))

    def write_image(self, side, image):
        p = self.root / self.row[side]['file']
        p.parent.mkdir(exist_ok=True)
        image.save(p)
        self.row[side]['sha256'] = px.digest(p.read_bytes())

    def change(self, color):
        im = Image.new('RGBA', (1200, 13), (0, 0, 0, 255))
        im.putpixel((1199, 12), color)
        self.write_image('candidate', im)

    def reviews(self, agent='ui', status='pass'):
        for role in px.ROLES:
            data = dict(requirement_id='R', screen_id='S', state_id='idle', role=role,
                        agent=agent if role == 'ui' else 'ux', verdict=status, findings='Synthetic',
                        plan_sha256=self.sha, reference_sha256=self.row['reference']['sha256'],
                        candidate_sha256=self.row['candidate']['sha256'])
            p = self.root / (role + '.json')
            p.write_text(json.dumps(data))
            self.row['reviews'][role] = dict(file=p.name, sha256=px.digest(p.read_bytes()))

    def result(self):
        p = self.root / 'audit.json'
        p.write_text(json.dumps(self.audit))
        return px.run(self.plan, self.sha, p, self.root / 'results')['results'][0]

    def test_independent(self):
        self.reviews()
        self.assertTrue(self.result()['complete'])

    def test_missing_reviews(self):
        row = self.result()
        self.assertEqual(row['pixel_result'], 'equal')
        self.assertFalse(row['complete'])

    def test_same_agent(self):
        self.reviews(agent=' UX ')
        self.assertFalse(self.result()['complete'])

    def test_author(self):
        self.reviews(agent='author')
        self.assertFalse(self.result()['complete'])

    def test_failed_review(self):
        self.reviews(status='fail')
        self.assertFalse(self.result()['complete'])

    def test_expired_review(self):
        self.reviews()
        for side in ('candidate', 'reference'):
            self.write_image(side, Image.new('RGB', (1200, 13)))
        row = self.result()
        self.assertEqual(row['pixel_result'], 'equal')
        self.assertFalse(row['complete'])

    def test_rgb_single_pixel(self):
        self.change((1, 0, 0, 255))
        self.reviews()
        row = self.result()
        self.assertEqual(row['changed_px'], 1)
        self.assertEqual(row['changed_bbox'], (1199, 12, 1200, 13))
        self.assertEqual(row['max_delta_rgba'], 1)
        self.assertFalse(row['complete'])
        with Image.open(self.root / 'results' / row['diff']) as im:
            self.assertEqual(im.getpixel((1199, 12)), (255, 48, 96))

    def test_alpha(self):
        self.change((0, 0, 0, 254))
        self.assertEqual(self.result()['changed_px'], 1)

    def test_mask_overlap(self):
        self.change((0, 0, 1, 255))
        self.row['masks'] = [dict(reason='Teste', rect=[1198, 12, 2, 1])] * 2
        self.reviews()
        row = self.result()
        self.assertEqual((row['changed_before_masks_px'], row['changed_px'], row['masked_px']), (1, 0, 2))
        self.assertEqual(row['pixel_result'], 'partial')
        self.assertFalse(row['complete'])

    def test_full_mask(self):
        self.row['masks'] = [dict(reason='Teste', rect=[0, 0, 1200, 13])]
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_no_mask_reason(self):
        self.row['masks'] = [dict(rect=[0, 0, 1, 1], reason='')]
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_different_size(self):
        self.write_image('candidate', Image.new('RGB', (1201, 13)))
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_missing_profile(self):
        for side in ('reference', 'candidate'):
            del self.row[side]['profile']['os_build']
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_different_theme(self):
        self.row['reference']['profile']['theme'] = 'dark'
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_tampered(self):
        self.row['reference']['sha256'] = '0'*64
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_duplicate_file(self):
        self.row['reference']['file'] = self.row['candidate']['file']
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_missing_state(self):
        self.audit['states'].clear()
        self.assertEqual(self.result()['pixel_result'], 'blocked')

    def test_unknown_state(self):
        self.audit['states']['R2'] = {}
        with self.assertRaises(ValueError):
            self.result()

    def test_overwrite(self):
        self.result()
        with self.assertRaises(FileExistsError):
            self.result()


if __name__ == '__main__':
    unittest.main()
