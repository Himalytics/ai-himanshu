import base64
import binascii
from contextlib import asynccontextmanager
from io import BytesIO
import secrets
from typing import Literal
from urllib.parse import urlsplit
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,field_validator
from pypdf import PdfReader
from .config import ROOT,Settings
from .store import Store
from .credential_status import credential_status_lookup
from .engine import build_prompt,generate,local_status,ModelError

class RecordInput(BaseModel):
    title: str = Field(min_length=1,max_length=160)
    body: str = Field(min_length=1,max_length=20000)
    category: Literal['Identity','Project','Skill','Preference','Decision','Goal','Document'] = 'Document'
    source: str = Field(min_length=1,max_length=200)
    status: Literal['review','confirmed','archived'] = 'review'
    audience: Literal['private','public'] = 'private'
    @field_validator('title','body','source')
    @classmethod
    def not_blank(cls,value):
        if not value.strip(): raise ValueError('Must not be blank.')
        return value.strip()

class Message(BaseModel):
    role: Literal['user','assistant']
    content: str = Field(max_length=3000)

class ChatInput(BaseModel):
    question: str = Field(min_length=1,max_length=2000)
    mode: Literal['represent','challenge','recruiter'] = 'represent'
    history: list[Message] = Field(default_factory=list,max_length=6)
    @field_validator('question')
    @classmethod
    def not_blank(cls,value):
        if not value.strip(): raise ValueError('Question is blank.')
        return value.strip()

class TextImport(BaseModel):
    filename: str = Field(min_length=1,max_length=160)
    text: str = Field(min_length=1,max_length=20000)


def create_app(settings=None):
    settings = settings or Settings.from_env()
    store = Store(settings.db_path)
    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        store.seed_once(settings.seed_file,public_only=settings.mode=='public')
        yield
    app = FastAPI(title='AI Himanshu',version='1.0.0',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.state.store=store
    app.state.settings=settings

    @app.middleware('http')
    async def boundary(request,call_next):
        if request.url.path != '/healthz' and settings.mode=='private':
            try:
                scheme,encoded=request.headers.get('authorization','').split(' ',1)
                if scheme.lower()!='basic': raise ValueError()
                username,password=base64.b64decode(encoded,validate=True).decode().split(':',1)
                ok_user=secrets.compare_digest(username.encode(),settings.username.encode())
                ok_password=secrets.compare_digest(password.encode(),settings.password.encode())
                if not (ok_user and ok_password): raise ValueError()
            except (ValueError,binascii.Error,UnicodeError):
                return Response(status_code=401,headers={'WWW-Authenticate':'Basic realm="AI Himanshu private"','Cache-Control':'no-store'})
        if request.method in {'POST','PUT','DELETE'}:
            # CLI clients can omit Origin; authenticated browser writes must match.
            origin=request.headers.get('origin')
            expected=settings.origin or str(request.base_url).rstrip('/')
            if origin and origin!=expected:
                return JSONResponse({'detail':'Request origin is not allowed.'},status_code=403)
            if request.headers.get('sec-fetch-site')=='cross-site':
                return JSONResponse({'detail':'Cross-site request blocked.'},status_code=403)
            if request.url.path!='/api/import/pdf':
                length=request.headers.get('content-length','')
                if length.isdigit() and int(length)>40000:
                    return JSONResponse({'detail':'Request exceeds 40 KB.'},status_code=413)
                body=await request.body()
                if len(body)>40000:
                    return JSONResponse({'detail':'Request exceeds 40 KB.'},status_code=413)
        response=await call_next(request)
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['Referrer-Policy']='same-origin'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        if request.url.path.startswith('/api/') or settings.mode=='private':
            response.headers['Cache-Control']='no-store'
        return response

    def private_only():
        if settings.mode!='private': raise HTTPException(404,'Not available in the public demo.')

    def context_for(question):
        hits=store.retrieve(question,public=settings.mode=='public')
        if settings.mode=='private':
            seen={h['record_id'] for h in hits}
            preferences=[r for r in store.list(public=False) if r['status']=='confirmed' and r['category']=='Preference'][:2]
            for r in preferences:
                if r['id'] not in seen and len(hits)<8:
                    hits.append({'record_id':r['id'],'title':r['title'],'source':r['source'],'updated':r['updated'],'audience':r['audience'],'position':0,'body':r['body'][:1000],'score':None,'citation':f'S{len(hits)+1}'})
        return hits

    @app.get('/healthz')
    def health(): return {'status':'ok'}

    @app.get('/')
    def home(): return FileResponse(ROOT/'static/index.html')

    # Portfolio UI: owner studio stays unavailable in public mode.
    @app.get('/studio')
    def owner_studio():
        private_only()
        return FileResponse(ROOT/'owner_ui/index.html')

    @app.get('/studio/assets/{asset}')
    def owner_studio_asset(asset:str):
        private_only()
        if asset not in {'app.js','style.css'}:
            raise HTTPException(404,'Not found.')
        return FileResponse(ROOT/'owner_ui'/asset)

    @app.get('/api/config')
    async def config():
        local=await local_status(settings) if settings.ai_enabled and settings.provider=='ollama' else None
        return {'name':'Himanshu','mode':settings.mode,'ai_enabled':settings.ai_enabled,
          'model':settings.model if settings.ai_enabled else None,'provider':settings.provider,'local_status':local,
          'default_mode':'recruiter' if settings.mode=='public' else 'represent'}

    @app.get('/api/records')
    def records(): return {'records':store.list(public=settings.mode=='public')}

    @app.post('/api/records')
    def save(record:RecordInput):
        private_only()
        if len(store.list(public=False))>=300: raise HTTPException(400,'Record limit reached (300).')
        return store.save(record.model_dump())

    @app.put('/api/records/{record_id}')
    def update(record_id:str,record:RecordInput):
        private_only()
        if not any(r['id']==record_id for r in store.list(public=False)): raise HTTPException(404,'Memory not found.')
        return store.save({'id':record_id,**record.model_dump()})

    @app.delete('/api/records/{record_id}')
    def delete(record_id:str):
        private_only()
        if not store.delete(record_id): raise HTTPException(404,'Memory not found.')
        return {'deleted':True}

    @app.post('/api/import/text')
    def import_text(payload:TextImport):
        private_only()
        if len(store.list(public=False))>=300: raise HTTPException(400,'Record limit reached.')
        item=RecordInput(title=payload.filename,body=payload.text,source='Imported '+payload.filename)
        return store.save(item.model_dump())

    @app.post('/api/import/pdf')
    async def import_pdf(request:Request):
        private_only()
        if len(store.list(public=False))>=300: raise HTTPException(400,'Record limit reached.')
        data=bytearray()
        async for part in request.stream():
            data.extend(part)
            if len(data)>2_000_000: raise HTTPException(413,'PDF must be under 2 MB.')
        if not data.startswith(b'%PDF-'): raise HTTPException(400,'Expected a PDF file.')
        # Text PDFs only. No OCR or arbitrary file paths. Do not upload untrusted PDFs.
        try:
            reader=PdfReader(BytesIO(data))
            if reader.is_encrypted or len(reader.pages)>30: raise ValueError()
            text='\n\n'.join((page.extract_text() or '') for page in reader.pages).strip()
            if not text: raise ValueError()
        except Exception:
            raise HTTPException(400,'Could not extract text. Use an unencrypted text PDF of at most 30 pages, or import text.')
        if len(text)>20000:
            raise HTTPException(413,'This PDF exceeds 20,000 extracted characters. Split it into smaller records before importing; no content was saved.')
        title='Imported PDF'
        return store.save(RecordInput(title=title,body=text,source='Owner-uploaded PDF; review extracted text').model_dump())

    @app.get('/api/export')
    def export():
        private_only()
        return {'version':1,'records':store.list(public=False)}

    @app.post('/api/prepare')
    def prepare(payload:ChatInput):
        mode='recruiter' if settings.mode=='public' else payload.mode
        hits=context_for(payload.question)
        _,_,prompt=build_prompt(payload.question,mode,hits,[m.model_dump() for m in payload.history])
        return {'prompt':prompt,'sources':hits,'mode':mode}

    @app.post('/api/chat')
    async def chat(payload:ChatInput):
        lookup=credential_status_lookup(payload.question,store,public=settings.mode=='public')
        if lookup is not None:return lookup
        mode='recruiter' if settings.mode=='public' else payload.mode
        hits=context_for(payload.question)
        if not settings.ai_enabled:
            return {'kind':'evidence','answer':None,'sources':hits,'warnings':['Evidence mode: these are source excerpts, not an AI-generated answer.']}
        if not store.reserve_request(settings.per_minute,settings.per_day):
            raise HTTPException(429,'The demo has reached its global request allowance. Try later.')
        try:
            result=await generate(settings,payload.question,mode,hits,[m.model_dump() for m in payload.history])
        except ModelError as error:
            raise HTTPException(502,str(error))
        return {'kind':'generated',**result,'sources':hits}

    app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
    return app

app=create_app()
