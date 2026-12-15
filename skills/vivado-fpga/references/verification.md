# Verification in a Vivado workspace

Prefer the project's simulation set or existing non-project script. Keep source
order, library mappings, language modes, defines, parameters, include paths,
memory files and generated IP products. Separate compile (xvlog/xvhdl),
elaboration (xelab) and run (xsim) failures. Check environment and missing
bindings before changing reset or RTL.

For a self-checking test capture the expected acceptance edge, finish condition,
deadline and exact marker. Reject unexpected errors even if a PASS is present.
Match the simulator's exit code to the same run. For example, provide the
following arguments to `fpga_simulation_evidence` after the process completes.

```json
{
  "workspace_dir": "F:/FPGA/projects/demo",
  "log_path": "runs/001/xsim.log",
  "input_files": ["rtl/top.sv", "sim/tb_top.sv"],
  "pass_marker": "PASS tb_top",
  "exit_code": 0
}
```

Use a fresh transcript per test. The tool matches a complete trimmed line
and recognizes an optional ModelSim output prefix. It checks listed input
timestamps and common failure forms. Supply includes, tables and test sources
when relevant. A log hash identifies the text. Link it to the command, seed,
source hashes, simulator release and expected suite inventory separately.
Review warnings, assertions and simulator-specific messages independently.

- Build a reference from the specification. Include signed widths, rounding,
  saturation or wrap, ROM latency, reset, RAM collision policy and boundary values.
- For AXI Stream, monitor payload and sidebands on every stalled cycle. Decide
  acceptance from TVALID and TREADY at the sampling edge. Sample before NBA
  changes or use a clocking block with a defined skew. After-edge ReadOnly
  observes updated state. Randomize stalls and gaps. Test consecutive beats,
  TLAST boundaries and reset in flight.
- Align data, valid, ID, lane and configuration through every stage. Perturb
  inputs after a configuration commit. Check loss, duplication and reordering
  using an independent scoreboard. Include a negative control.
- For CDC check clock relations, synchronizers, reset recovery, reconvergence
  and coherent transfer of multi-bit values. State formal assumptions, depth,
  reachability and induction result. A single-clock abstraction cannot prove
  asynchronous behavior. Bounded results cover only their tested depth.
