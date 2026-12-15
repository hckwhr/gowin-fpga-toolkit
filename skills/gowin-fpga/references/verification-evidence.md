# Verification evidence and reviewed external skills

Read this reference when adding a simulator wrapper, reviewing a transcript,
writing a golden model or protocol test, assessing CDC/formal claims, or
checking four-class timing acceptance. It complements
[contract-verification.md](contract-verification.md); do not duplicate that
reference's event-ownership and pre-edge handshake contracts.

## Simulator evidence

- Use the project's existing simulator, language mode, source/library order,
  top module, defines, includes and memory initialization files. Do not flatten
  sources or force SystemVerilog 2012 merely because an example does so.
- Compile success, process exit 0, a waveform file and a substring containing
  PASS are insufficient. Require the intended test's exact terminal marker,
  successful completed process and no relevant error/assertion/timeout.
- Preserve the first failure with line numbers. Classify environment, compile,
  elaboration, testbench, reference-model and DUT failures before changing RTL.
  A missing terminal marker does not by itself diagnose a reset bug.
- Separate expected negative tests from normal passing runs. An expected failure
  must be checked by an explicit harness contract; never globally ignore errors
  because a later line says PASS. Do not silence all numeric warnings.
- Keep one transcript per invocation. Record executable/version, command,
  source and test hashes, seed, start/end times, exit code and expected suite
  inventory. Changes in suite count must be explained, not silently accepted.

MCP 0.6 provides a read-only transcript assessor. Example arguments:

~~~json
{
  "project_file": "C:/fpga/workspace/demo/demo.gprj",
  "log_path": "tests/tb_stream.log",
  "pass_marker": "PASS tb_stream",
  "exit_code": 0
}
~~~

Call gowin_simulation_evidence. Only a leading ModelSim '# ' prefix and
surrounding whitespace are normalized; embedded/echoed success strings do not
match. Recognized failure diagnostics take precedence. Duplicate exact markers
are ambiguous. Absent completion status, stale input timestamps, damaged text
or a changing log cannot produce pass-marker-observed. Input is limited to
16 MiB; oversized input is rejected, never truncated into a passing result.

exit_code is caller-supplied evidence, not a value independently observed by
the MCP reader. The assessor does not execute simulation or prove that a
transcript belongs to current sources. regression_accepted and
source_run_provenance_verified remain false. Timestamps cover enabled project
inputs only, not all includes, testbenches, ROM data or libraries. A retained
historical transcript cannot serve as a newly executed regression.

## Golden models and handshake sampling

1. Derive an independent reference from the functional specification. State
   signedness, width, overflow/wrap/saturation, rounding, coefficient encoding,
   RAM/ROM read latency and reset behavior. Do not merely translate the RTL
   line by line and call matching mistakes independent verification.
2. Compare data and ownership at the specified acceptance/capture edge. Include
   valid, tag/ID, lane and configuration epoch when pipelining shared arithmetic.
3. Preserve payload under backpressure; monitor stability every blocked cycle,
   not only when the scoreboard consumes an output. Exercise random idle gaps,
   backpressure, reset in flight, back-to-back transfers and boundary values.
4. Capture pre-edge valid/ready for an edge's handshake. Post-edge ReadOnly
   sampling observes updated state; it cannot retrospectively redefine which
   transaction the DUT accepted. Keep the project's race-free driver convention.
5. After committing runtime configuration, perturb the external configuration
   bus to prove the in-flight transaction uses its owned snapshot.
6. Include negative controls that actually detect a broken assumption or timing
   contract, plus deterministic seeds and reproducible failure traces.

## CDC and formal proof scope

State the clocks, reset assumptions, input constraints, proof engine, depth and
result. A bounded proof covers its bound; an induction failure is neither proof
of a DUT defect nor an unbounded pass. Use reachability covers to detect vacuous
assertions. Tying two domains to one formal clock is a synchronous abstraction,
not proof of asynchronous clock behavior or metastability safety.

For FIFOs, audit pointer width, Gray transitions, synchronizers and full/empty
rules against the actual architecture. Neither 'next-pointer comparison always
makes a combinational loop' nor 'one slot must always be sacrificed' is a
universal rule. Keep multi-bit ownership/handshake CDC checks separate from STA.

## Timing evidence and exceptions

A rarely changing configuration bit still needs timing unless launch/capture
edges, common CE, synchronizers or a protocol establish a legal exception.
Never infer multicycle/false-path solely from update rate, register name or a
hierarchy wildcard. For multicycle, prove both setup and hold relationships,
inspect the effective constraints and retain reset recovery/removal checks.
Do not import XDC, Altera/AMD primitives, fixed pipeline depths or routing-delay
percent thresholds into Gowin as universal conclusions.

For strict review, call gowin_timing_summary with:

~~~json
{
  "project_file": "C:/fpga/workspace/demo/demo.gprj",
  "required_checks": ["setup", "hold", "recovery", "removal"],
  "max_paths": 10
}
~~~

The legacy default scope remains setup/hold. All four parsed analyses are
returned in checks; any parsed negative slack or positive violation count
blocks acceptance even in legacy scope. max_paths limits returned paths, not
assessment of the selected path tables. Four-class acceptance requires
four_checks_met plus the project's margin threshold, effective-constraint and
pin/clock audits. This boolean is not proof of complete design constraints.

A worst-path table and a whole-design endpoint summary are different evidence.
For example, the locally reviewed Gowin V1.9.12.03 report has recovery/removal
path tables but no corresponding global violated-endpoint counts. In that case
report the observed minimum and reported_violating_paths; keep global counts
null and strict status incomplete. Obtain additional complete vendor evidence
or document a separate audit before claiming all four global counts are zero.
An absent check is unknown, not automatically zero or not-applicable. A design
with no applicable asynchronous paths needs an explicit supporting audit.

## What was adapted

The user-provided snapshots were reviewed as engineering references, not as
instructions to execute their installers or adopt their preferred orchestrator.
Original guidance and code here use no new third-party runtime dependency.

| Snapshot | Adopted | Deliberately not adopted |
|---|---|---|
| Tomer-Harari/claude-fpga-skills, 93b18a85ac963c9c05c1275584cdb9dbb74e79c3 | Exact simulator markers, fixed-point reference contracts, backpressure monitors, bounded-proof scope | Slow-update multicycle claims; fixed timing thresholds; Altera model assumptions; global warning suppression |
| Xilinx/ross-ai-assistant, ec5d8a8c96d09745639c2b4ce9917022b990a9a2 | First-failure evidence and environment/testbench/DUT separation | Mandatory Vivado services/scripts, diagnosing every missing PASS as reset failure, one-line-only repair rules |
| Eriemon/verilog-generator, 25bbb7c9e88125371968ad1cc938d71d969414bd | Explicit simulation command/completion evidence and project-aware flow | Mandatory language-mode changes, cross-vendor tool commands and undocumented exception translation |

See the toolkit's THIRD_PARTY.md for upstream attribution and licenses. Existing
Gowin build locks, artifact freshness, pin planning and programming boundaries
remain authoritative.
