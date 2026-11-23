# OCS 部署包

把「OCS 网课助手」在 Windows 上装好、验证完。**两种形态，一个仓库，共用同一份脚本和同一套手册。**

| 形态 | 给谁用 | 入口 |
|---|---|---|
| **MCP 版** | 能接 MCP 的客户端：Claude Desktop / Claude Code、Cursor、Cline、Windsurf、Zed、WorkBuddy | `run_server.py` |
| **文本版** | 只能聊天、或能操作电脑但没接 MCP 的 AI（豆包 / Kimi / 文心网页版等） | `docs/00_START_HERE.md` |

MCP 版把体检、下载、安装、鼠标校准做成 `tools`，把手册做成 `resources`，把角色与任务话术做成 `prompts`；文本版就是手册加脚本，让 AI 照着一节一节干。先读 [docs/10_MCP_VS_TEXT.md](docs/10_MCP_VS_TEXT.md) 再决定发哪个。

## 上游归属与边界

- **核心是第三方的**：OCS（online-course-script）用户脚本 v5.4.0，作者 [enncy](https://github.com/ocsjs/ocsjs)，MIT 协议，官网 <https://docs.ocsjs.com>。本仓库把它**原样打包**在 `src/ocs_kit_mcp/data/files/ocs.user.js`（sha256 固定、可离线安装），这 985KB 不是本仓库写的。
- **本仓库写的是部署层**：MCP 服务端（零依赖，纯标准库）、七个安装/校验脚本、十篇操作手册。
- **题库是第三方付费服务**，本包不包含、不代购，`04_QUESTION_BANK.md` 只讲怎么在 OCS 面板里接入已有题库。
- **不做什么**：不代登录、不代付费、不点「开始考试」、不绕过任何平台检测。这些边界写在 `prompts` 和工具返回值里，避免接入方越界。
- 使用是否符合所在学校规定与平台服务条款，由使用者自行判断，与本仓库无关。

## 一分钟接入（MCP 版）

```bash
python tests/test_protocol.py   # 22 项协议检查 + 一次真实体检，先确认环境
python run_server.py            # 阻塞等待 stdio 消息，属正常
```

把 `mcp.json.example` 里的 `ocs-kit` 段抄进客户端配置，路径改成实际位置：

```json
"ocs-kit": {
  "command": "python",
  "args": ["C:/path/to/ocs-kit/run_server.py"],
  "env": { "PYTHONUTF8": "1" }
}
```

少数 VS Code 系插件要求显式写 `"type": "stdio"`，被拒绝连接时先补这个字段。想用命令行入口也可以：`pip install .` 之后直接 `ocs-kit-mcp`；或者离线装 `dist/ocs_kit_mcp-1.1.0-py3-none-any.whl`。

## Tools（8 个）

| 工具 | 作用 | 只读 |
|---|---|---|
| `preflight_check` | 体检：篡改猴装没装、**是否被整体禁用**、脚本哈希、桌面端与托管内核、残留策略、鼠标能力 | ✅ |
| `download_artifacts` | 拉 userscript（优先包内离线副本，带 sha256 校验）或 desktop（106MB 安装包） | — |
| `stage_userscript` | 脚本落到 Downloads，返回 `file://` URI 和下一步点击序列 | — |
| `install_tampermonkey_policy` | HKCU 策略免手点装篡改猴（副作用：Edge 显示「由组织管理」） | — |
| `remove_edge_policy` | 回滚上面那条策略，扩展保留 | — |
| `install_ocs_desktop` | 静默安装桌面端 3.9.1（per-user，无管理员） | — |
| `launch_ocs_desktop` | 启动桌面端，之后要人工点 开始使用 → 新建浏览器 → 启动 | — |
| `calibrate_mouse` | 屏幕/截图尺寸、换算比例、点击偏差；没装 pyautogui 时给替代方案 | — |

每个工具都带 `annotations`（`readOnlyHint` / `destructiveHint` / `idempotentHint`），客户端可据此做权限提示。

## Resources（11 个）与 Prompts（3 个）

- `ocs-kit://docs/{name}` — 十篇手册原文，模板已注册，客户端可自动发现；`ocs-kit://manifest` — 版本、哈希、下载地址、安装路径、推荐流程（JSON）
- `engineer_framing`（角色界定）/ `install_task`（完整任务书）/ `handoff`（只能聊天不能操作电脑时的退路）。接入后直接调 prompt，比让用户手打几千字稳定。

## 文本版怎么用

把 `docs/` 和 `scripts/` 一起发给对方，让它从 `docs/00_START_HERE.md` 读起。脚本执行顺序：

```
1-install-tampermonkey.ps1 → 2-install-ocs-userscript.ps1
（智慧树 / 中国大学MOOC 再加）3-install-ocs-desktop.ps1
→ verify-setup.ps1（只读体检）→ 交付前跑 9-remove-edge-policy.ps1 回滚策略
```

三个开关**无法用脚本代替，必须人工点**：篡改猴的「允许用户脚本」「允许访问文件 URL」「开发人员模式」。脚本内容为纯 ASCII，避免 PowerShell 5.1 读中文乱码。

## 目录结构

```
.
├── run_server.py                  零安装启动器（把 src 加进 sys.path）
├── pyproject.toml                 pip install 用，console_scripts = ocs-kit-mcp
├── mcp.json.example               客户端配置片段
├── MANIFEST.json                  文本包 v3.0 清单（执行顺序、能力要求）
├── docs/                          十篇手册（文本版入口，也是 MCP resources 的源）
├── scripts/                       安装/校验脚本 + click_calibrate.py
├── dist/                          ocs_kit_mcp-1.1.0 的构建产物（离线安装用）
├── tests/test_protocol.py         22 项协议检查，无需 pytest
└── src/ocs_kit_mcp/
    ├── server.py                  JSON-RPC 分发、tools/resources/prompts 注册
    ├── core.py                    体检、下载、安装、校准的实现
    └── data/
        ├── docs/                  与根 docs/ 同源，作为包数据随 whl 分发
        └── files/ocs.user.js      上游脚本离线副本（sha256 固定）
```

> `docs/` 与 `src/ocs_kit_mcp/data/docs/` 是同一套手册的两个副本：前者给人看和转发，后者打进 whl 让 MCP 服务自包含。**改手册要两处一起改**，否则离线包里的版本会落后。

## 设计上的几个决定

**为什么不用官方 MCP SDK**：`mcp` 包会连带 pydantic / starlette / httpx 约 30MB 依赖。目标「另一个 AI 拿到就能跑」，所以手写 stdio 传输 + 方法分发，只实现用得到的子集（initialize / ping / tools / resources / prompts），协议版本协商支持 `2025-06-18`、`2025-03-26`、`2024-11-05`。

**为什么 `stage_userscript` 而不是从 URL 装**：篡改猴后台发请求不走系统代理，远程安装在有代理的网络里必失败；落地文件再打开 `file://` 才稳。

**为什么体检要看「是否被禁用」**：Edge 更新后会静默把扩展整体关掉——扩展装着、开关看着也开着，但脚本完全不注入、面板不出现，这是最容易被误判成「装错了」的故障。`preflight_check` 直接读 Edge 的 `Secure Preferences` 判断 `state`。

## 环境要求

- Windows 10 / 11
- Python 3.9+（只跑服务不需要第三方包；`calibrate_mouse` 要 `pyautogui`，装 `.[mouse]`）
- 网络：仅访问 `cdn.ocsjs.com`（脚本与安装包）。GitHub 在部分网络不可达，所以没把它当主路径

## License

本仓库代码 MIT，见 [LICENSE](LICENSE)（其中包含对 OCS 上游的归属声明）。OCS 脚本本身也是 MIT。
