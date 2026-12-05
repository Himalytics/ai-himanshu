from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch,AsyncMock
from fastapi.testclient import TestClient
from himanshu.config import Settings,ROOT
from himanshu.main import create_app
from himanshu.store import Store
from himanshu.credential_status import LEDGER_ID,credential_status_lookup,fingerprint,is_status_question

class CredentialStatusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Store(Path(self.tmp.name)/'test.db');self.db.initialize()
        self.source={'id':'proof','title':'Synthetic credential history','body':'Example Cloud Associate was recommended as a possible pathway, not an active preparation commitment or earned award. No exam pass is confirmed in this fixture.','category':'Document','source':'Synthetic unit-test fixture','status':'confirmed','audience':'public','topic':'Certification preparation','aliases':['certifications']}
        self.db.save(self.source)
        proof={'source_id':'proof','source_sha256':fingerprint(self.source['body']),'quote':'Example Cloud Associate was recommended as a possible pathway, not an active preparation commitment or earned award.'}
        self.ledger={'format':'credential_status_v1','as_of':'2026-12-05','coverage':{'source_id':'proof','source_sha256':fingerprint(self.source['body']),'quote':'No exam pass is confirmed in this fixture.'},'facts':[{'name':'Example Cloud Associate','aliases':['Example Cloud certification'],'status':'recommended','note':'A recommended pathway; no preparation commitment is confirmed.','evidence':proof}]}
        self.save_ledger()
    def tearDown(self):self.tmp.cleanup()
    def save_ledger(self,**kw):
        row={'id':LEDGER_ID,'title':'Reviewed credential status ledger','body':json.dumps(self.ledger),'category':'Document','source':'Derived from reviewed source','status':'confirmed','audience':'public','topic':'Certification preparation','aliases':['certifications']};row.update(kw);self.db.save(row)
    def test_recommendation_is_never_rendered_as_active_preparation(self):
        r=credential_status_lookup('Which professional certifications has Himanshu earned? Separate preparation and recommendations.',self.db)
        self.assertIn('Recommended pathways',r['answer']);self.assertNotIn('Explicit preparation goal',r['answer'])
        self.assertIn('No exam pass or credential award is confirmed',r['answer']);self.assertNotIn('has not earned',r['answer'])
        self.assertEqual(r['kind'],'source_lookup');self.assertEqual(r['sources'][0]['citation'],'S1')
    def test_changed_source_blocks_stale_facts(self):
        self.db.save({**self.source,'body':self.source['body']+' Updated status.'})
        r=credential_status_lookup('Which certifications has he earned?',self.db)
        self.assertIn('needs review',r['answer']);self.assertNotIn('Example Cloud Associate',r['answer'])
    def test_public_audience_cannot_use_private_sources(self):
        self.db.save({**self.source,'audience':'private'})
        r=credential_status_lookup('Which certifications has he earned?',self.db,public=True)
        self.assertIn('needs review',r['answer']);self.assertEqual(r['sources'],[])
        private=credential_status_lookup('Which certifications has he earned?',self.db,public=False)
        self.assertIn('Recommended pathways',private['answer'])
    def test_unreviewed_ledger_is_not_used(self):
        self.save_ledger(status='review')
        r=credential_status_lookup('Which certifications has he earned?',self.db)
        self.assertIn('No reviewed certification-status ledger',r['answer'])
    def test_unknown_specific_credential_is_not_fabricated(self):
        r=credential_status_lookup('Has Himanshu earned a PMP certification?',self.db)
        self.assertIn('not identified',r['answer']);self.assertNotIn('Recommended pathways',r['answer'])
    def test_advice_and_noncredential_questions_keep_model_path(self):
        self.assertIsNone(credential_status_lookup('Which certification should I study for data engineering?',self.db))
        self.assertFalse(is_status_question('Describe UXLens and its evaluation.'))
    def test_invalid_status_enum_is_rejected(self):
        self.ledger['facts'][0]['status']='pretend_earned';self.save_ledger()
        r=credential_status_lookup('Which certifications has he earned?',self.db)
        self.assertIn('needs correction',r['answer'])
    def test_api_uses_lookup_without_calling_model_or_reserving_quota(self):
        settings=Settings(ai_enabled=True,provider='ollama',model='qwen3:8b',db_path=self.db.path,seed_file=str(ROOT/'tests/fixtures/public_seed.json'))
        with patch('himanshu.main.generate',new=AsyncMock(side_effect=AssertionError('Model must not be called'))) as model:
            with TestClient(create_app(settings)) as client:
                response=client.post('/api/chat',json={'question':'Which professional certifications has Himanshu earned?','mode':'recruiter'})
                self.assertEqual(response.status_code,200,response.text)
                self.assertEqual(response.json()['kind'],'source_lookup');model.assert_not_awaited()
        with self.db.connect() as conn:self.assertEqual(conn.execute('SELECT COUNT(*) FROM limits').fetchone()[0],0)
