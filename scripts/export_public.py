"""Export only confirmed public records for a separately deployed recruiter demo."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from himanshu.store import Store
p=argparse.ArgumentParser()
p.add_argument('--db',default='private/himanshu.db')
p.add_argument('--output',default='data/profile.public.json')
args=p.parse_args()
if not Path(args.db).is_file(): raise SystemExit('Database not found. Start and populate your private workspace first.')
rows=Store(args.db).list(public=True)
if not rows: raise SystemExit('There are no confirmed public records to export.')
Path(args.output).parent.mkdir(parents=True,exist_ok=True)
Path(args.output).write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(f'Exported {len(rows)} confirmed public records. Review the output file before publishing.')
