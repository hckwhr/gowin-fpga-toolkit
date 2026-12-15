---
name: vivado-fpga
description: Develop, inspect and verify AMD/Xilinx FPGA projects using Vivado, XSim, Verilog, SystemVerilog, VHDL, XDC, XPR and Tcl. Use for Vivado synthesis, implementation, post-route timing, DRC, CDC and simulation debugging. Keep other FPGA vendors and Vitis-only software work separate.
---

# AMD Vivado FPGA

## Start from the project

Find the active .xpr, project recreation Tcl, or non-project build entry. Prefer
the flow maintained in the repository. Inspect scripts before running them.
Record the Vivado release, part including speed grade, board revision if relevant,
top, clock and reset sources, active sets and expected behavior. Ask for missing
board details only if the next decision depends on them. A design review can
start before a board is selected.

For offline inspection use `vivado_inspect_project(workspace_dir, project_file)`
with an absolute workspace and the actual .xpr path. Use the MCP configured for
that directory. The inventory describes XML declarations. Resolve external or
generated files, IP versions, block design wrappers and actual active sets with
the project open. Do not edit generated HDL or upgrade IP on open by default.

In the Vivado Tcl console, the following queries inspect an open project.

```tcl
version -short
get_property PART [current_project]
get_property TOP [current_fileset]
get_filesets
get_runs
report_compile_order -used_in synthesis
report_compile_order -used_in simulation
report_ip_status
```

For non-project flows follow the actual read order, library mappings, include
directories, defines, IP products and XDC order. Preserve source language modes
and the distinguishing parameters of each build. Use the release-matched
UG835 command reference or local command help for version-specific flags.

## Choose the next check

- For RTL or testbench changes read [verification.md](references/verification.md).
  Test the smallest affected contract, then run the existing regression. Preserve
  seeds, expected test inventory, commands and first failure.
- For constraints and timing, inspect clocks, generated clocks, I/O delay,
  unconstrained paths and CDC before judging slack. Validate objects and counts
  after synthesis. Check reset assertion and release in each domain. A rare
  update alone cannot justify a timing exception. For multicycle paths prove
  both edge relationships and check their effective scope.
- For implementation, use the project's own run names and dependencies. Check
  run STATUS, PROGRESS, logs and actual products after wait_on_run. A stopped
  run can be failed. Keep earlier evidence. Avoid resetting unrelated runs.
  Compare the same part, clock targets, constraints and tool version. Describe
  out-of-context and synthesized estimates separately from routed results.
- For I/O, derive PACKAGE_PIN and IOSTANDARD from the board revision, package,
  bank voltage and schematic. Review differential pairs and reserved pins.
  Existing Gowin CST, device profiles, timing margins and cable settings are
  specific to that environment.

## Review an open implementation

Source [export_reports.tcl](scripts/export_reports.tcl) in the Vivado Tcl console
and call `fpga_export_reports {reports/run_01}` with a new output directory.
It requests reports for the current open design and leaves the design intact.
A failed command leaves partial reports without the completion marker. Match
the reported design state with the expected run. Check route status separately.

Call `vivado_timing_summary(workspace_dir, report_path)` on timing.rpt. Review
WNS/TNS, WHS/THS, WPWS/TPWS and failing endpoint counts. The reader supports
the standard English Design Timing Summary table. Missing or unfamiliar fields
need manual review. A clean summary still requires check_timing, full routing,
clock interaction, CDC, exceptions, DRC, methodology, I/O and project margin
review. Record the run, device, timing corner and result for the same build.

Report what was executed, what remains unverified, and where the evidence is.
Separate bitstream generation, programming and observed board behavior.
Programming requires the user's request and a verified target and image.

## Tool availability

The optional MCP verification-only mode reads files without launching Vivado.
If unavailable, use the same project's CLI and original reports. For local
setup follow AMD UG973 for the selected release, UG900 for simulation,
UG903 for constraints and UG906 for implementation analysis. Select devices
and edition by the intended part. No default board or clock is assumed.
