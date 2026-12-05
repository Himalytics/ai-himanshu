from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
from himanshu.config import ROOT,Settings
from himanshu.main import create_app

class PDFGuardTests(TestCase):
 def check_import(self,text):
  with TemporaryDirectory() as t:
   s=Settings(mode='private',password='unit-test-only-password',db_path=str(Path(t)/'test.db'),seed_file=str(ROOT/'tests/fixtures/public_seed.json'))
   with TestClient(create_app(s)) as client:
    count=len(client.app.state.store.list(public=False))
    reader=SimpleNamespace(is_encrypted=False,pages=[SimpleNamespace(extract_text=lambda:text)])
    with patch('himanshu.main.PdfReader',return_value=reader):
     response=client.post('/api/import/pdf',content=b'%PDF-test-fixture',auth=('himanshu',s.password))
    rows=client.app.state.store.list(public=False)
    return response,count,rows
 def test_oversized_text_rejected_without_saved_or_truncated_record(self):
  response,count,rows=self.check_import('a'*20001)
  self.assertEqual(response.status_code,413)
  self.assertEqual(len(rows),count)
  self.assertIn('no content was saved',response.json()['detail'])
 def test_allowed_text_preserved_in_full(self):
  text='Source sentence. '*1000
  response,count,rows=self.check_import(text)
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(rows),count+1)
  self.assertEqual(response.json()['body'],text.strip())
