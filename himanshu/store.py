"""SQLite/BM25 retrieval with reviewed, audience-filtered topic boundaries."""
import json
from contextlib import contextmanager
import re
import sqlite3
import time
import uuid
from pathlib import Path
STOP=set('a an and are as at be by can could do does for from have how i in is it me my of on or our that the their this to was what when where which who why with would you your about tell use used explain'.split())

def normalized(value):
    return ' '+' '.join(re.findall(r'[a-z0-9]+',value.lower()))+' '

class Store:
    def __init__(self,path):
        self.path=str(path);Path(self.path).parent.mkdir(parents=True,exist_ok=True)
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=15);db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            with db:yield db
        finally:db.close()
    def initialize(self):
        with self.connect() as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.executescript('''
            CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,title TEXT NOT NULL,body TEXT NOT NULL,
                category TEXT NOT NULL,source TEXT NOT NULL,status TEXT NOT NULL,audience TEXT NOT NULL,updated TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY,record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,position INTEGER NOT NULL,body TEXT NOT NULL);
            CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(title,body,record_id UNINDEXED,chunk_id UNINDEXED,tokenize='porter unicode61');
            CREATE TABLE IF NOT EXISTS limits(bucket TEXT PRIMARY KEY,count INTEGER NOT NULL);
            ''')
            columns={r['name'] for r in db.execute('PRAGMA table_info(records)')}
            if 'topic' not in columns:db.execute("ALTER TABLE records ADD COLUMN topic TEXT NOT NULL DEFAULT ''")
            if 'aliases' not in columns:db.execute("ALTER TABLE records ADD COLUMN aliases TEXT NOT NULL DEFAULT '[]'")
    def seed_once(self,path,public_only=True):
        with self.connect() as db:
            if db.execute("SELECT value FROM meta WHERE key='seeded'").fetchone():return
        for item in json.loads(Path(path).read_text(encoding='utf-8')):
            if not public_only or item['audience']=='public':self.save(item)
        with self.connect() as db:db.execute("INSERT OR REPLACE INTO meta VALUES('seeded','1')")
    @staticmethod
    def split(body,size=1200,overlap=0):
        # Prefer paragraph and sentence boundaries. Topic boundaries are enforced
        # by source records; chunking never crosses from one record to another.
        text=body.strip();chunks=[]
        while len(text)>size:
            low=max(1,size//3)
            end=text.rfind('\n\n',low,size+1)
            if end<0:
                ends=[m.end() for m in re.finditer(r'[.!?](?=\s)',text[:size]) if m.end()>=low]
                end=ends[-1] if ends else text.rfind('\n',low,size+1)
            if end<=0:end=size
            chunks.append(text[:end].strip());text=text[end:].strip()
        if text:chunks.append(text)
        return chunks
    def _index(self,db,item):
        db.execute('DELETE FROM search WHERE record_id=?',(item['id'],))
        db.execute('DELETE FROM chunks WHERE record_id=?',(item['id'],))
        for position,body in enumerate(self.split(item['body'])):
            cursor=db.execute('INSERT INTO chunks(record_id,position,body) VALUES(?,?,?)',(item['id'],position,body))
            db.execute('INSERT INTO search VALUES(?,?,?,?)',(item['title'],body,item['id'],cursor.lastrowid))
    def _save(self,db,item):
        item=dict(item);item.setdefault('id',str(uuid.uuid4()));item.setdefault('updated',time.strftime('%Y-%m-%d',time.gmtime()))
        old=db.execute('SELECT topic,aliases FROM records WHERE id=?',(item['id'],)).fetchone()
        item.setdefault('topic',old['topic'] if old else '')
        item.setdefault('aliases',old['aliases'] if old else '[]')
        if isinstance(item['aliases'],list):item['aliases']=json.dumps(item['aliases'])
        aliases=json.loads(item['aliases'])
        if not isinstance(aliases,list) or len(aliases)>20 or any(not isinstance(a,str) or len(a)>120 for a in aliases):raise ValueError('Invalid topic aliases.')
        if len(item['topic'])>160:raise ValueError('Topic is too long.')
        db.execute('''INSERT INTO records(id,title,body,category,source,status,audience,updated,topic,aliases)
            VALUES(:id,:title,:body,:category,:source,:status,:audience,:updated,:topic,:aliases)
            ON CONFLICT(id) DO UPDATE SET title=excluded.title,body=excluded.body,category=excluded.category,
            source=excluded.source,status=excluded.status,audience=excluded.audience,updated=excluded.updated,
            topic=excluded.topic,aliases=excluded.aliases''',item)
        self._index(db,item);return item
    def save(self,item):
        with self.connect() as db:return self._save(db,item)
    def save_many(self,items):
        with self.connect() as db:return [self._save(db,item) for item in items]
    def reindex(self):
        with self.connect() as db:
            items=[dict(r) for r in db.execute('SELECT * FROM records')]
            db.execute('DELETE FROM search');db.execute('DELETE FROM chunks')
            for item in items:self._index(db,item)
    def delete(self,record_id):
        with self.connect() as db:
            db.execute('DELETE FROM search WHERE record_id=?',(record_id,))
            return db.execute('DELETE FROM records WHERE id=?',(record_id,)).rowcount>0
    def list(self,public=True):
        where=" WHERE status='confirmed' AND audience='public'" if public else ''
        with self.connect() as db:return [dict(r) for r in db.execute('SELECT * FROM records'+where+' ORDER BY title')]
    def retrieve(self,question,public=True,k=5):
        k=min(max(k,1),8)
        words=list(dict.fromkeys(w for w in re.findall(r'[a-zA-Z0-9]+',question.lower()) if len(w)>1 and w not in STOP))[:24]
        if not words:return []
        match=' OR '.join('"'+w+'"' for w in words)
        audience=" AND r.audience='public'" if public else ''
        with self.connect() as db:
            allowed=db.execute("SELECT DISTINCT r.topic,r.aliases FROM records r WHERE r.status='confirmed' AND r.topic!=''"+audience).fetchall()
            query=normalized(question);topics=set()
            for item in allowed:
                for alias in [item['topic'],*json.loads(item['aliases'])]:
                    value=normalized(alias)
                    if value.strip() and value in query:topics.add(item['topic'])
            topic_sql=''
            params=[match]
            if topics:
                topic_sql=' AND r.topic IN ('+','.join('?' for _ in topics)+')'
                params.extend(sorted(topics))
            sql='''SELECT r.id AS record_id,r.title,r.source,r.updated,r.audience,r.topic,
                c.position,c.body,bm25(search,4.0,1.0) AS score
                FROM search JOIN chunks c ON c.id=search.chunk_id JOIN records r ON r.id=c.record_id
                WHERE search MATCH ? AND r.status='confirmed' '''+audience+topic_sql+''' ORDER BY score,c.id LIMIT 60'''
            candidates=[dict(r) for r in db.execute(sql,params)]
        selected=[];counts={}
        # Comparison questions receive at least one available hit per named topic.
        if len(topics)>1:
            for topic in sorted(topics):
                hit=next((h for h in candidates if h['topic']==topic),None)
                if hit is not None and len(selected)<k:selected.append(hit);counts[hit['record_id']]=1
        # Avoid a single long source filling the context when alternatives exist.
        for maximum in (2,60):
            for hit in candidates:
                if len(selected)>=k:break
                if any(h['record_id']==hit['record_id'] and h['position']==hit['position'] for h in selected):continue
                if counts.get(hit['record_id'],0)>=maximum:continue
                selected.append(hit);counts[hit['record_id']]=counts.get(hit['record_id'],0)+1
        selected.sort(key=lambda h:h['score'])
        for i,hit in enumerate(selected,1):hit['citation']=f'S{i}'
        return selected
    def reserve_request(self,per_minute,per_day,now=None):
        now=int(time.time() if now is None else now);buckets=[(f'minute:{now//60}',per_minute),(f'day:{now//86400}',per_day)]
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            for bucket,maximum in buckets:
                row=db.execute('SELECT count FROM limits WHERE bucket=?',(bucket,)).fetchone()
                if row and row['count']>=maximum:db.rollback();return False
            for bucket,_ in buckets:db.execute('INSERT INTO limits VALUES(?,1) ON CONFLICT(bucket) DO UPDATE SET count=count+1',(bucket,))
            db.execute('DELETE FROM limits WHERE bucket NOT IN (?,?)',tuple(x[0] for x in buckets))
        return True
