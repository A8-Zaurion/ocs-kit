# 01 先拿到「鼠标操控」能力（本包核心前置）

> 这一章解决一个问题：**你凭什么能点中屏幕上的东西。**
> 没有这一步，后面所有步骤都会变成"猜"。

---

## 1.1 先看你自己有什么

在行动之前，先把你的工具清单过一遍，搜这些关键词：

`computer` `screen` `screenshot` `click` `mouse` `desktop` `gui` `browser` `vision` `snapshot`

- 如果已经有「截屏 + 点击指定坐标」这类工具 → **跳过本章，直接去 02**。先做 1.4 的校准，确认坐标是准的。
- 如果只有「浏览器操作」类工具（如 browser-use / Playwright） → 能做 02 的大部分，但 **03 的 OCS 桌面端是 Electron 程序，浏览器类工具控不了**，这时要么补桌面级能力，要么让用户手动点那几步。
- 如果什么都没有 → 走 1.3 的 Python 路线，这是最通用的兜底。

---

## 1.2 三条获取路径（按省事程度排序）

### 路径 A：启用你自带的 computer-use / 工作模式能力

豆包工作模式、Claude 的 Computer Use、OpenAI 的 Operator、WorkBuddy 的 computer-use 技能，都属这类。它们通常提供四件套：**截屏 / 点击(x,y) / 输入文本 / 快捷键**。

怎么启用（各平台不同，通用做法）：
1. 在设置里找「工作模式」「Agent 模式」「电脑操作」「Computer Use」开关，打开
2. 首次使用会要系统权限：Windows 上一般无额外授权；macOS 需要在「系统设置 → 隐私与安全性 → 辅助功能/屏幕录制」里勾上
3. 启用后先做一次「截图 → 说出现在屏幕上有什么窗口」验证

### 路径 B：MCP 服务器（适合本地 Agent / Cursor / Claude Desktop）

| 服务器 | 管什么 | 安装方式（以官方 README 为准） |
|---|---|---|
| Playwright MCP | **只管浏览器**，按可访问性树点元素，比坐标点击稳 | `npx @playwright/mcp@latest` |
| Windows-MCP | **管整个桌面**：截图、坐标点击、输入、窗口控制 | 仓库 `CursorTouch/Windows-MCP`，通常 `uvx windows-mcp` |
| Screenpipe / 其他 GUI MCP | 桌面、OCR | 自行按仓库说明 |

装完把条目写进你的 MCP 配置文件，**重启会话才会生效**。配置格式示例（不同客户端略有差异，别照抄结构，照抄字段）：

```json
{
  "mcpServers": {
    "playwright": { "command": "npx", "args": ["@playwright/mcp@latest"] },
    "windows-mcp": { "command": "uvx", "args": ["windows-mcp"] }
  }
}
```

> ⚠️ 装之前先打开仓库确认包名和启动参数。**不要凭印象 pip install 一个不存在的包**，那是本任务最容易犯的低级错误。

### 路径 C：Python + pyautogui（万能兜底，不需要任何平台支持）

只要能跑命令，这条一定可行：

```powershell
pip install pyautogui pillow
```

最小验证：

```python
import ctypes, pyautogui
ctypes.windll.shcore.SetProcessDpiAwareness(2)   # 关键：DPI 感知，不加这句坐标会偏
print(pyautogui.size())        # 真实分辨率，例如 (2560, 1440)
print(pyautogui.position())    # 当前鼠标坐标
pyautogui.screenshot("shot.png")  # 全屏截图
```

四件套对应关系：

| 动作 | 代码 |
|---|---|
| 截屏 | `pyautogui.screenshot("a.png")` |
| 移动 | `pyautogui.moveTo(x, y, duration=0.2)` |
| 单击 | `pyautogui.click(x, y)` |
| 双击 | `pyautogui.doubleClick(x, y)` |
| 输入 | `pyautogui.typewrite("text")`（仅 ASCII 安全；中文用剪贴板，见下） |
| 快捷键 | `pyautogui.hotkey("ctrl", "l")` |
| 粘贴中文 | 先 `Set-Clipboard`（PowerShell）写剪贴板，再 `pyautogui.hotkey("ctrl","v")` |

---

## 1.3 坐标换算：必须搞懂，否则全是瞎点

同一个屏幕会出现两套坐标，这是 90% 的"点错位置"来源：

- **截图坐标系**：你看到的图片像素，比如 1707×960
- **屏幕坐标系**：操作系统真实分辨率，比如 2560×1440

换算公式：

```
屏幕x = 截图x × (屏幕宽 / 截图宽)
屏幕y = 截图y × (屏幕高 / 截图高)
```

参考机实测（2026-11-12，Windows 11 / 2560×1440 / 系统缩放 125%）：

| 手段 | 截图尺寸 | 与屏幕是否 1:1 | 点击偏差 |
|---|---|---|---|
| pyautogui（开了 DPI 感知） | 2560×1440 | 是 | (0, 0) |
| pyautogui（未显式开 DPI 感知） | 2560×1440 | 是 | (0, 0) |
| 某些 GUI 自动化 MCP 的 snapshot | 1707×960 | **否，需乘 1.5** | 必须换算 |

结论有三条：
1. **pyautogui 这条路通常是 1:1**，现代 python.exe 自带 DPI 感知，别被"必须开 DPI 感知"的说法吓到；但显式设置一次更保险，成本为零。
2. 真正会咬人的是**工具自己降采样**：它给你 1707×960 的图，却要你给屏幕坐标。这种情况它一般会显式标注换算系数（如 "Coordinate Scale: 1.3333"），**照着它给的系数乘**，不要自己猜。
3. 判断方法很简单：比一下 `pyautogui.size()` 和截图的实际像素宽高。一致 → 直接用；不一致 → 乘比例。

**做法：每次换截图手段，先算一次比例，之后所有坐标都乘它。**
（本包 `scripts/click_calibrate.py` 会自动算并打印这个比例，直接用它。）

---

## 1.4 校准闭环（做一次，两分钟）

不要相信"我觉得点中了"。跑这个闭环：

```powershell
python scripts/click_calibrate.py
```

它做四件事：① 报告真实分辨率 ② 报告 DPI 缩放 ③ 截图 ④ 在 (100,100) 点一下并回读鼠标实际位置，告诉你偏差。

判读：
- 偏差 ≤ 2 px → 坐标可直接用
- 偏差几十 px 到上百 px → DPI 或比例算错，先修 1.3
- 鼠标跑到屏幕外 → 屏幕坐标系取错了（多显示器环境常见）

---

## 1.5 防瞎点铁律（照做，能省你一半时间）

1. **一步一截图**：点击前截一张确认目标在哪，点击后截一张确认结果。连续盲点是失败之源。
2. **点之前先激活窗口**：你点 (100,100) 时如果是别的窗口在最前面，点到的就是那个窗口。参考机踩过：想点"开发人员模式"开关，结果点到了任务栏。
3. **输入网址前先 `Ctrl+L` 再 `Ctrl+A` 再输入**。直接在地址栏追加文字会拼成垃圾 URL（参考机踩过，拼出来的地址直接 404）。
4. **同一个动作重试不超过 2 次**，第三次换手段：坐标点击失败 → 改用键盘（Tab 跳焦点 + 回车）；键盘也不行 → 截图给用户让他手动点一下。
5. **桌面自动化最怕"中文输入法"**：输入英文网址前先切英文（Shift 或 Win+空格），否则可能打出全角字符。
6. **进程级兜底**：窗口被最小化时点击无效，先恢复窗口（PowerShell 里 `ShowWindowAsync(hwnd, 9)`），再点。

---

## 1.6 什么时候必须交给人

以下动作**不要自己做**，把界面摆好，让用户来：

- 账号登录、扫码、手机验证码
- 任何付款、充值页面
- 网课平台的「开始答题 / 开始考试」按钮（会真的开考、计时、消耗尝试次数）
- 杀毒软件的安全提示（不要替用户点"允许"或"忽略"）

做完这一步，去 `02_INSTALL_BROWSER_PART.md`。
