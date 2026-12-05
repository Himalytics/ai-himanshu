from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from fastapi.testclient import TestClient
from himanshu.config import ROOT,Settings
from himanshu.main import create_app

class OwnerStudioTests(TestCase):
 def test_public_studio_and_owner_assets_are_unavailable(self):
  with TemporaryDirectory() as t:
   s=Settings(db_path=str(Path(t)/'test.db'),seed_file=str(ROOT/'tests/fixtures/public_seed.json'))
   with TestClient(create_app(s)) as c:
    self.assertEqual(c.get('/studio').status_code,404)
    self.assertEqual(c.get('/studio/assets/app.js').status_code,404)
 def test_private_studio_requires_authentication_and_asset_allowlist(self):
  with TemporaryDirectory() as t:
   s=Settings(mode='private',password='unit-test-only-password',db_path=str(Path(t)/'test.db'),seed_file=str(ROOT/'tests/fixtures/public_seed.json'))
   with TestClient(create_app(s)) as c:
    self.assertEqual(c.get('/studio').status_code,401)
    auth=('himanshu',s.password)
    self.assertEqual(c.get('/studio',auth=auth).status_code,200)
    self.assertEqual(c.get('/studio/assets/app.js',auth=auth).status_code,200)
    self.assertEqual(c.get('/studio/assets/private.db',auth=auth).status_code,404)
