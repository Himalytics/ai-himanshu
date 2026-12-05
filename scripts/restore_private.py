"""Owner-run CLI restore. Never expose this as a public route."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from himanshu.store import Store
from himanshu.main import RecordInput
p=argparse.ArgumentParser();p.add_argument('backup');p.add_argument('--db',default='private/restored.db')
a=p.parse_args()
if Path(a.db).exists(): raise SystemExit('Choose a new database path; refusing to overwrite an existing database.')
raw=Path(a.backup).read_bytes()
if len(raw)>7000000: raise SystemExit('Backup exceeds 7 MB.')
data=json.loads(raw)
if data.get('version')!=1 or len(data.get('records',[]))>300: raise SystemExit('Invalid backup.')
rows=[]
for r in data['records']:
    record=RecordInput.model_validate(r).model_dump()
    topic=str(r.get('topic',''))
    aliases=r.get('aliases','[]')
    if isinstance(aliases,str):aliases=json.loads(aliases)
    if len(topic)>160 or not isinstance(aliases,list) or len(aliases)>20 or any(not isinstance(x,str) or len(x)>120 for x in aliases):raise SystemExit('Invalid topic metadata in backup.')
    rows.append({'id':str(r['id'])[:100],**record,'topic':topic,'aliases':aliases})
store=Store(a.db);store.initialize()
for r in rows: store.save(r)
with store.connect() as db: db.execute("INSERT INTO meta VALUES('seeded','1')")
print(f'Restored {len(rows)} records to a new database. Set DATABASE_PATH to use it.')
