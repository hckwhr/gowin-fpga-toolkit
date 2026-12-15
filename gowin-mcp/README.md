# FPGA MCP 0.7.0

Dependency-free Python stdio MCP server for the Windows Gowin EDA toolchain.
See the [repository README](../README.md) for configuration, all 15 tools,
the persistent-build workflow, evidence semantics and limitations.

Run `python server.py --verification-only` with `FPGA_ALLOWED_ROOTS` set to the
allowed workspace directories for offline XPR, simulation and timing review.
Only three read-only tools are available in this mode. No EDA is required.

For full Gowin operation use Python 3.10+ and set absolute `GOWIN_HOME` and explicit
semicolon-separated `GOWIN_ALLOWED_ROOTS` in the MCP client's environment.
Version 0.5.1 removes machine-specific default directories from 0.5.0;
existing installations must now configure both variables.

Version 0.6 adds a read-only simulation transcript assessor and explicit
setup/hold/recovery/removal evidence. The timing tool retains its legacy
setup/hold default scope; select all four with required_checks for strict review.
Missing global violation counts remain unknown even with positive printed paths.
Restart the MCP connection after upgrading; this does not terminate build workers.

Run the complete test suite from the repository root:

```powershell
python -m unittest discover -s gowin-mcp/tests -v
```

The server uses newline-delimited JSON-RPC over stdin/stdout. Tool-result JSON
is ASCII escaped on this boundary so Unicode evidence does not break Windows
MCP proxies. JSON decoding restores Unicode. No HTTP listener is started.

Production builds require a separately installed, licensed Gowin EDA. Tests
use fake processes and synthetic reports. The server intentionally provides
no hardware programming or arbitrary command-execution endpoint.
