from dataclasses import dataclass
import os
from pathlib import Path
from urllib.parse import urlsplit
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

@dataclass(frozen=True)
class Settings:
    mode: str = 'public'
    ai_enabled: bool = False
    api_key: str = ''
    model: str = 'gpt-6.2-astra'
    username: str = 'himanshu'
    password: str = ''
    db_path: str = str(ROOT / 'data/himanshu.db')
    seed_file: str = str(ROOT / 'data/profile.public.json')
    origin: str = ''
    per_minute: int = 6
    per_day: int = 30
    # Existing direct Python callers retain the original OpenAI behavior.
    # Environment-based startup defaults to Ollama for the no-fee edition.
    provider: str = 'openai'
    ollama_url: str = 'http://127.0.0.1:11434'

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / '.env', override=False)
        provider=os.getenv('AI_PROVIDER','ollama').strip().lower()
        settings=cls(mode=os.getenv('APP_MODE','public'),
            ai_enabled=os.getenv('AI_ENABLED','false').lower()=='true',
            api_key=os.getenv('OPENAI_API_KEY',''),
            model=os.getenv('OLLAMA_MODEL','qwen3:8b') if provider=='ollama' else os.getenv('OPENAI_MODEL','gpt-6.2-astra'),
            username=os.getenv('ADMIN_USERNAME','himanshu'),password=os.getenv('ADMIN_PASSWORD',''),
            db_path=os.getenv('DATABASE_PATH',str(ROOT/'data/himanshu.db')),
            seed_file=os.getenv('SEED_FILE',str(ROOT/'data/profile.public.json')),
            origin=os.getenv('APP_ORIGIN','').rstrip('/'),
            per_minute=int(os.getenv('AI_REQUESTS_PER_MINUTE','6')),
            per_day=int(os.getenv('AI_REQUESTS_PER_DAY','30')),
            provider=provider,ollama_url=os.getenv('OLLAMA_BASE_URL','http://127.0.0.1:11434').rstrip('/'))
        if settings.mode not in {'public','private'}: raise ValueError('APP_MODE must be public or private.')
        if settings.mode=='private' and len(settings.password)<16: raise ValueError('Private mode requires ADMIN_PASSWORD of at least 16 characters.')
        if provider not in {'openai','ollama'}: raise ValueError('AI_PROVIDER must be ollama or openai.')
        if settings.ai_enabled and provider=='openai' and not settings.api_key:
            raise ValueError('OpenAI mode requires a server-side OPENAI_API_KEY. Ollama mode does not.')
        if provider=='ollama':
            validate_local_target(settings.ollama_url,settings.model)
        if min(settings.per_minute,settings.per_day)<1: raise ValueError('Request limits must be positive.')
        return settings

def validate_local_target(url,model):
    parsed=urlsplit(url)
    if parsed.scheme!='http' or parsed.hostname not in {'localhost','127.0.0.1','::1'} or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in {'','/'}:
        raise ValueError('Ollama URL must be a local loopback HTTP origin, such as http://127.0.0.1:11434.')
    if 'cloud' in model.lower():
        raise ValueError('Cloud model tags are disabled in local mode. Choose a downloaded local model.')
