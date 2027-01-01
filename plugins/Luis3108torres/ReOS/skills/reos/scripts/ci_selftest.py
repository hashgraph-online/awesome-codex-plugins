"""ReOS CI regression tests. No login, cloud calls, app or device required."""
import sys
sys.dont_write_bytecode=True
import unittest
import selftest
from evidence import verify
from cloud.runner import worker

class CIOrigin(unittest.TestCase):
    def setUp(self):
        self.sample=selftest.Tests('test_complete')
        self.sample.setUp()
        self.addCleanup(self.sample.doCleanups)
        self.commit=self.sample.run['commit']
        self.github=dict(GITHUB_ACTIONS='true',GITHUB_RUN_ID='256',GITHUB_RUN_ATTEMPT='2',
                         GITHUB_JOB='package',GITHUB_SHA=self.commit)
    def verified(self,origin,stored_id,requested_id):
        self.sample.run.update(origin=origin,build_id=stored_id)
        return verify(self.sample.pack(),self.commit,self.sample.plan,requested_id)
    def test_codemagic(self):
        origin,bid=worker({'CM_BUILD_ID':'example'},self.commit)
        self.assertEqual((origin,bid),('codemagic-simulator','example'))
        self.assertTrue(self.verified(origin,bid,bid)['passed'])
    def test_github(self):
        origin,bid=worker(self.github,self.commit)
        self.assertEqual((origin,bid),('github-actions-simulator','github:256:2:package'))
        report=self.verified(origin,bid,bid)
        self.assertEqual(report['origin'],origin)
        self.assertTrue(report['passed'])
    def test_identity(self):
        origin,bid=worker(self.github,self.commit)
        with self.assertRaises(ValueError): self.verified('codemagic-simulator',bid,bid)
        with self.assertRaises(ValueError): self.verified(origin,'fake','fake')
        with self.assertRaises(ValueError): self.verified(origin,bid,'github:256:1:package')
        with self.assertRaises(ValueError): self.verified(origin,'github:256','github:256')
        with self.assertRaises(ValueError): self.verified('unknown-simulator','fixture','fixture')
    def test_bad_environment(self):
        for env in ({},dict(self.github,CM_BUILD_ID='abc'),dict(self.github,GITHUB_SHA='c'*40),
                    dict(self.github,GITHUB_RUN_ID=''),dict(self.github,GITHUB_RUN_ATTEMPT='0'),
                    dict(self.github,GITHUB_JOB='bad%job'),{'CM_BUILD_ID':'github:1:2:package'}):
            with self.subTest(fields=sorted(env)):
                with self.assertRaises(ValueError): worker(env,self.commit)

if __name__=='__main__': unittest.main()
