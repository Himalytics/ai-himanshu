"""Reviewed, typed credential facts. Factual status queries do not invoke a model."""
import hashlib,json,re
from typing import Literal
from pydantic import BaseModel,Field,ValidationError

LEDGER_ID='credential-status-ledger-v1'
STATUSES=['documented_award','preparation_goal','historical_preparation','explored','recommended','unconfirmed']
LABELS={'documented_award':'Documented earned credentials','preparation_goal':'Explicit preparation goal','historical_preparation':'Historical preparation — current status unconfirmed','explored':'Explored only','recommended':'Recommended pathways — no commitment confirmed','unconfirmed':'Unconfirmed'}

def canonical(text):return ' '.join(text.split())
def fingerprint(text):return hashlib.sha256(canonical(text).encode()).hexdigest()

class Proof(BaseModel):
    source_id:str=Field(min_length=1,max_length=100)
    source_sha256:str=Field(min_length=64,max_length=64)
    quote:str=Field(min_length=10,max_length=3000)
class CredentialFact(BaseModel):
    name:str=Field(min_length=1,max_length=160)
    aliases:list[str]=Field(default_factory=list,max_length=15)
    status:Literal['documented_award','preparation_goal','historical_preparation','explored','recommended','unconfirmed']
    note:str=Field(min_length=1,max_length=400)
    evidence:Proof
class CredentialLedger(BaseModel):
    format:Literal['credential_status_v1']
    as_of:str=Field(min_length=1,max_length=40)
    coverage:Proof
    facts:list[CredentialFact]=Field(min_length=1,max_length=30)

def is_status_question(question):
    text=question.lower()
    factual=bool(re.search(r'certific|credential|certified|\bexam\b|\bpassed\b',text))
    advice=bool(re.search(r'\bshould\b|\brecommend(?:ed|ation|ations)?\b|study plan|how (?:can|do|to).*prepar',text))
    explicit=bool(re.search(r'\bhas\b|\bhave\b|\bearned\b|\bpassed\b|\bpreparing\b|\bstatus\b|\bseparate\b',text))
    return factual and (explicit or not advice)

def _result(answer,sources=None,warnings=None):
    return {'kind':'source_lookup','answer':answer,'sources':sources or [],'warnings':warnings or ['Reviewed status lookup; no model call was made.'],'usage':{'provider':'reviewed_status_lookup','input_tokens':0,'output_tokens':0}}

def credential_status_lookup(question,store,public=True):
    if not is_status_question(question):return None
    records={r['id']:r for r in store.list(public=public) if r['status']=='confirmed'}
    record=records.get(LEDGER_ID)
    if not record:return _result('No reviewed certification-status ledger is available in this knowledge base. I cannot confirm earned credentials or classify preparation status from that absence.')
    try:ledger=CredentialLedger.model_validate(json.loads(record['body']))
    except (ValidationError,ValueError):return _result('The reviewed credential-status ledger needs correction before I can reliably classify credentials.')
    proofs=[ledger.coverage,*[f.evidence for f in ledger.facts]]
    for proof in proofs:
        source=records.get(proof.source_id)
        if source is None or fingerprint(source['body'])!=proof.source_sha256 or canonical(proof.quote) not in canonical(source['body']):
            return _result('Credential-status lookup needs review because a referenced source changed or is unavailable for this audience. I cannot reliably classify these credentials until the ledger is reconciled.')
    normalized=lambda s:' '+' '.join(re.findall(r'[a-z0-9]+',s.lower()))+' '
    query=normalized(question)
    selected=[f for f in ledger.facts if any(normalized(alias) in query for alias in [f.name,*f.aliases] if alias.strip())]
    if not selected:
        # Vendor-level questions can still target a supported subset.
        vendor=next((v for v in ['aws','snowpro','tableau','databricks'] if ' '+v+' ' in query),None)
        selected=[f for f in ledger.facts if vendor and vendor in f.name.lower()]
    overview=bool(re.search(r'\bwhich\b|\blist\b|\bany\b|\bwhat\b',question.lower()))
    if not selected and not overview:
        return _result('The requested credential is not identified in the reviewed status ledger. Its award or preparation status is unconfirmed here.')
    if not selected:selected=ledger.facts
    sources=[];by_source={}
    def cite(proof):
        if proof.source_id not in by_source:
            source=records[proof.source_id];ref=f'S{len(sources)+1}'
            card={'citation':ref,'record_id':source['id'],'title':source['title'],'body':proof.quote,'source':source['source'],'updated':source['updated'],'audience':source['audience'],'topic':'Certification preparation','position':0,'score':None}
            by_source[proof.source_id]=card;sources.append(card)
        card=by_source[proof.source_id]
        if canonical(proof.quote) not in canonical(card['body']):card['body']+='\n\n'+proof.quote
        return '['+card['citation']+']'
    lines=[f'Based on the reviewed records dated **{ledger.as_of}**:']
    awards=[f for f in selected if f.status=='documented_award']
    if not awards:
        lines.append('**Documented earned credentials:** No exam pass or credential award is confirmed by these reviewed records. This does not establish that no credentials have been earned. '+cite(ledger.coverage))
    for status in STATUSES:
        group=[f for f in selected if f.status==status]
        if not group:continue
        lines.append('**'+LABELS[status]+':**')
        lines.extend('- **'+f.name+'** — '+f.note+' '+cite(f.evidence) for f in group)
    return _result('\n\n'.join(lines),sources)
