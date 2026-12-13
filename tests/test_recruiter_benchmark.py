import argparse
import copy
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from scripts import recruiter_benchmark as bench


class RecruiterBenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = bench.DEFAULT_DATASET.read_bytes()
        cls.dataset = json.loads(cls.raw)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name) / 'run'
        self.calls = []

    def args(self, **changes):
        args = dict(live=True, base_url='https://portfolio.example', output=self.output,
                    cases=None, limit=3, delay=0, timeout=10,
                    app_revision=None, deployment_id=None)
        args.update(changes)
        return argparse.Namespace(**args)

    def client(self, origin, path, payload=None, timeout=60):
        self.calls.append((path, payload))
        if path == '/api/config':
            return 200, {'mode': 'public', 'provider': 'cloudflare', 'model': 'fixture-model'}
        if path == '/static/portfolio.json':
            return 200, json.loads((bench.ROOT / 'static/portfolio.json').read_text())
        return 200, {'kind': 'generated', 'answer': 'Fixture statement [S1].',
                     'sources': [{'record_id': 'identity', 'citation': 'S1',
                                  'title': 'Fixture only', 'body': 'Synthetic test response.'}],
                     'warnings': []}

    def capture(self, **changes):
        return bench.capture(self.dataset, self.raw, self.args(**changes), self.client, lambda _: None)

    def test_all_30_cases_have_resolvable_source_labels_and_expected_categories(self):
        report = bench.validate(self.dataset)
        self.assertEqual(report['cases'], 30)
        self.assertEqual(report['categories'], {'Experience': 6, 'Projects': 10,
                         'Technical decisions': 4, 'Certifications': 4, 'Missing information': 6})
        self.assertTrue(report['profile_matches_snapshot'])

    def test_worker_changes_can_be_compared_against_frozen_profile_and_labels(self):
        root = Path(self.tmp.name) / 'candidate'
        snapshot = self.dataset['source_snapshot']
        profile = root / snapshot['profile_path']
        profile.parent.mkdir(parents=True)
        profile.write_bytes((bench.ROOT / snapshot['profile_path']).read_bytes())
        worker = root / snapshot['worker_path']
        worker.parent.mkdir(parents=True)
        worker.write_text('// Synthetic changed implementation; not a deployed response.\n')
        labels_before = json.dumps(self.dataset, sort_keys=True)
        report = bench.validate(self.dataset, root=root)
        self.assertEqual(report['cases'], 30)
        self.assertTrue(report['profile_matches_snapshot'])
        self.assertFalse(report['worker_matches_reference_revision'])
        self.assertEqual(json.dumps(self.dataset, sort_keys=True), labels_before)

    def test_capture_records_reported_policy_version_and_marks_older_deployments_unknown(self):
        original = self.client
        def versioned(origin, path, payload=None, timeout=60):
            status, data = original(origin, path, payload, timeout)
            if path == '/api/config':
                data['answer_policy_version'] = 'fixture-policy-v2'
            return status, data
        bench.capture(self.dataset, self.raw, self.args(limit=1), versioned, lambda _: None)
        metadata = json.loads((self.output / 'run.json').read_text())
        self.assertEqual(metadata['answer_policy_version'], 'fixture-policy-v2')
        self.output = Path(self.tmp.name) / 'older'
        self.capture(limit=1)
        metadata = json.loads((self.output / 'run.json').read_text())
        self.assertEqual(metadata['answer_policy_version'], 'unknown')

    def test_duplicate_ids_and_profile_drift_stop_validation(self):
        invalid = copy.deepcopy(self.dataset)
        invalid['cases'][1]['id'] = invalid['cases'][0]['id']
        with self.assertRaisesRegex(ValueError, 'unique'):
            bench.validate(invalid)
        invalid = copy.deepcopy(self.dataset)
        invalid['source_snapshot']['profile_sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'profile changed'):
            bench.validate(invalid)

    def test_live_flag_required_before_any_network_request(self):
        with self.assertRaisesRegex(ValueError, '--live'):
            self.capture(live=False)
        self.assertEqual(self.calls, [])
        self.assertFalse(self.output.exists())

    def test_http_transport_identifies_get_and_post_requests_with_default_tls(self):
        for payload in (None, {'question': 'Fixture question'}):
            with self.subTest(payload=payload):
                response = MagicMock()
                response.status = 200
                response.read.return_value = b'{"mode":"public"}'
                with patch.object(bench, 'urlopen') as transport:
                    transport.return_value.__enter__.return_value = response
                    status, result = bench.request_json('https://portfolio.example', '/api/config', payload)
                request = transport.call_args.args[0]
                headers = {k.lower(): v for k, v in request.header_items()}
                self.assertEqual(headers['user-agent'], bench.USER_AGENT)
                self.assertEqual(headers['origin'], 'https://portfolio.example')
                self.assertEqual(request.get_method(), 'GET' if payload is None else 'POST')
                self.assertEqual(transport.call_args.kwargs, {'timeout': 60})
                self.assertEqual(transport.call_count, 1)
                self.assertEqual((status, result), (200, {'mode': 'public'}))

    def test_cloudflare_1010_preflight_reports_block_without_model_call_or_output(self):
        def denied(origin, path, payload=None, timeout=60):
            self.calls.append((path, payload))
            return 403, {'kind': 'http_error', 'detail': json.dumps({
                'error_code': 1010, 'title': 'Error 1010: Access denied',
                'error_name': 'browser_signature_banned'})}
        with self.assertRaisesRegex(ValueError, r'/api/config: HTTP 403, Cloudflare Error 1010'):
            bench.capture(self.dataset, self.raw, self.args(), denied)
        self.assertEqual(self.calls, [('/api/config', None)])
        self.assertFalse(self.output.exists())

    def test_profile_http_denial_is_not_reported_as_source_drift(self):
        original = self.client
        def denied(origin, path, payload=None, timeout=60):
            if path == '/static/portfolio.json':
                return 403, {'kind': 'http_error', 'detail': 'Access denied'}
            return original(origin, path, payload, timeout)
        with self.assertRaisesRegex(ValueError, r'/static/portfolio.json: HTTP 403'):
            bench.capture(self.dataset, self.raw, self.args(), denied)
        self.assertFalse(any(path == '/api/chat' for path, _ in self.calls))
        self.assertFalse(self.output.exists())

    def test_wrong_provider_reports_observed_configuration(self):
        def local(origin, path, payload=None, timeout=60):
            return 200, {'mode': 'public', 'provider': 'ollama'}
        with self.assertRaisesRegex(ValueError, "mode='public', provider='ollama'"):
            bench.capture(self.dataset, self.raw, self.args(), local)
        self.assertFalse(self.output.exists())

    def test_non_json_preflight_response_names_the_endpoint(self):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b'<html>Unexpected response</html>'
        with patch.object(bench, 'urlopen') as transport:
            transport.return_value.__enter__.return_value = response
            with self.assertRaisesRegex(ValueError, r'/api/config returned HTTP 200 without valid JSON'):
                bench.request_json('https://portfolio.example', '/api/config')
        self.assertEqual(transport.call_count, 1)

    def test_hosted_profile_drift_stops_before_model_calls(self):
        original = self.client
        def drift(origin, path, payload=None, timeout=60):
            if path == '/static/portfolio.json':
                return 200, {'updated': 'different'}
            return original(origin, path, payload, timeout)
        with self.assertRaisesRegex(ValueError, 'differs'):
            bench.capture(self.dataset, self.raw, self.args(), drift)
        self.assertFalse(any(path == '/api/chat' for path, _ in self.calls))

    def test_capture_preserves_raw_sources_and_empty_history_without_grading(self):
        self.capture()
        rows = [json.loads(x) for x in (self.output / 'responses.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]['response']['sources'][0]['body'], 'Synthetic test response.')
        for path, payload in self.calls:
            if path == '/api/chat':
                self.assertEqual(payload['history'], [])
        report = bench.summarize(self.output)
        self.assertEqual(report['reviewed_cases'], 0)
        self.assertIsNone(report['manual_case_pass_rate'])
        self.assertIsNone(report['dimension_scores']['factual_support']['mean_0_to_2'])
        self.assertEqual(report['response_kinds'], {'generated': 3})

    def test_unknown_citation_and_source_id_checks_do_not_establish_entailment(self):
        case = self.dataset['cases'][0]
        response = {'kind': 'generated', 'answer': 'An unsupported claim [S1] and [S99].',
                    'sources': [{'record_id': 'identity', 'citation': 'S1'}]}
        result = bench.diagnostics(case, response)
        self.assertEqual(result['unknown_citation_ids'], ['S99'])
        self.assertEqual(result['missing_source_groups'], [])
        self.assertNotIn('factual_support', result)

    def test_quota_fallback_is_saved_and_stops_without_retry(self):
        original = self.client
        def fallback(origin, path, payload=None, timeout=60):
            if path == '/api/chat':
                self.calls.append((path, payload))
                return 200, {'kind': 'evidence', 'answer': None, 'sources': [],
                             'warnings': ['Live AI is temporarily unavailable or its free allowance has been reached.']}
            return original(origin, path, payload, timeout)
        bench.capture(self.dataset, self.raw, self.args(), fallback)
        meta = json.loads((self.output / 'run.json').read_text())
        self.assertEqual(meta['captured_cases'], 1)
        self.assertEqual(meta['state'], 'stopped_on_error_or_service_fallback')
        self.assertEqual(sum(path == '/api/chat' for path, _ in self.calls), 1)

    def test_http_rate_limit_stops_and_partial_review_cannot_be_complete(self):
        original = self.client
        def limited(origin, path, payload=None, timeout=60):
            if path == '/api/chat':
                return 429, {'kind': 'http_error', 'detail': 'rate limit'}
            return original(origin, path, payload, timeout)
        bench.capture(self.dataset, self.raw, self.args(), limited)
        report = bench.summarize(self.output)
        self.assertEqual(report['captured_cases'], 1)
        self.assertFalse(report['full_30_case_review_complete'])

    def test_malformed_response_is_recorded_as_error(self):
        original = self.client
        def malformed(origin, path, payload=None, timeout=60):
            if path == '/api/chat':
                return 200, {'kind': 'generated', 'answer': 'text', 'sources': [None]}
            return original(origin, path, payload, timeout)
        bench.capture(self.dataset, self.raw, self.args(), malformed)
        report = bench.summarize(self.output)
        self.assertEqual(report['response_kinds'], {'request_error': 1})

    def test_nontext_evidence_answer_is_recorded_without_crashing(self):
        original = self.client
        def malformed(origin, path, payload=None, timeout=60):
            if path == '/api/chat':
                return 200, {'kind': 'evidence', 'answer': 42, 'sources': []}
            return original(origin, path, payload, timeout)
        bench.capture(self.dataset, self.raw, self.args(), malformed)
        report = bench.summarize(self.output)
        self.assertEqual(report['response_kinds'], {'request_error': 1})

    def test_existing_run_and_preparation_files_are_preserved(self):
        self.capture()
        before = (self.output / 'responses.jsonl').read_bytes()
        with self.assertRaises(FileExistsError):
            self.capture()
        self.assertEqual((self.output / 'responses.jsonl').read_bytes(), before)
        prepared = Path(self.tmp.name) / 'prepared'
        bench.prepare(self.dataset, prepared)
        with self.assertRaisesRegex(ValueError, 'preserve edits'):
            bench.prepare(self.dataset, prepared)

    def test_incomplete_review_is_rejected_and_critical_errors_override_scores(self):
        self.capture(limit=1)
        path = self.output / 'reviews.csv'
        with path.open(newline='') as f:
            rows = list(csv.DictReader(f))
        row = rows[0]
        row.update(review_status='reviewed', reviewer='Fixture reviewer',
                   reviewed_at='2026-12-12', evidence_notes='Fixture-only grading.', critical_error='true')
        def save():
            with path.open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=bench.COLUMNS);writer.writeheader();writer.writerows(rows)
        save()
        with self.assertRaisesRegex(ValueError, 'Required score'):
            bench.summarize(self.output)
        for d in self.dataset['cases'][0]['required_dimensions']:
            row[d] = '2'
        save()
        report = bench.summarize(self.output)
        self.assertEqual(report['manual_case_outcomes'], {'fail': 1})
        self.assertEqual(report['critical_error_case_ids'], ['EXP01'])
        self.assertIsNone(report['manual_case_pass_rate'])

    def test_full_pass_rate_requires_all_30_human_reviews(self):
        with patch('builtins.print'):
            self.capture(limit=30)
        path = self.output / 'reviews.csv'
        with path.open(newline='') as f:
            rows = list(csv.DictReader(f))
        by_id = {c['id']: c for c in self.dataset['cases']}
        for row in rows:
            row.update(review_status='reviewed', reviewer='Synthetic test reviewer',
                       reviewed_at='2026-12-12', evidence_notes='Fixture-only score for aggregation test.',
                       critical_error='false')
            for dimension in by_id[row['case_id']]['required_dimensions']:
                row[dimension] = '2'
        def save():
            with path.open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=bench.COLUMNS)
                writer.writeheader(); writer.writerows(rows)
        rows[-1]['review_status'] = 'unreviewed'
        save()
        self.assertIsNone(bench.summarize(self.output)['manual_case_pass_rate'])
        rows[-1]['review_status'] = 'reviewed'
        save()
        report = bench.summarize(self.output)
        self.assertEqual(report['reviewed_cases'], 30)
        self.assertTrue(report['full_30_case_review_complete'])
        self.assertEqual(report['manual_case_pass_rate'], 1.0)
        self.assertEqual(report['dimension_scores']['factual_support']['n'], 30)

    def test_snapshot_tampering_and_spreadsheet_formula_cells(self):
        self.capture(limit=1)
        (self.output / 'questions.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'fingerprint changed'):
            bench.summarize(self.output)
        self.assertEqual(bench.csv_text('=HYPERLINK("x")'), '\'=HYPERLINK("x")')
        self.assertEqual(bench.csv_text('Normal text'), 'Normal text')

    def test_target_url_rejects_embedded_credentials_and_remote_plain_http(self):
        for url in ['https://name:password@example.com', 'http://example.com', 'https://example.com/?key=x']:
            with self.assertRaises(ValueError):
                bench.origin_url(url)
        self.assertEqual(bench.origin_url('http://127.0.0.1:8000/'), 'http://127.0.0.1:8000')


if __name__ == '__main__':
    unittest.main()
