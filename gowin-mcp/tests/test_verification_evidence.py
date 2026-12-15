from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_server as fixtures

server = fixtures.server


class SimulationEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / '中文工程'
        self.root.mkdir()
        self.project = fixtures.GowinMcpTests().write_project(self.root, [])
        self.log = self.root / 'transcript.log'
        env = patch.dict(os.environ, {'GOWIN_ALLOWED_ROOTS': str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    def assess(self, content, **kwargs):
        self.log.write_text(content, encoding='utf-8')
        return server.gowin_simulation_evidence(str(self.project), self.log.name, 'TEST_PASS', **kwargs)

    def test_exact_marker_and_hash_do_not_certify_regression(self):
        result = self.assess('# TEST_PASS\n# Errors: 0, Warnings: 0\n', exit_code=0)
        self.assertEqual(result['status'], 'pass-marker-observed')
        self.assertEqual(result['pass_marker_lines'], [1])
        self.assertEqual(result['log_sha256'], hashlib.sha256(self.log.read_bytes()).hexdigest())
        self.assertEqual(result['exit_code_source'], 'caller')
        self.assertFalse(result['source_run_provenance_verified'])
        self.assertFalse(result['regression_accepted'])

    def test_embedded_or_echoed_marker_never_passes(self):
        for content in ('', 'compile successful\n', 'NOT_TEST_PASS\n',
                        '# echo TEST_PASS\n', 'TEST_PASS extra\n', '$display("TEST_PASS");\n'):
            with self.subTest(content=content):
                result = self.assess(content, exit_code=0)
                self.assertEqual(result['status'], 'incomplete')
                self.assertEqual(result['pass_marker_count'], 0)

    def test_error_wins_before_or_after_success(self):
        for diagnostic in ('# ** Error: failed elaboration', 'FATAL: tb.sv:12:',
                           'FAIL mismatch', '[FAIL] tb_audio', '# ** Failure: assertion',
                           'Traceback (most recent call last):', 'Errors: 1, Warnings: 0',
                           'passed: 5, failed: 1', 'TIMEOUT: wait for ready', 'simulation timed out'):
            for content in (diagnostic + '\nTEST_PASS\n', 'TEST_PASS\n' + diagnostic):
                with self.subTest(diagnostic=diagnostic, content=content):
                    result = self.assess(content, exit_code=0)
                    self.assertEqual(result['status'], 'failed')
                    self.assertEqual(result['failure_count'], 1)
                    self.assertIn(result['first_failure']['line'], (1, 2))

    def test_exit_status_is_required_and_nonzero_fails(self):
        self.assertEqual(self.assess('TEST_PASS\n')['status'], 'incomplete')
        self.assertEqual(self.assess('TEST_PASS\n', exit_code=3)['status'], 'failed')

    def test_repeated_runs_are_ambiguous(self):
        result = self.assess('TEST_PASS\nrestart\nTEST_PASS\n', exit_code=0)
        self.assertEqual(result['status'], 'ambiguous')
        self.assertEqual(result['pass_marker_count'], 2)

    def test_newer_input_invalidates_marker(self):
        self.log.write_text('TEST_PASS\n')
        age = self.project.stat().st_mtime - 10
        os.utime(self.log, (age, age))
        result = server.gowin_simulation_evidence(str(self.project), self.log.name, 'TEST_PASS', 0)
        self.assertEqual(result['status'], 'stale')

    def test_diagnostics_are_bounded_without_losing_counts(self):
        result = self.assess('ERROR: bad\n' * 200 + 'TEST_PASS\n', exit_code=0)
        self.assertEqual(result['failure_count'], 200)
        self.assertEqual(len(result['failures']), 20)
        self.assertTrue(result['diagnostics_truncated'])
        self.assertEqual(result['first_failure']['line'], 1)

    def test_large_log_is_rejected_not_partially_accepted(self):
        with patch.object(server, 'MAX_SIMULATION_LOG_BYTES', 64):
            with self.assertRaises(ValueError):
                self.assess('TEST_PASS\n' + 'x' * 64, exit_code=0)

    def test_paths_and_arguments_fail_closed(self):
        for log_path in ('../outside.log', str(self.root.parent / 'outside.log')):
            with self.subTest(log_path=log_path), self.assertRaises(PermissionError):
                server.gowin_simulation_evidence(str(self.project), log_path, 'TEST_PASS', 0)
        for marker in ('', 'a\nb', 'x' * 513):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                server.gowin_simulation_evidence(str(self.project), 'transcript.log', marker, 0)
        with self.assertRaises(ValueError):
            server.gowin_simulation_evidence(str(self.project), 'transcript.log', 'TEST_PASS', True)
        with self.assertRaises(ValueError):
            server.gowin_simulation_evidence(str(self.project), 'data.bin', 'TEST_PASS', 0)

    def test_text_encodings_and_damaged_text(self):
        for encoding in ('utf-8-sig', 'gb18030'):
            with self.subTest(encoding=encoding):
                self.log.write_bytes('仿真\nTEST_PASS\n'.encode(encoding))
                result = server.gowin_simulation_evidence(str(self.project), self.log.name, 'TEST_PASS', 0)
                self.assertEqual(result['status'], 'pass-marker-observed')
                self.assertEqual(result['encoding'], encoding)
        self.assertEqual(self.assess('TEST_PASS\n\x00', exit_code=0)['status'], 'incomplete')

    def test_mcp_dispatch_exposes_read_only_evidence(self):
        self.log.write_text('TEST_PASS\n')
        result = server._call_tool('gowin_simulation_evidence', {
            'project_file': str(self.project), 'log_path': self.log.name,
            'pass_marker': 'TEST_PASS', 'exit_code': 0})
        self.assertEqual(result['status'], 'pass-marker-observed')
        self.assertIn('gowin_simulation_evidence', [tool['name'] for tool in server.TOOLS])


class FourCheckTimingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        helper = fixtures.GowinMcpTests()
        self.project = helper.write_project(self.root, [])
        self.report = helper.write_timing_report(self.root)
        # Retain the fixture's coverage gap: complete checks alone cannot certify coverage.
        self.base = self.report.read_text()
        env = patch.dict(os.environ, {'GOWIN_ALLOWED_ROOTS': str(self.root)})
        env.start()
        self.addCleanup(env.stop)

    @staticmethod
    def analysis(name, slack, count=None):
        summary = '' if count is None else (
            f'<tr><td>Numbers of {name.title()} Violated Endpoints</td><td>{count}</td></tr>')
        table = (f'<h4>Report Command:report_timing -{name} -max_paths 25</h4><table>'
                 '<tr><th>Path Number</th><th>Path Slack</th><th>From Node</th><th>To Node</th></tr>'
                 f'<tr><td>1</td><td>{slack}</td><td>rst/Q</td><td>ff/CLEAR</td></tr></table>')
        return summary, table

    def write_checks(self, recovery='8.387', removal='0.253', count=None):
        summary = ''
        tables = ''
        for name, slack in [('recovery', recovery), ('removal', removal)]:
            row, table = self.analysis(name, slack, count)
            summary += row
            tables += table
        body = self.base.replace('</table>', summary + '</table>', 1)
        self.report.write_text(body.replace('</body>', tables + '</body>'))

    def summary(self, **kwargs):
        return server.gowin_timing_summary(str(self.project), **kwargs)

    def test_missing_counts_stay_unknown_even_with_positive_samples(self):
        self.write_checks()
        compatible = self.summary()
        self.assertTrue(compatible['timing_constraints_met'])
        self.assertFalse(compatible['four_checks_complete'])
        self.assertFalse(compatible['four_checks_met'])
        self.assertIsNone(compatible['sta']['recovery_violated_endpoints'])
        self.assertEqual(compatible['worst_recovery_slack_ns'], 8.387)
        strict = self.summary(required_checks=list(server.TIMING_CHECKS))
        self.assertEqual(strict['status'], 'incomplete')
        self.assertEqual(strict['checks']['recovery']['reported_violating_paths'], 0)

    def test_negative_async_check_blocks_even_legacy_scope(self):
        for recovery, removal in [('-0.010', '0.253'), ('8.387', '-0.050')]:
            with self.subTest(recovery=recovery, removal=removal):
                self.write_checks(recovery, removal)
                result = self.summary(max_paths=1)
                self.assertEqual(result['status'], 'violated')
                self.assertFalse(result['timing_constraints_met'])

    def test_summary_violation_is_not_hidden_by_positive_printed_paths(self):
        self.write_checks(count=1)
        self.assertEqual(self.summary()['status'], 'violated')

    def test_complete_counts_and_slacks_still_require_clock_coverage(self):
        self.write_checks(count=0)
        result = self.summary(required_checks=list(server.TIMING_CHECKS))
        self.assertTrue(result['four_checks_complete'])
        self.assertFalse(result['four_checks_met'])
        self.assertEqual(result['status'], 'met-with-coverage-gaps')
        body = self.report.read_text().replace(
            'create_clock -name clk -period 20 [get_ports {clk}]</td></tr>',
            'create_clock -name clk -period 20 [get_ports {clk}]</td></tr>'
            '<tr><td>TC_CLOCK</td><td>Actived</td><td>create_clock -name fabric_clk -period 10 [get_ports {fabric_clk}]</td></tr>')
        self.report.write_text(body)
        self.assertTrue(self.summary(required_checks=list(server.TIMING_CHECKS))['four_checks_met'])

    def test_response_limit_cannot_hide_invalid_slack(self):
        self.write_checks(count=0)
        body = self.report.read_text().replace(
            '<td>0.253</td><td>rst/Q</td><td>ff/CLEAR</td></tr>',
            '<td>0.253</td><td>rst/Q</td><td>ff/CLEAR</td></tr>'
            '<tr><td>2</td><td>N/A</td><td>rst/Q</td><td>ff2/CLEAR</td></tr>')
        self.report.write_text(body)
        result = self.summary(max_paths=1, required_checks=list(server.TIMING_CHECKS))
        self.assertEqual(result['status'], 'incomplete')
        self.assertIn('removal_path_slacks', result['missing_timing_data'])

    def test_positive_tns_endpoint_count_blocks_acceptance(self):
        self.write_checks(count=0)
        body = self.report.read_text().replace('<td>Hold</td><td>0.000</td><td>0</td>',
                                              '<td>Hold</td><td>0.000</td><td>2</td>')
        self.report.write_text(body)
        self.assertEqual(self.summary()['status'], 'violated')

    def test_invalid_scope_rejected(self):
        for checks in ([], ['setup', 'setup'], ['foo'], 'setup', ['setup', 'removal'], ['hold']):
            with self.subTest(checks=checks), self.assertRaises(ValueError):
                self.summary(required_checks=checks)


if __name__ == '__main__':
    unittest.main()
