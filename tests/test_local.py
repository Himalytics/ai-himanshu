import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import httpx
from himanshu.config import Settings,validate_local_target
from himanshu.engine import generate,local_status,ModelError

HITS=[{'citation':'S1','title':'Role','body':'AI Data Engineer','source':'fixture','updated':'today'}]
class LocalTests(unittest.IsolatedAsyncioTestCase):
    async def request(self,status=200,data=None,callback=None):
        real=httpx.AsyncClient
        def transport(request):
            self.assertEqual(request.url.host,'127.0.0.1')
            self.assertNotIn('authorization',request.headers)
            if callback:callback(request)
            return httpx.Response(status,json=data or {})
        settings=Settings(provider='ollama',model='qwen3:8b',api_key='must-never-be-forwarded')
        with patch('himanshu.engine.httpx.AsyncClient',side_effect=lambda **kw:real(transport=httpx.MockTransport(transport),**kw)):
            return await generate(settings,'role','represent',HITS,[])

    async def test_local_request_has_no_key_and_disables_streaming_thinking(self):
        def check(request):
            self.assertEqual(request.url.path,'/api/chat')
            body=json.loads(request.content)
            self.assertFalse(body['stream']);self.assertFalse(body['think'])
            self.assertEqual(body['messages'][0]['role'],'system')
            self.assertEqual(body['options']['num_ctx'],8192)
        result=await self.request(data={'message':{'content':'AI Data Engineer [S1]'},'done_reason':'stop'},callback=check)
        self.assertEqual(result['usage']['provider'],'ollama')

    async def test_missing_model_returns_actionable_error(self):
        with self.assertRaisesRegex(ModelError,'ollama pull qwen3:8b'):await self.request(status=404)

    async def test_local_invalid_citations_are_rejected(self):
        with self.assertRaisesRegex(ModelError,'invalid source citation'):await self.request(data={'message':{'content':'Claim [S99]'}})

    async def test_local_truncation_is_flagged(self):
        result=await self.request(data={'message':{'content':'Role [S1]'},'done_reason':'length'})
        self.assertTrue(result['warnings'])

    async def test_local_never_falls_back_on_connection_error(self):
        real=httpx.AsyncClient
        calls=[]
        def fail(request):
            calls.append(str(request.url));raise httpx.ConnectError('offline')
        with patch('himanshu.engine.httpx.AsyncClient',side_effect=lambda **kw:real(transport=httpx.MockTransport(fail),**kw)):
            with self.assertRaisesRegex(ModelError,'No paid API was called'):
                await generate(Settings(provider='ollama',model='qwen3:8b'),'role','represent',HITS,[])
        self.assertEqual(calls,['http://127.0.0.1:11434/api/chat'])

    async def test_readiness_checks_installed_model(self):
        real=httpx.AsyncClient
        transport=httpx.MockTransport(lambda req:httpx.Response(200,json={'models':[{'name':'qwen3:8b'}]}))
        with patch('himanshu.engine.httpx.AsyncClient',side_effect=lambda **kw:real(transport=transport,**kw)):
            result=await local_status(Settings(provider='ollama',model='qwen3:8b'))
        self.assertTrue(result['ready'])

    async def test_oversized_local_context_is_not_silently_truncated(self):
        with self.assertRaisesRegex(ModelError,'too long'):
            await generate(Settings(provider='ollama',model='qwen3:8b'),'role','represent',HITS,[{'role':'user','content':'x'*13000}])

class LocalConfigurationTests(unittest.TestCase):
    def test_loopback_only_and_no_cloud_tags(self):
        validate_local_target('http://127.0.0.1:11434','qwen3:8b')
        for url in ['https://ollama.com','http://example.com','http://localhost@evil.example','http://127.0.0.1:11434/remote']:
            with self.assertRaises(ValueError):validate_local_target(url,'qwen3:8b')
        with self.assertRaises(ValueError):validate_local_target('http://localhost:11434','model:cloud')

    def test_local_config_does_not_require_an_api_key(self):
        with patch.dict(os.environ,{'AI_PROVIDER':'ollama','AI_ENABLED':'true','APP_MODE':'public'},clear=True),patch('himanshu.config.load_dotenv'):
            result=Settings.from_env()
        self.assertEqual(result.provider,'ollama');self.assertEqual(result.api_key,'');self.assertEqual(result.model,'qwen3:8b')
