"""Configure local Ollama. Existing private data and secret values are preserved."""
from getpass import getpass
from pathlib import Path
import os
import shutil
from dotenv import dotenv_values,set_key
root=Path(__file__).resolve().parent.parent
path=root/'.env'
if path.is_symlink(): raise SystemExit('Refusing a symlink configuration file.')
values=dotenv_values(path) if path.is_file() else {}
if values.get('APP_MODE'):
    print('Existing workspace, password, and database settings will be retained.')
else:
    mode=input('Workspace mode [private/public; default private]: ').strip().lower() or 'private'
    if mode not in {'public','private'}:raise SystemExit('Choose private or public.')
    password=''
    if mode=='private':
        password=getpass('Choose a workspace password (at least 16 characters): ')
        if len(password)<16 or getpass('Confirm password: ')!=password:raise SystemExit('Password validation failed.')
        (root/'private').mkdir(exist_ok=True)
        seed=root/'private/profile.json'
        if not seed.exists():shutil.copyfile(root/'data/profile.private.example.json',seed)
    values={'APP_MODE':mode,'ADMIN_USERNAME':'himanshu','ADMIN_PASSWORD':password,
      'DATABASE_PATH':'private/himanshu.db' if mode=='private' else 'data/public.db',
      'SEED_FILE':'private/profile.json' if mode=='private' else 'data/profile.public.json',
      'APP_ORIGIN':'','AI_REQUESTS_PER_MINUTE':'6','AI_REQUESTS_PER_DAY':'100'}
    path.touch(mode=0o600)
    for name,value in values.items():set_key(str(path),name,value,quote_mode='always')
model=input('Downloaded local model [qwen3:8b]: ').strip() or 'qwen3:8b'
if 'cloud' in model.lower():raise SystemExit('Choose a downloaded local model, not a cloud tag.')
for name,value in {'AI_PROVIDER':'ollama','AI_ENABLED':'true','OLLAMA_MODEL':model,'OLLAMA_BASE_URL':'http://127.0.0.1:11434'}.items():
    set_key(str(path),name,value,quote_mode='always')
os.chmod(path,0o600)
print('Local AI configured. No API key is required. Open Ollama, pull the model, and start Uvicorn.')
