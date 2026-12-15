# Gowin FPGA Toolkit

面向 AI 辅助高云 FPGA 开发的 **MCP 服务 + Verilog/SystemVerilog Skill**。

A stdio MCP bridge and an agent skill for Gowin FPGA development: inspect
projects, run persistent builds, review timing and pins, and verify RTL contracts.

本仓库将工具与开发经验单独开源，适合在 Codex 或支持 stdio MCP 的客户端中使用。
MCP 负责调用工具和读取实际报告；Skill 提供 RTL、CDC、约束、验证与交付规范。
二者可以配合，也可以独立使用。项目非高云半导体官方产品。

## 包含什么

| 组件 | 路径 | 用途 |
|---|---|---|
| FPGA MCP 0.7.0 | [gowin-mcp/](gowin-mcp/) | Gowin 构建与通用只读检查，Python 标准库实现 |
| Vivado Skill | [skills/vivado-fpga/](skills/vivado-fpga/) | XPR、XSim、XDC、时序与实现报告导出 |
| Gowin / Verilog Skill | [skills/gowin-fpga/](skills/gowin-fpga/) | 可综合 RTL、资源推断、CDC、时序与验证指导 |
| 引脚配置 Schema | [board-profile.schema.json](gowin-mcp/board-profile.schema.json) | 板卡修订、器件、证据和引脚属性描述 |
| 示例板卡 Profile | [profiles/](gowin-mcp/profiles/) | Tang Mega 138K，SOM 30354 + Dock 31005，GW5AST-138C |
| 自动化测试 | [tests/](gowin-mcp/tests/) | 协议、构建归属、报告证据、时序和引脚边界 |

不包含比赛应用源码、ESP32 固件、上位机、厂商安装包、许可证、手册或历史位流。
示例板卡配置只覆盖部分低速资源，不是通用接线表，也不是任意 Tang 板卡的默认配置。

## 环境要求

- Python **3.10 或更高**，MCP 运行与单元测试均只用标准库。
- 支持 stdio MCP 的 AI 客户端。Skill 需要客户端支持目录式 `SKILL.md` 技能。
- 真正综合与布局布线需要自行安装并授权的 **Windows Gowin EDA**。
  原始桥接已在 **V1.9.12.03** 做过真实小工程构建验证；其他版本需要自行验证。
- 当前构建适配器查找 Windows 的 `IDE/bin/gw_sh.exe`；不宣称支持 Linux EDA 构建。

建议把工具和待构建工程放在 ASCII 路径。已验证版本的 `gw_sh` 对非 ASCII
工程路径存在兼容问题，服务会在构建前拒绝此类路径。

## 快速安装

```powershell
git clone https://github.com/hckwhr/gowin-fpga-toolkit.git C:/tools/gowin-fpga-toolkit
cd C:/tools/gowin-fpga-toolkit
python --version
python -m unittest discover -s gowin-mcp/tests -v
```

### 使用 Vivado 或独立仿真工程

只需三个只读工具时，可以独立启动同一份服务。这样无需安装高云软件。
在 Codex 中配置以下内容，替换为实际工具路径和允许访问的工程目录。

```toml
[mcp_servers.fpga_verification]
command = "python"
args = ["C:/tools/gowin-fpga-toolkit/gowin-mcp/server.py", "--verification-only"]

[mcp_servers.fpga_verification.env]
FPGA_ALLOWED_ROOTS = "F:/FPGA/projects"
```

只读模式仅注册并接受下表中的三种调用。`FPGA_ALLOWED_ROOTS` 支持用英文分号分隔的
绝对路径。每次给出具体工程的绝对 `workspace_dir`，文件路径可以相对于它填写。
默认完整模式也提供这三个工具，未设置 `FPGA_ALLOWED_ROOTS` 时沿用 `GOWIN_ALLOWED_ROOTS`。

| 工具 | 其他参数和作用 |
|---|---|
| `vivado_inspect_project` | `project_file` 指定 .xpr，列出器件、各文件集顶层、XDC 和路径状态 |
| `fpga_simulation_evidence` | `log_path`、`input_files`、`pass_marker` 和实测 `exit_code`，检查 XSim 等仿真日志 |
| `vivado_timing_summary` | `report_path` 指定英文 .rpt 或 .txt，读取 Design Timing Summary 中的建立、保持和脉宽指标 |

工程外的引用标为 external，未知变量标为 unresolved。XPR 清单最多展示 500 条文件记录。
工程与时序文件各限 32 MiB，单次仿真日志限 16 MiB。时序表缺列、拼接或版本格式不同
需要人工复核。即使表内未见违例，也要核对设计阶段、布线、约束覆盖和报告对应的构建。

安装 [Vivado Skill](skills/vivado-fpga/SKILL.md) 时复制整个 `skills/vivado-fpga` 目录。
其中的 [Tcl 脚本](skills/vivado-fpga/scripts/export_reports.tcl) 可在已打开实现设计的
Vivado 控制台中导出 11 份报告。只读 MCP 不会启动 Vivado、执行 Tcl 或写入板卡。
本次适配使用离线样例和模拟 Tcl 命令验证，尚未在真实 Vivado 环境运行。

### 1. 配置 Gowin 完整模式

将以下内容合并到客户端的 MCP 配置中。所有路径均为示例，替换为自己的实际路径。
若 GUI 客户端找不到 `python`，将 `command` 改成 Python 可执行文件的绝对路径。

通用 JSON 配置示例：

```json
{
  "mcpServers": {
    "gowin": {
      "command": "python",
      "args": ["C:/tools/gowin-fpga-toolkit/gowin-mcp/server.py"],
      "env": {
        "GOWIN_HOME": "C:/Gowin/Gowin_V1.9.12.03_x64",
        "GOWIN_ALLOWED_ROOTS": "C:/fpga/workspace"
      }
    }
  }
}
```

Codex `config.toml` 等效示例：

```toml
[mcp_servers.gowin]
command = "python"
args = ["C:/tools/gowin-fpga-toolkit/gowin-mcp/server.py"]

[mcp_servers.gowin.env]
GOWIN_HOME = "C:/Gowin/Gowin_V1.9.12.03_x64"
GOWIN_ALLOWED_ROOTS = "C:/fpga/workspace"
```

两个环境变量必须显式配置为绝对路径：

| 变量 | 含义 |
|---|---|
| `GOWIN_HOME` | Gowin 安装根目录，其下应有 `IDE/bin/gw_sh.exe` |
| `GOWIN_ALLOWED_ROOTS` | 允许访问的工程目录，多个目录用英文分号 `;` 分隔 |

没有配置时服务拒绝相关操作，不会默认开放当前目录或用户目录。
如需使用仓库自带 Profile，将其目录另外加入允许范围，例如
`C:/fpga/workspace;C:/tools/gowin-fpga-toolkit/gowin-mcp/profiles`。

重启客户端后，先调用 `gowin_environment`，确认安装路径及 `gw_sh_exists`，
再调用 `gowin_inspect_project` 检查一个实际 `.gprj`。服务是 stdio 协议程序，
直接运行后等待输入是正常状态，不会弹出 GUI 或启动 HTTP 服务。

### 2. 安装 Skill

将 [skills/gowin-fpga](skills/gowin-fpga/) 整个目录复制到客户端的技能目录。
Codex 用户级目录通常为 `%USERPROFILE%/.codex/skills`；已有同名技能时先比较内容，
避免覆盖自己的定制版本。其他客户端使用各自的技能安装目录。

安装后可直接请求：

```text
使用 $gowin-fpga 检查这个工程的 Verilog、时钟和引脚约束，
先跑现有仿真，再综合；解释真实报告，不要直接烧录。
```

Skill 的入口是 [SKILL.md](skills/gowin-fpga/SKILL.md)，参考资料按需加载：

- [Verilog/SystemVerilog 编码规范](skills/gowin-fpga/references/verilog-coding-style.md)：赋值、位宽、符号、FSM、复位与 RAM/DSP 推断。
- [事务与验证契约](skills/gowin-fpga/references/contract-verification.md)：握手边沿、事件归属、同步 RAM、共享算力与负向测试。
- [验证证据与外部技能适配](skills/gowin-fpga/references/verification-evidence.md)：精确仿真标记、参考模型、CDC 证明边界、四类时序检查，以及三套外部资料的采用/拒绝清单。
- [开发流程](skills/gowin-fpga/references/development-workflow.md)：从工程与板卡确认到综合、布线和交付证据。
- [报告驱动优化](skills/gowin-fpga/references/report-driven-rtl.md)：实测资源、关键路径和有归因的实验。
- [Tcl/MCP](skills/gowin-fpga/references/tcl-and-mcp.md)：固定构建、任务状态与引脚计划。
- [跨厂商移植](skills/gowin-fpga/references/cross-vendor-porting.md)：复用算法与架构，重新核对器件、IP 和约束。

Skill 不是 Verilog 编译器；它指导 AI 使用现有工程与工具，不代替仿真、STA 或板上验证。

## MCP 工具

| 工具 | 行为 |
|---|---|
| `gowin_environment` | 只读检查工具路径与允许目录 |
| `gowin_inspect_project` | 解析 `.gprj`、器件、启用文件及缺失输入 |
| `gowin_start_build` | 启动独立构建进程，立即返回 `build_id` |
| `gowin_build_status` | 按 ID 读取持久状态、心跳、日志和产物 |
| `gowin_build_project` | 兼容等待接口；等待超时不会终止构建 |
| `gowin_diagnose_log` | 精确统计错误/警告及未布通数量，保留原始行号 |
| `gowin_simulation_evidence` | 只读评估单次仿真日志的精确标记、错误、重复结果、时效及哈希 |
| `gowin_read_report` | 有长度上限地读取工程内文本报告 |
| `gowin_timing_summary` | 解析四类时序、TNS、Fmax、路径和覆盖情况，显式声明验收范围 |
| `gowin_pin_audit` | 对照 CST 与最终引脚报告，检查冲突、漏约束和自动分配 |
| `gowin_plan_pins` | 根据指定板卡 Profile 生成引脚方案，不修改工程 |
| `gowin_apply_pin_plan` | 默认预览；显式应用时校验方案 ID、备份并原子替换 CST |

### 推荐构建流程

1. 检查工程、器件、输入文件、时钟与板卡证据，运行项目已有的 RTL 仿真。
2. 调用 `gowin_start_build`，先以 `stage="syn"` 检查综合结果。
3. 需要完整实现时使用 `stage="all"`，保存返回的 `build_id`。
4. 用相同 ID 调用 `gowin_build_status`；客户端重启后仍可继续查询。
5. 构建完成后分别运行 `gowin_timing_summary` 和 `gowin_pin_audit`。

全流程参数示例（作为 MCP 工具参数，不是终端命令）：

```json
{
  "project_file": "C:/fpga/workspace/example/example.gprj",
  "stage": "all",
  "budget_seconds": 7200,
  "place_option": 3,
  "route_option": 2
}
```

`place_option` 接受 0–4，`route_option` 接受 0–2；二者可省略，不能用于 `syn`。
示例中的 3/2 不是通用最优组合，应沿用当前工程有证据支持的设置。
服务会从厂商生成的 `impl/pnr/cmd.do` 检查实际生效值。

`budget_seconds` 是提醒阈值，不是强制杀进程时间。相同工程目录只允许一个
MCP 管理的构建；外部 GUI/CLI 构建不在锁的管理范围内，启动前须自行检查。
日志静默不能证明卡死，心跳正常也不能证明布线有进展。服务不会自动终止、
重跑或删除遗留锁；恢复前应先检查记录的进程与日志。

### 构建证据与产物

每轮记录保存在 `<工程目录>/.gowin-mcp/<build_id>/`，包括固定 Tcl、日志、
持久化 `receipt.json` 和 `reports/` 文本报告归档。
`.p`、`.pr`、`.fs` 等大二进制文件只记录原位哈希，不重复复制。

| 证据 | 含义 |
|---|---|
| `.p` | 放置产物，不能当作布线完成 |
| `.pr` | 布线产物 |
| `*_tr_content.html` | 完整时序报告；`.tr.html` 可能只是外层页面 |
| `.pin.html` | 最终引脚报告 |
| `.fs` | 位流，不证明已经烧录或实物功能正常 |

对于 `pnr/all`，`success=true` 要求正常退出、无日志错误、输入未变化、
请求选项一致，以及新鲜非空的布线、完整 STA、引脚和位流产物。
仅有 `0 unrouted nets`、退出码 0 或旧 `.fs` 都不够。

构建成功也不代表时序验收通过。缺失的时序计数或 slack 保持 `null`，
部分报告不能默认当作零违例；需检查项目要求的时序类型和时钟覆盖。
`timing_clean` 是解析器对报告与显式时钟覆盖的检查结果，并非形式化的全路径约束证明。
后续覆盖输出或修改输入会使旧状态失效，文本归档仍保留。

### 仿真与四类时序检查（0.6）

`gowin_simulation_evidence` 接受工程内的单次仿真日志、完整一行的
`pass_marker` 及调用方记录的 `exit_code`。常见错误、断言失败、超时、重复
终止标记、缺少退出码或输入时间晚于日志都不能得到 `pass-marker-observed`。
最多读取 16 MiB，超限直接拒绝；输出包含首错行号、精确计数和日志 SHA256。
该工具不启动仿真，不验证日志与源码归属，`regression_accepted` 始终为 false。
整套回归仍由原有脚本运行，并核对测试清单、退出结果和本次输入。

`gowin_timing_summary` 的默认 `required_checks=["setup","hold"]` 保留旧调用
语义；需要四类审查时显式传入 `["setup","hold","recovery","removal"]`。
所有解析到的负 slack 或正违例计数都会阻止接受，包括未列入默认范围的恢复/
移除检查。`checks` 区分全局违例数与报告列出的路径数，缺失全局计数保持 null。
某些 Gowin 报告只有恢复/移除的最差路径，没有全局计数，此时严格状态为
incomplete，不能把样本中没有负值写成全设计零违例。四类齐全且满足现有
覆盖检查才会给出 `four_checks_met=true`；项目自身余量要求仍须另行核对。

升级后重启 MCP 连接才能加载新接口；现有后台构建不应因此被停止或重跑。
配置、固定构建操作、并发锁及引脚两阶段应用规则不变。

## 引脚计划

Profile 必须记录精确板卡修订、器件、封装料号、证据来源、可用引脚与电气属性。
先 `gowin_plan_pins` 审阅方案，再用相同输入及 `expected_plan_id` 调用
`gowin_apply_pin_plan`。默认 `apply=false` 只输出差异，明确 `apply=true` 才写入。
应用后还须重新构建并审计最终引脚报告。

服务检查 Profile 的一致性，不会自动下载原理图或核实证据文字是否真实。
仓库中的 Tang Mega 示例仅适用于其标注的修订，使用前应获取并核对列出的厂商资料。
DDR、HDMI、SerDes 等高速接口不在此示例覆盖范围。

## 测试与验证范围

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m unittest discover -s gowin-mcp/tests -v
```

当前含 **65 项**单元和协议测试，保留原 39 项，新增 18 项验证证据测试和 8 项跨工程与 Vivado 测试。
覆盖异步任务、跨进程状态恢复、独占锁、超时不杀任务、报告归档、输入/输出失效、
缺失时序证据、零未布通假成功、引脚计划和 stdio 返回编码，以及错误后的假 PASS、
缺失/重复终止标记、日志越界/超限、编码、过期证据与恢复/移除违例。
测试使用临时工程、模拟进程和合成报告，不要求安装 Gowin，也不证明硬件行为。

[live_smoke](gowin-mcp/tests/fixtures/live_smoke/) 是特定器件/引脚的小工程示例，
不会在单元测试中调用 EDA，也不能未经板卡核对就烧录。
本次公开打包未重新运行真实 EDA 构建或板卡测试。

## 使用边界与贡献

服务不提供下载器扫描、SRAM/Flash 烧录、擦除、OTP、密钥、安全配置，
也不提供任意 shell/Tcl 执行接口。构建仍会调用本机 EDA 并写入工程产物。
请只对可信工程开放目录；允许目录检查不是厂商进程沙箱，工程中的外部引用
及隐式 include 仍需自行审计。

反馈问题请附 Python/EDA 版本、器件、最小复现步骤和脱敏日志。
涉及报告解析时优先提供最小报告片段及预期字段，不要上传许可证或私有项目资料。
代码修改请运行全部测试；真实 EDA 或硬件验证请单独注明环境和范围。

## 许可与来源

本仓库原创代码及独立撰写文档使用 [MIT License](LICENSE)。
参考方法与厂商资料的归属见 [THIRD_PARTY.md](THIRD_PARTY.md)。
Gowin EDA、厂商 IP、手册和第三方项目遵循各自许可，不随本仓库重新授权。
