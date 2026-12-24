import datetime as dt
import unittest
from transition import eligible,materialize,validate_license,change_license_text
PIN='a'*40
ENTRY={'edition':'2026-12-24','source_commit':PIN,'change_date':'2030-12-24','change_license':'Apache-2.0'}
BSL='Business Source License 1.1\nLicensed Work: Fixture\n    Copyright (c) 2026 NoranBits\nChange Date: 2030-12-24\nChange License: Apache License, Version 2.0\n'
APACHE='Apache License\nVersion 2.0\n'
TARGET=change_license_text(BSL,APACHE)
class Fake:
    def __init__(self,private=False,ancestral=True,existing=False,conflict=False):self.private=private;self.ancestral=ancestral;self.writes=[];self.exists=existing;self.conflict=conflict
    def file(self,path,sha,missing=False):
        if path=='LICENSE':return ('wrong' if self.conflict else TARGET) if sha=='new' else BSL
        return '[Business Source License 1.1](LICENSE)' if path=='README.md' else 'original notice'
    def call(self,path,method='GET',payload=None,missing=False):
        if method=='POST':
            self.writes.append((path,payload))
            if path=='/git/trees':return {'sha':'tree2'}
            if path=='/git/commits':return {'sha':'new'}
            if path=='/git/refs':self.exists=True;return {}
        if path=='':return {'private':self.private,'default_branch':'main'}
        if path=='/git/ref/heads/main':return {'object':{'sha':'b'*40}}
        if path.startswith('/compare/'):return {'status':'ahead' if self.ancestral else 'diverged','merge_base_commit':{'sha':PIN if self.ancestral else 'b'*40}}
        if path.startswith('/git/ref/heads/license/'):return {'object':{'sha':'new'}} if self.exists else None
        if path=='/git/commits/'+PIN:return {'tree':{'sha':'tree1'}}
        if path=='/git/commits/new':return {'parents':[{'sha':PIN}]}
        raise AssertionError(path)
class Tests(unittest.TestCase):
    def test_not_early(self):
        f=Fake();self.assertEqual(materialize(f,ENTRY,dt.date(2030,12,23),APACHE),'NOT_DUE');self.assertFalse(f.writes)
    def test_date_match(self):
        with self.assertRaises(ValueError):validate_license(BSL,dict(ENTRY,change_date='2031-12-24'))
    def test_private(self):
        f=Fake(private=True);self.assertEqual(materialize(f,ENTRY,dt.date(2030,12,24),APACHE),'PRIVATE_DEFERRED');self.assertFalse(f.writes)
    def test_nonpublic_history(self):
        f=Fake(ancestral=False)
        with self.assertRaises(ValueError):materialize(f,ENTRY,dt.date(2030,12,24),APACHE)
        self.assertFalse(f.writes)
    def test_change_only_license_snapshot(self):
        f=Fake();self.assertTrue(materialize(f,ENTRY,dt.date(2030,12,24),APACHE).startswith('CREATED'))
        self.assertEqual(f.writes[0][1]['base_tree'],'tree1');self.assertEqual([x['path'] for x in f.writes[0][1]['tree']],['LICENSE','README.md']);self.assertEqual(f.writes[0][1]['tree'][0]['content'],TARGET);self.assertEqual(f.writes[1][1]['parents'],[PIN]);self.assertEqual(f.writes[2][1]['ref'],'refs/heads/license/2026-12-24-apache-2.0')
        self.assertEqual(materialize(f,ENTRY,dt.date(2030,12,24),APACHE),'ALREADY_DONE');self.assertEqual(len(f.writes),3)
    def test_copyright_required(self):
        with self.assertRaises(ValueError):change_license_text(BSL.replace('    Copyright (c) 2026 NoranBits\n',''),APACHE)
    def test_legacy_notice_readback(self):
        class Legacy(Fake):
            def file(self,path,sha,missing=False):
                if path=='LICENSE' and sha=='new':return APACHE
                if path=='NOTICE' and sha=='new':return 'Copyright (c) 2026 NoranBits'
                return super().file(path,sha,missing)
        f=Legacy(existing=True);self.assertEqual(materialize(f,ENTRY,dt.date(2030,12,24),APACHE),'ALREADY_DONE');self.assertFalse(f.writes)
    def test_existing_conflict(self):
        f=Fake(existing=True,conflict=True)
        with self.assertRaises(ValueError):materialize(f,ENTRY,dt.date(2030,12,24),APACHE)
        self.assertFalse(f.writes)
if __name__=='__main__':unittest.main()
