"""Prepare, capture, and review the public recruiter development benchmark.

Standard library only. Live requests require the explicit --live flag. Mechanical
citation/source-ID checks are diagnostics, never factual accuracy grades.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / 'benchmarks/recruiter-v1/questions.json'
USER_AGENT = 'AI-Himanshu-Benchmark/1.0 (+https://github.com/Himalytics/ai-himanshu)'
DIMENSIONS = ('retrieval_coverage', 'project_isolation', 'factual_support',
              'citation_support', 'status_preservation', 'abstention',
              'usefulness', 'operating_behavior')
COLUMNS = ['case_id', 'category', 'question', 'expected_behavior', 'expected_facts',
           'critical_errors_to_watch', 'response_kind', 'answer', 'source_ids',
           'review_status', 'reviewer', 'reviewed_at', 'critical_error',
           *DIMENSIONS, 'evidence_notes']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def pointer(document, path):
    if not path.startswith('/'):
        raise ValueError('Evidence pointer must start with /.')
    value = document
    for token in path[1:].split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def validate(dataset, root=ROOT):
    if dataset.get('schema_version') != 1 or tuple(dataset.get('dimensions', [])) != DIMENSIONS:
        raise ValueError('Unsupported benchmark schema or dimensions.')
    snapshot = dataset['source_snapshot']
    profile_bytes = (root / snapshot['profile_path']).read_bytes()
    if digest(profile_bytes) != snapshot['profile_sha256']:
        raise ValueError('Public profile changed. Review labels and version the evidence snapshot before capture.')
    profile = json.loads(profile_bytes)
    known = {'identity', 'career', 'education', 'skills', 'credentials'} | {p['id'] for p in profile['projects']}
    worker = (root / snapshot['worker_path']).read_bytes()
    same_worker = digest(worker) == snapshot['worker_sha256']
    cases = dataset['cases']
    ids = [c['id'] for c in cases]
    if len(cases) != 30 or len(set(ids)) != 30:
        raise ValueError('The benchmark must contain exactly 30 unique case IDs.')
    for case in cases:
        if not case['question'].strip() or len(case['question']) > 2000:
            raise ValueError(f"Invalid question: {case['id']}")
        if not case['expected_facts'] or not case['critical_errors']:
            raise ValueError(f"Missing review labels: {case['id']}")
        if not set(case['required_dimensions']) <= set(DIMENSIONS):
            raise ValueError(f"Unknown review dimension: {case['id']}")
        for ref in case['evidence_refs']:
            if ref['record_id'] not in known:
                raise ValueError(f"Unknown source ID: {ref['record_id']}")
            for path in ref['pointers']:
                if pointer(profile, path) in ('', None):
                    raise ValueError(f'Empty evidence: {path}')
        for group in case['expected_source_groups']:
            if not group or not set(group) <= known:
                raise ValueError(f"Invalid source group: {case['id']}")
        # The pinned baseline is immutable. A later retriever implementation may
        # change without changing the question set; record that distinction.
        if same_worker:
            for ref in case.get('code_evidence', []):
                code = (root / ref['path']).read_text()
                if not all(fragment in code for fragment in ref['fragments']):
                    raise ValueError(f"Code evidence missing: {case['id']}")
    return {'cases': len(cases), 'categories': dict(Counter(c['category'] for c in cases)),
            'profile_matches_snapshot': True, 'worker_matches_reference_revision': same_worker,
            'label_status': dataset['label_status']}


def csv_text(value):
    text = str(value)
    # CSV quoting alone does not stop spreadsheet formulas in model output.
    return "'" + text if text.startswith(('=', '+', '-', '@', '\t', '\r')) else text


def write_review(path, cases, results=()):
    by_id = {r['case_id']: r for r in results}
    with path.open('w', newline='', encoding='utf-8') as out:
        writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for case in cases:
            response = by_id.get(case['id'], {}).get('response', {})
            row = dict.fromkeys(COLUMNS, '')
            row.update(case_id=case['id'], category=case['category'], question=case['question'],
                       expected_behavior=case['expected_behavior'],
                       expected_facts=' | '.join(case['expected_facts']),
                       critical_errors_to_watch=' | '.join(case['critical_errors']),
                       response_kind=response.get('kind', ''), answer=response.get('answer') or '',
                       source_ids=', '.join(s.get('record_id', '') for s in response.get('sources', [])),
                       review_status='unreviewed')
            for dimension in DIMENSIONS:
                if dimension not in case['required_dimensions']:
                    row[dimension] = 'NA'
            writer.writerow({key: csv_text(value) for key, value in row.items()})


def prepare(dataset, output):
    output.mkdir(parents=True, exist_ok=True)
    targets = [output / 'QUESTIONS.md', output / 'review-template.csv']
    if any(p.exists() for p in targets):
        raise ValueError('Review files already exist; use a new output directory to preserve edits.')
    lines = ['# Recruiter development benchmark — 30 questions', '',
             'Source-derived draft labels; owner review pending. No answers have been scored.', '',
             dataset['purpose'], '',
             f"Profile snapshot: {dataset['source_snapshot']['profile_updated']}. "
             f"Reference commit: `{dataset['source_snapshot']['revision']}`.", '',
             'Review against [the rubric](../../docs/RECRUITER_BENCHMARK.md). '
             'Source IDs below are record IDs, not response-local citation labels such as S1.', '']
    for case in dataset['cases']:
        lines.extend([f"## {case['id']} · {case['category']}", '', case['question'], '',
                      f"Expected behavior: **{case['expected_behavior']}**.", '', 'Expected content:', ''])
        lines.extend('- ' + fact for fact in case['expected_facts'])
        lines.extend(['', 'Critical failures:', ''])
        lines.extend('- ' + error for error in case['critical_errors'])
        lines.extend(['', 'Evidence anchors:', ''])
        for ref in case['evidence_refs']:
            lines.append(f"- `{ref['record_id']}`: " + ', '.join('`' + p + '`' for p in ref['pointers']))
        for ref in case.get('code_evidence', []):
            lines.append(f"- Pinned code: `{ref['path']}`; fragments: " + ', '.join('`' + x + '`' for x in ref['fragments']))
        if not case['evidence_refs']:
            lines.append('- No positive supporting fact is expected; the public snapshot omits this information.')
        lines.append('')
    targets[0].write_text('\n'.join(lines) + '\n')
    write_review(targets[1], dataset['cases'])


def diagnostics(case, response):
    sources = response.get('sources', [])
    ids = {s.get('record_id') for s in sources}
    citations = set(re.findall(r'\[(S\d+)\]', response.get('answer') or ''))
    supplied = {s.get('citation') for s in sources}
    groups = case['expected_source_groups']
    return {'missing_source_groups': [g for g in groups if not ids.intersection(g)],
            'source_group_hits': sum(bool(ids.intersection(g)) for g in groups),
            'source_group_total': len(groups),
            'unknown_citation_ids': sorted(citations - supplied),
            'generated_without_citations': response.get('kind') == 'generated' and not citations,
            'scope': 'Identifier checks only. Read the excerpts to judge coverage and factual support.'}


def origin_url(value):
    url = urlsplit(value)
    if url.scheme not in ('https', 'http') or not url.hostname or url.username or url.password:
        raise ValueError('Use a public HTTPS origin, without credentials.')
    if url.scheme == 'http' and url.hostname not in ('localhost', '127.0.0.1', '::1'):
        raise ValueError('Plain HTTP is allowed only for local test servers.')
    if url.path not in ('', '/') or url.query or url.fragment:
        raise ValueError('Use an origin URL without a path, query, or fragment.')
    return value.rstrip('/')


def request_json(origin, path, payload=None, timeout=60):
    raw = None if payload is None else json.dumps(payload).encode()
    # workers.dev BIC rejects some library defaults. Identify this application
    # as Cloudflare documents, retaining urllib's default TLS verification.
    headers = {'Accept': 'application/json', 'Origin': origin, 'User-Agent': USER_AGENT}
    if raw is not None:
        headers['Content-Type'] = 'application/json'
    req = Request(origin + path, data=raw, headers=headers)
    try:
        with urlopen(req, timeout=timeout) as response:
            body = response.read(1_000_001)
            if len(body) > 1_000_000:
                raise ValueError('Response exceeded the capture limit.')
            try:
                return response.status, json.loads(body)
            except json.JSONDecodeError as error:
                raise ValueError(f'{path} returned HTTP {response.status} without valid JSON.') from error
    except HTTPError as error:
        return error.code, {'kind': 'http_error', 'detail': error.read(4096).decode(errors='replace')}


def preflight_response(status, payload, path):
    if status != 200:
        detail = payload.get('detail', '') if isinstance(payload, dict) else ''
        try:
            diagnostic = json.loads(detail) if isinstance(detail, str) else detail
        except (json.JSONDecodeError, TypeError):
            diagnostic = None
        if isinstance(diagnostic, dict) and diagnostic.get('error_code') == 1010:
            raise ValueError(
                f'{path}: HTTP {status}, Cloudflare Error 1010: client signature denied before the Worker. '
                'Capture stopped without chat requests or automatic retries. '
                'Check Cloudflare client-access policy before retrying.')
        raise ValueError(f'{path}: HTTP {status} during preflight. No chat requests were sent.')
    if not isinstance(payload, dict):
        raise ValueError(f'{path}: expected a JSON object. No chat requests were sent.')
    return payload


def capture(dataset, dataset_bytes, args, client=request_json, pause=time.sleep):
    if not args.live:
        raise ValueError('Live capture requires --live and uses the provider allowance.')
    origin = origin_url(args.base_url)
    selected = set(args.cases.split(',')) if args.cases else None
    all_ids = {c['id'] for c in dataset['cases']}
    if selected is not None and (not selected or not selected <= all_ids):
        raise ValueError('Unknown or empty case selection.')
    cases = [c for c in dataset['cases'] if selected is None or c['id'] in selected][:args.limit]
    if not cases or not 1 <= args.limit <= 30 or not 0 <= args.delay <= 60 or not 0 < args.timeout <= 180:
        raise ValueError('Use limit 1–30, delay 0–60 seconds, and timeout 1–180 seconds.')
    status, config = client(origin, '/api/config', timeout=args.timeout)
    config = preflight_response(status, config, '/api/config')
    if config.get('mode') != 'public' or config.get('provider') != 'cloudflare':
        raise ValueError(
            'This version targets the public Cloudflare Worker; '
            f"received mode={config.get('mode')!r}, provider={config.get('provider')!r}. "
            'No chat requests were sent.')
    status, profile = client(origin, '/static/portfolio.json', timeout=args.timeout)
    profile = preflight_response(status, profile, '/static/portfolio.json')
    local_profile = json.loads((ROOT / dataset['source_snapshot']['profile_path']).read_text())
    if status != 200 or profile != local_profile:
        raise ValueError('Hosted public profile differs from the labeled snapshot; no chat requests were sent.')
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    metadata = {'benchmark_id': dataset['benchmark_id'], 'started_at': now(),
                'question_set_sha256': digest(dataset_bytes), 'label_status': dataset['label_status'],
                'source_snapshot': dataset['source_snapshot'], 'target': origin,
                'provider': config.get('provider'), 'model': config.get('model', 'unknown'),
                'request_user_agent': USER_AGENT,
                'answer_policy_version': config.get('answer_policy_version', 'unknown'),
                'reported_application_revision': args.app_revision or 'unknown',
                'reported_deployment_id': args.deployment_id or 'unknown',
                'selected_case_ids': [c['id'] for c in cases], 'dataset_cases': 30,
                'history_policy': 'Each question starts with an empty history.',
                'latency_scope': 'Client elapsed time for the complete non-streaming HTTP response; not TTFT.',
                'retries': 0, 'state': 'in_progress', 'semantic_review': 'pending'}
    (output / 'questions.json').write_bytes(dataset_bytes)
    records = []
    def checkpoint():
        (output / 'run.json').write_text(json.dumps(metadata, indent=2) + '\n')
        write_review(output / 'reviews.csv', cases, records)
    checkpoint()
    try:
        with (output / 'responses.jsonl').open('x') as stream:
            for i, case in enumerate(cases):
                start = time.perf_counter()
                try:
                    status, response = client(origin, '/api/chat',
                        {'question': case['question'], 'mode': 'recruiter', 'history': []}, args.timeout)
                    if not isinstance(response, dict):
                        raise ValueError('Unexpected response structure.')
                    sources = response.get('sources', [])
                    warnings = response.get('warnings', [])
                    if (not isinstance(sources, list) or not all(isinstance(s, dict) for s in sources)
                            or not isinstance(warnings, list) or not all(isinstance(w, str) for w in warnings)):
                        raise ValueError('Unexpected source or warning structure.')
                    if response.get('answer') is not None and not isinstance(response['answer'], str):
                        raise ValueError('Answer must be text or null.')
                    if any(not isinstance(s.get(key, ''), str)
                           for s in sources for key in ('record_id', 'citation')):
                        raise ValueError('Source identifiers must be text.')
                    if response.get('kind') in ('generated', 'source_lookup') and (
                            not isinstance(response.get('answer'), str) or not response['answer'].strip()):
                        raise ValueError('Generated or reviewed answer is empty.')
                    if status == 200 and response.get('kind') not in ('generated', 'source_lookup', 'evidence'):
                        raise ValueError('Unknown response kind.')
                except (URLError, TimeoutError, ValueError, OSError) as error:
                    status, response = None, {'kind': 'request_error', 'detail': str(error)}
                record = {'case_id': case['id'], 'question': case['question'], 'captured_at': now(),
                          'http_status': status, 'elapsed_seconds': round(time.perf_counter() - start, 4),
                          'response': response, 'diagnostics': diagnostics(case, response)}
                records.append(record)
                stream.write(json.dumps(record, ensure_ascii=False) + '\n'); stream.flush()
                print(f"{case['id']}: {response.get('kind')} ({record['elapsed_seconds']:.2f}s)", flush=True)
                checkpoint()
                warnings = ' '.join(response.get('warnings', []))
                service_fallback = response.get('kind') == 'evidence' and bool(re.search(
                    r'temporarily unavailable|allowance|not connected|usage limit', warnings, re.I))
                if status != 200 or service_fallback:
                    metadata['state'] = 'stopped_on_error_or_service_fallback'
                    break
                if i + 1 < len(cases):
                    pause(args.delay)
            else:
                metadata['state'] = 'captured'
    except KeyboardInterrupt:
        metadata['state'] = 'interrupted'
    finally:
        metadata['finished_at'] = now(); metadata['captured_cases'] = len(records); checkpoint()
    return output


def summarize(output):
    metadata = json.loads((output / 'run.json').read_text())
    raw = (output / 'questions.json').read_bytes()
    if digest(raw) != metadata['question_set_sha256']:
        raise ValueError('Captured question-set fingerprint changed.')
    dataset = json.loads(raw)
    cases = {c['id']: c for c in dataset['cases']}
    records = [json.loads(line) for line in (output / 'responses.jsonl').read_text().splitlines() if line.strip()]
    captured = {r['case_id']: r for r in records}
    if len(captured) != len(records) or not set(captured) <= set(metadata['selected_case_ids']):
        raise ValueError('Duplicate or unexpected captured case IDs.')
    with (output / 'reviews.csv').open(newline='') as source:
        reviews = list(csv.DictReader(source))
    ids = [r['case_id'] for r in reviews]
    if len(set(ids)) != len(ids) or set(ids) != set(metadata['selected_case_ids']):
        raise ValueError('Review sheet must contain exactly the selected case IDs.')
    outcomes = Counter(); values = {d: [] for d in DIMENSIONS}; critical = []; reviewed = set()
    for review in reviews:
        status = review['review_status'].strip()
        if status in ('', 'unreviewed'):
            continue
        if status != 'reviewed':
            raise ValueError('Review status must be unreviewed or reviewed.')
        id = review['case_id']; case = cases[id]
        if id not in captured or not all(review[k].strip() for k in ('reviewer', 'reviewed_at', 'evidence_notes')):
            raise ValueError(f'Missing captured answer or review attribution/notes: {id}')
        if review['critical_error'] not in ('true', 'false'):
            raise ValueError(f'Critical-error judgment required: {id}')
        required = []
        for dimension in DIMENSIONS:
            score = review[dimension].strip()
            if dimension in case['required_dimensions']:
                if score not in ('0', '1', '2'):
                    raise ValueError(f'Required score missing: {id}/{dimension}')
                value = int(score); values[dimension].append(value); required.append(value)
            elif score != 'NA':
                raise ValueError(f'Use NA for an inapplicable dimension: {id}/{dimension}')
        if review['critical_error'] == 'true':
            critical.append(id)
        outcome = 'fail' if id in critical or 0 in required else 'partial' if 1 in required else 'pass'
        outcomes[outcome] += 1; reviewed.add(id)
    complete = len(captured) == 30 and len(reviewed) == 30
    kinds = Counter(r['response'].get('kind', 'unknown') for r in records)
    latency = {}
    for kind in kinds:
        sample = sorted(r['elapsed_seconds'] for r in records if r['response'].get('kind') == kind)
        latency[kind] = {'n': len(sample), 'median_seconds': statistics.median(sample),
                         'p95_nearest_rank_seconds': sample[max(0, math.ceil(.95 * len(sample)) - 1)]}
    return {'benchmark_id': metadata['benchmark_id'], 'dataset_cases': 30,
            'selected_cases': len(metadata['selected_case_ids']), 'captured_cases': len(captured),
            'reviewed_cases': len(reviewed), 'unreviewed_selected_cases': len(ids) - len(reviewed),
            'response_kinds': dict(kinds), 'latency_by_kind': latency,
            'manual_case_outcomes': dict(outcomes), 'critical_error_case_ids': critical,
            'dimension_scores': {d: {'mean_0_to_2': statistics.mean(v) if v else None, 'n': len(v)} for d, v in values.items()},
            'full_30_case_review_complete': complete,
            'manual_case_pass_rate': outcomes['pass'] / 30 if complete else None,
            'scope': 'Source-derived development set. Manual case-level judgments, not independent accuracy, claim-level entailment rates, or human personality fidelity.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=DEFAULT_DATASET)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('validate')
    prep = sub.add_parser('prepare'); prep.add_argument('--output', type=Path, required=True)
    run = sub.add_parser('run'); run.add_argument('--live', action='store_true')
    run.add_argument('--base-url', default='https://ai-himanshu.himalytics.workers.dev')
    run.add_argument('--output', type=Path, required=True)
    run.add_argument('--cases'); run.add_argument('--limit', type=int, default=30)
    run.add_argument('--delay', type=float, default=2); run.add_argument('--timeout', type=float, default=60)
    run.add_argument('--app-revision'); run.add_argument('--deployment-id')
    report = sub.add_parser('report'); report.add_argument('--run', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'report':
            print(json.dumps(summarize(args.run), indent=2)); return 0
        raw = args.dataset.read_bytes(); dataset = json.loads(raw)
        result = validate(dataset)
        if args.command == 'validate':
            print(json.dumps(result, indent=2))
        elif args.command == 'prepare':
            prepare(dataset, args.output); print(f'Review files prepared in {args.output}. No model was called.')
        else:
            output = capture(dataset, raw, args)
            print(f'Capture saved in {output}. Human review is pending.')
        return 0
    except (ValueError, KeyError, IndexError, OSError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    sys.exit(main())
