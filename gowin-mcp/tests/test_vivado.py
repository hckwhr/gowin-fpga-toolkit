"""Offline fixtures exercise the MCP independently of any installed EDA."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_server import SERVER_PATH, server


HEADER = ("WNS(ns)  TNS(ns)  TNS Failing Endpoints  TNS Total Endpoints  "
          "WHS(ns)  THS(ns)  THS Failing Endpoints  THS Total Endpoints  "
          "WPWS(ns) TPWS(ns) TPWS Failing Endpoints TPWS Total Endpoints")
ROW = "0.123 0.000 0 125  0.050 0.000 0 125  1.022 0.000 0 36"


class VivadoEvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "新工程"
        self.root.mkdir()
        self.workspace = str(self.root)
        self.top = self.root / "top.sv"
        self.top.write_text("module top; endmodule\n")
        self.log = self.root / "xsim.log"
        allowed = patch.dict(os.environ, {"FPGA_ALLOWED_ROOTS": self.workspace})
        allowed.start()
        self.addCleanup(allowed.stop)

    def test_verification_only_stdio_rejects_unlisted_calls(self):
        messages = [{"id": 1, "method": "tools/list"},
                    {"id": 2, "method": "tools/call", "params": {"name": "gowin_environment"}},
                    {"id": 3, "method": "tools/call", "params": {
                        "name": "fpga_simulation_evidence", "arguments": {
                            "workspace_dir": self.workspace, "log_path": self.log.name,
                            "input_files": ["top.sv"], "pass_marker": "PASS", "exit_code": 0}}}]
        self.log.write_text("PASS\n")
        result = subprocess.run([sys.executable, str(SERVER_PATH), "--verification-only"],
                                input="".join(json.dumps(msg) + "\n" for msg in messages),
                                capture_output=True, text=True, check=True, timeout=10)
        listing, rejected, log = [json.loads(line)["result"] for line in result.stdout.splitlines()]
        self.assertEqual({t["name"] for t in listing["tools"]},
                         {"vivado_inspect_project", "vivado_timing_summary", "fpga_simulation_evidence"})
        self.assertTrue(rejected["isError"])
        self.assertIn("unknown verification tool", rejected["content"][0]["text"])
        self.assertEqual(json.loads(log["content"][0]["text"])["status"], "pass-marker-observed")

    def test_xpr_inventory_is_fileset_specific(self):
        (self.root / "demo.srcs").mkdir()
        (self.root / "demo.srcs/board.xdc").touch()
        (self.root / "demo.xpr").write_text("""<Project>
          <Configuration><Option Name="Part" Val="xc7a35tcpg236-1"/></Configuration>
          <FileSets>
            <FileSet Name="sources_1" Type="DesignSrcs">
              <File Path="$PPRDIR/top.sv"/>
              <File Path="$PGENDIR/gen.sv"/>
              <Config><Option Name="TopModule" Val="top"/></Config>
            </FileSet>
            <FileSet Name="constrs_1" Type="Constrs">
              <File Path="$PSRCDIR/board.xdc"><FileInfo>
                <Attr Name="UsedIn" Val="implementation"/></FileInfo></File>
            </FileSet>
            <FileSet Name="sim_1" Type="SimulationSrcs">
              <File Path="$other/tb.sv"/><File Path="../external.sv"/>
              <Config><Option Name="TopModule" Val="tb"/></Config>
            </FileSet>
          </FileSets></Project>""")
        summary = server.vivado_inspect_project(self.workspace, "demo.xpr")
        self.assertEqual(summary["part"], "xc7a35tcpg236-1")
        self.assertEqual(summary["counts"], {"present": 2, "missing": 1, "unresolved": 1, "external": 1})
        self.assertEqual([s["top"] for s in summary["filesets"]], ["top", None, "tb"])
        self.assertTrue(summary["files"][2]["constraint"])
        self.assertEqual(summary["files"][2]["used_in"], ["implementation"])

    def test_paths_are_scoped_and_inputs_required(self):
        self.log.write_text("PASS\n")
        for names in ([], ["top.sv", "./top.sv"], ["xsim.log"], ["../bad.sv"], ["missing.sv"]):
            with self.subTest(names=names), self.assertRaises((PermissionError, ValueError, FileNotFoundError)):
                server.fpga_simulation_evidence(self.workspace, "xsim.log", names, "PASS", 0)
        for reader, path in [(server.vivado_inspect_project, "../x.xpr"),
                             (server.vivado_timing_summary, "../x.rpt")]:
            with self.assertRaises(PermissionError):
                reader(self.workspace, path)
        with patch.dict(os.environ, {"FPGA_ALLOWED_ROOTS": "", "GOWIN_ALLOWED_ROOTS": self.workspace}):
            with self.assertRaises(ValueError):
                server.vivado_inspect_project(self.workspace, "test.xpr")
        with self.assertRaises(PermissionError):
            server.vivado_timing_summary(str(self.root.parent), "x.rpt")

    def test_xsim_fatal_and_test_fail_beat_marker(self):
        for line in ("ERROR: [XSIM 43-3235] failed", "Fatal: bad ID", "TEST_FAIL", "TESTS=4 PASS=3 FAIL=1"):
            self.log.write_text("TEST_PASS\n" + line)
            with self.subTest(line=line):
                out = server.fpga_simulation_evidence(self.workspace, "xsim.log", ["top.sv"], "TEST_PASS", 0)
                self.assertEqual(out["status"], "failed")
                self.assertEqual(out["first_failure"]["line"], 2)

    def test_explicit_testbench_age_checked(self):
        self.log.write_text("TEST_PASS\n")
        tb = self.root / "tb.sv"
        tb.touch()
        later = self.log.stat().st_mtime + 0.5
        os.utime(tb, (later, later))
        result = server.fpga_simulation_evidence(self.workspace, "xsim.log", ["top.sv", "tb.sv"], "TEST_PASS", 0)
        self.assertEqual(result["status"], "stale")

    def timing(self, row=ROW, header=HEADER, state="Routed", repeats=1):
        body = (f"| Design State : {state}\n| Design Timing Summary\n| ---------------------\n"
                f"\n{header}\n------- -------- --------- --------\n{row}\n")
        (self.root / "timing.rpt").write_text(body * repeats)
        return server.vivado_timing_summary(self.workspace, "timing.rpt")

    def test_vivado_state_and_slacks_do_not_certify_implementation(self):
        for state in ("Synthesized", "Routed", "Physopt postRoute"):
            summary = self.timing(state=state)
            self.assertEqual(summary["design_state"], state)
            self.assertEqual(summary["status"], "no-violations-in-summary")
            self.assertEqual(summary["metrics"]["hold"]["worst_slack_ns"], 0.050)
            self.assertEqual(summary["metrics"]["pulse_width"]["total_endpoints"], 36)
            self.assertFalse(summary["signoff_verified"])

    def test_each_analysis_detects_failures_and_rounding(self):
        for index in (0, 1, 2, 4, 5, 6, 8, 9, 10):
            fields = ROW.split()
            fields[index] = "1" if index % 4 == 2 else "-0.002"
            with self.subTest(column=index):
                self.assertEqual(self.timing(" ".join(fields))["status"], "violated")

    def test_partial_mixed_and_unrecognized_reports(self):
        for row in ("", ROW.replace("0.123", "N/A"), ROW.replace("125", "0"), ROW + " 1"):
            self.assertEqual(self.timing(row)["status"], "incomplete")
        self.assertEqual(self.timing(header=HEADER.replace("WNS", "OTHER"))["status"], "incomplete")
        self.assertEqual(self.timing(repeats=2)["status"], "ambiguous")
        self.assertEqual(self.timing(" ".join(ROW.split()[:8]), HEADER.split("WPWS")[0])["status"], "incomplete")
