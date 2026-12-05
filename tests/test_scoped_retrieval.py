from pathlib import Path
import json,tempfile,unittest
from himanshu.store import Store

class ScopedRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Store(Path(self.tmp.name)/'test.db');self.db.initialize()
    def tearDown(self):self.tmp.cleanup()
    def record(self,id,title,body,topic='',aliases=None,**extra):
        return {'id':id,'title':title,'body':body,'topic':topic,'aliases':aliases or [],'source':'Synthetic fixture','category':'Project','status':'confirmed','audience':'public',**extra}
    def corpus(self):
        self.db.save_many([
          self.record('architecture','UXLens - architecture','UXLens is a local HCI retrieval prototype. It uses MiniLM embeddings and a local generator.','UXLens',['ux lens']),
          self.record('evaluation','UXLens - evaluation','UXLens retrieved the expected principle in eight of ten first-ranked results. The small evaluation is not general accuracy.','UXLens',['ux lens']),
          self.record('scope','UXLens - scope','UXLens is an individual academic project. This fixture does not establish a production deployment.','UXLens',['ux lens']),
          self.record('other','UXLens and other projects - page title','A separate development exercise teaches repository setup, dependencies, and deployment steps. It is not an advanced ML project. UXLens is discussed later.'),
          self.record('other-topic','Foundation exercise','An environment exercise teaches dependencies and repository setup.','Environment exercise',['environment exercise']),
          self.record('archived','UXLens page archive','UXLens repository setup dependencies not advanced machine learning.',status='archived')])
    def test_named_project_excludes_neighboring_project_and_page_titles(self):
        self.corpus();hits=self.db.retrieve('Describe UXLens, evaluation, limitations, and production deployment.')
        self.assertEqual({h['topic'] for h in hits},{'UXLens'})
        self.assertNotIn('other',{h['record_id'] for h in hits})
        self.assertTrue({'architecture','evaluation','scope'}.issubset({h['record_id'] for h in hits}))
        self.assertNotIn('not an advanced ML project',' '.join(h['body'] for h in hits))
    def test_public_filters_still_apply_with_topic_aliases(self):
        self.corpus();self.db.save(self.record('hidden','UXLens private result','Private secret result.','UXLens',['ux lens'],audience='private'))
        self.db.save(self.record('review','UXLens new result','Unreviewed score.','UXLens',['ux lens'],status='review'))
        self.assertNotIn('hidden',{h['record_id'] for h in self.db.retrieve('UXLens private secret result')})
        self.assertNotIn('review',{h['record_id'] for h in self.db.retrieve('UXLens new result',public=False)})
    def test_comparison_includes_each_named_available_topic(self):
        self.corpus();hits=self.db.retrieve('Compare UX Lens and environment exercise deployment.',k=2)
        self.assertEqual({h['topic'] for h in hits},{'UXLens','Environment exercise'})
    def test_unknown_project_does_not_invent_a_topic_match(self):
        self.corpus();self.assertEqual(self.db.retrieve('unseenprojectxyz'),[])
    def test_metadata_survives_existing_record_edit_without_new_fields(self):
        self.corpus();item=next(r for r in self.db.list() if r['id']=='scope')
        item.pop('topic');item.pop('aliases');item['body']='UXLens remains a local academic prototype.'
        self.db.save(item);hit=self.db.retrieve('UXLens academic prototype')
        self.assertTrue(any(h['record_id']=='scope' and h['topic']=='UXLens' for h in hit))
    def test_alias_matching_respects_word_boundaries(self):
        self.corpus();self.db.save(self.record('prefix','uxlenses unrelated','uxlenses describe an unrelated term.'))
        hits=self.db.retrieve('uxlenses unrelated')
        self.assertTrue(any(h['record_id']=='prefix' for h in hits))
    def test_atomic_batch_rolls_back_archival_if_new_record_is_invalid(self):
        self.corpus();item=next(r for r in self.db.list() if r['id']=='scope');item['status']='archived'
        bad=self.record('bad','bad','bad',aliases=['a']*21)
        with self.assertRaises(ValueError):self.db.save_many([item,bad])
        self.assertEqual(next(r for r in self.db.list(public=False) if r['id']=='scope')['status'],'confirmed')
        self.assertNotIn('bad',{r['id'] for r in self.db.list(public=False)})
    def test_reindex_preserves_source_text_and_filters(self):
        self.corpus();before=self.db.list(public=False);self.db.reindex()
        self.assertEqual(before,self.db.list(public=False))
        self.assertTrue(all(h['topic']=='UXLens' for h in self.db.retrieve('UXLens project')))
    def test_sentence_chunking_keeps_distinct_claims_complete(self):
        text=('A short source sentence about architecture. '*15)+'A distinct result appears here. '+('Other context remains available. '*12)
        chunks=self.db.split(text,size=400)
        self.assertTrue(any('A distinct result appears here.' in c for c in chunks))
        self.assertEqual(' '.join(text.split()),' '.join(' '.join(chunks).split()))
