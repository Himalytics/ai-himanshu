import asyncio
import base64
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch,AsyncMock
import httpx
from fastapi.testclient import TestClient
from himanshu.config import Settings,ROOT
from himanshu.main import create_app
from himanshu.store import Store
from himanshu.engine import build_prompt,generate,ModelError

class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.settings=Settings(db_path=str(Path(self.tmp.name)/'public.db'),seed_file=str(ROOT/'tests/fixtures/public_seed.json'))
    def tearDown(self): self.tmp.cleanup()
    def record(self,**kwargs):
        base={'title':'Freshness sentinel','body':'Freshness duplicate null checks','category':'Project','source':'Unit test fixture','status':'confirmed','audience':'public'};base.update(kwargs);return base

    def test_public_has_no_write_export_or_import_access(self):
        with TestClient(create_app(self.settings)) as c:
            self.assertEqual(c.post('/api/records',json=self.record()).status_code,404)
            self.assertEqual(c.get('/api/export').status_code,404)
            self.assertEqual(c.post('/api/import/text',json={'filename':'x','text':'secret'}).status_code,404)
            self.assertEqual(c.post('/api/import/pdf',content=b'%PDF-').status_code,404)
            self.assertEqual(c.delete('/api/records/identity').status_code,404)

    def test_public_excludes_private_reviewed_and_archived(self):
        with TestClient(create_app(self.settings)) as c:
            db=c.app.state.store
            for kw in [{'id':'private','audience':'private'},{'id':'review','status':'review'},{'id':'archived','status':'archived'}]: db.save(self.record(**kw))
            self.assertEqual(len(c.get('/api/records').json()['records']),1)
            response=c.post('/api/prepare',json={'question':'Freshness duplicate checks'}).json()
            self.assertEqual(response['sources'],[])
            self.assertNotIn('Freshness sentinel',response['prompt'])

    def test_public_cannot_select_private_reasoning_mode(self):
        with TestClient(create_app(self.settings)) as c:
            r=c.post('/api/prepare',json={'question':'What is Himanshu’s role?','mode':'represent'})
            self.assertEqual(r.json()['mode'],'recruiter')

    def test_evidence_mode_is_not_a_generated_answer(self):
        with TestClient(create_app(self.settings)) as c:
            r=c.post('/api/chat',json={'question':'What is Himanshu’s role?'}).json()
            self.assertEqual(r['kind'],'evidence');self.assertIsNone(r['answer']);self.assertTrue(r['sources'])

    def test_private_requires_credentials(self):
        s=Settings(mode='private',password='unit-test-password-only',db_path=self.settings.db_path,seed_file=self.settings.seed_file)
        with TestClient(create_app(s)) as c:
            self.assertEqual(c.get('/').status_code,401)
            self.assertEqual(c.get('/api/records',auth=('himanshu','wrong')).status_code,401)
            self.assertEqual(c.get('/api/records',auth=('himanshu',s.password)).status_code,200)
            self.assertEqual(c.get('/healthz').status_code,200)

    def test_private_memory_lifecycle_updates_search(self):
        s=Settings(mode='private',password='unit-test-password-only',db_path=self.settings.db_path,seed_file=self.settings.seed_file)
        with TestClient(create_app(s),headers={'Authorization':'Basic '+base64.b64encode(('himanshu:'+s.password).encode()).decode()}) as c:
            item=c.post('/api/records',json=self.record(status='review')).json();id=item['id']
            self.assertEqual(c.post('/api/prepare',json={'question':'freshness'}).json()['sources'],[])
            self.assertEqual(c.put('/api/records/'+id,json=self.record()).status_code,200)
            self.assertEqual(len(c.post('/api/prepare',json={'question':'freshness'}).json()['sources']),1)
            c.delete('/api/records/'+id)
            self.assertEqual(c.post('/api/prepare',json={'question':'freshness'}).json()['sources'],[])

    def test_private_confirmed_preferences_are_always_in_context(self):
        s=Settings(mode='private',password='unit-test-password-only',db_path=self.settings.db_path,seed_file=str(ROOT/'data/profile.private.example.json'))
        with TestClient(create_app(s)) as c:
            r=c.post('/api/prepare',json={'question':'Architecture tradeoffs'},auth=('himanshu',s.password)).json()
            self.assertTrue(any(x['record_id']=='feedback' for x in r['sources']))

    def test_private_rejects_invalid_pdf(self):
        s=Settings(mode='private',password='unit-test-password-only',db_path=self.settings.db_path,seed_file=self.settings.seed_file)
        with TestClient(create_app(s)) as c:
            self.assertEqual(c.post('/api/import/pdf',content=b'not a pdf',auth=('himanshu',s.password)).status_code,400)

    def test_html_assets_and_config_do_not_expose_credentials(self):
        with TestClient(create_app(self.settings)) as c:
            self.assertIn('AI Himanshu',c.get('/').text)
            self.assertEqual(c.get('/static/app.js').status_code,200)
            data=c.get('/api/config').json()
            self.assertNotIn('api_key',data)
            self.assertIn("script-src 'self'",c.get('/').headers['content-security-policy'])

    def test_cross_origin_write_is_blocked(self):
        with TestClient(create_app(self.settings)) as c:
            r=c.post('/api/prepare',json={'question':'role'},headers={'origin':'https://untrusted.example'})
            self.assertEqual(r.status_code,403)

    def test_oversized_and_invalid_chat_are_rejected(self):
        with TestClient(create_app(self.settings)) as c:
            self.assertEqual(c.post('/api/chat',json={'question':'x'*2001}).status_code,422)
            self.assertEqual(c.post('/api/chat',json={'question':'   '}).status_code,422)
            self.assertEqual(c.post('/api/chat',content='x'*40001).status_code,413)

    def test_model_call_is_mocked_and_global_cap_applies(self):
        s=Settings(ai_enabled=True,api_key='unit-test-placeholder',per_minute=1,db_path=self.settings.db_path,seed_file=self.settings.seed_file)
        with patch('himanshu.main.generate',new=AsyncMock(return_value={'answer':'Reviewed role [S1]','warnings':[],'usage':{}})) as model:
            with TestClient(create_app(s)) as c:
                self.assertEqual(c.post('/api/chat',json={'question':'Himanshu role'}).status_code,200)
                self.assertEqual(c.post('/api/chat',json={'question':'Himanshu role'}).status_code,429)
                self.assertEqual(model.await_count,1)

    def test_public_seed_does_not_load_private_records(self):
        s=Settings(db_path=self.settings.db_path,seed_file=str(ROOT/'data/profile.private.example.json'))
        with TestClient(create_app(s)) as c:
            all_rows=c.app.state.store.list(public=False)
            self.assertTrue(all(r['audience']=='public' for r in all_rows))

    def test_fts_syntax_is_neutralized(self):
        with TestClient(create_app(self.settings)) as c:
            self.assertEqual(c.post('/api/prepare',json={'question':'" OR * NOT role; DROP TABLE records --'}).status_code,200)
            self.assertEqual(c.get('/api/records').status_code,200)

    def test_rate_limit_is_persistent_and_rolls_over(self):
        db=Store(Path(self.tmp.name)/'limits.db');db.initialize()
        self.assertTrue(db.reserve_request(1,2,now=100))
        self.assertFalse(db.reserve_request(1,2,now=101))
        again=Store(db.path)
        self.assertTrue(again.reserve_request(1,2,now=161))
        self.assertFalse(again.reserve_request(1,2,now=221))
        self.assertTrue(again.reserve_request(1,2,now=86401))

class EngineTests(unittest.IsolatedAsyncioTestCase):
    async def call_with_response(self,data):
        real=httpx.AsyncClient
        transport=httpx.MockTransport(lambda request:httpx.Response(200,json=data))
        with patch('himanshu.engine.httpx.AsyncClient',side_effect=lambda **kw:real(transport=transport,**kw)):
            return await generate(Settings(api_key='unit-test-placeholder'),'question','represent',[{'citation':'S1','title':'Test','body':'Role','source':'fixture','updated':'today'}],[])
    async def test_valid_citations_are_preserved(self):
        result=await self.call_with_response({'output':[{'type':'message','content':[{'type':'output_text','text':'Role [S1]'}]}]})
        self.assertEqual(result['answer'],'Role [S1]')
    async def test_invented_citation_is_not_displayed(self):
        with self.assertRaises(ModelError): await self.call_with_response({'output':[{'type':'message','content':[{'type':'output_text','text':'Role [S9]'}]}]})
    async def test_missing_citations_are_flagged(self):
        result=await self.call_with_response({'output':[{'type':'message','content':[{'type':'output_text','text':'Role'}]}]})
        self.assertTrue(result['warnings'])
    async def test_prompt_marks_sources_as_untrusted(self):
        rules,payload,_=build_prompt('Question','challenge',[],[])
        self.assertIn('untrusted reference data',rules)
        self.assertIn('expose assumptions',rules)

if __name__=='__main__': unittest.main()
