# 03 装 OCS 桌面端（智慧树 / 中国大学MOOC 必须）

> 谁执行：**你（AI）**，除了登录账号那一步交给用户。
> 为什么必须：这两个平台会检测纯脚本环境，普通浏览器里必然弹红字「当前页面需要下载 OCS 桌面端」。桌面端自带一个受控浏览器，只有在那个浏览器里脚本才被放行。

---

## 3.1 下载并静默安装

```powershell
$url = "https://cdn.ocsjs.com/app/electron-updater/ocs-3.9.1-setup-win-x64.exe"
$out = "$env:USERPROFILE\Downloads\ocs-desktop-setup.exe"
if ((Test-Path $out) -and (Get-Item $out).Length -lt 100MB) { Remove-Item $out -Force }
Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
(Get-Item $out).Length    # 期望 111509660 左右
```

期望大小约 **106 MB**。小于这个数说明没下完，删掉重下。

静默安装：

```powershell
Start-Process -FilePath $out -ArgumentList "/S" -Wait
Start-Sleep -Seconds 5
Test-Path "$env:LOCALAPPDATA\Programs\OCS Desktop\OCS Desktop.exe"
```

返回 `True` 即装好。**注意它装在 `%LOCALAPPDATA%\Programs`，不在 Program Files** —— 不要在那里找。

也可以用包里封装的脚本：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\3-install-ocs-desktop.ps1 -Launch
```

---

## 3.2 启动并初始化（鼠标操作，按截图定位）

启动：

```powershell
Start-Process "$env:LOCALAPPDATA\Programs\OCS Desktop\OCS Desktop.exe"
```

等 5–8 秒，窗口标题应为「**OCS桌面版 - 首页**」。

**注意：它是 Electron 应用，浏览器类工具点不到它，必须用桌面级坐标点击。**

### 点击序列（每步都先截图确认）

| 步 | 目标文案 | 说明 |
|---|---|---|
| 1 | 「**开始使用**」 | 首次启动的欢迎浮层，按钮在浮层下方 |
| 2 | 「**新建浏览器**」 | 主界面右上或中部；点完会出现一张「未命名浏览器」卡片 |
| 3 | 卡片上的「**启动**」 | 触发自动准备环境 |

点完「启动」后，**不要连点**。它会做三件事：下载 Chrome for Testing 内核 → 装脚本管理器（ScriptCat）→ 装 OCS 脚本。**首次 10–60 秒**，期间截图会看到进度或转圈。

**成功的标志**：弹出一个新的浏览器窗口，标题带「**Google Chrome for Testing**」，页面是 OCS 的「快捷导航页」（六个平台入口卡片：超星学习通 / 知道智慧树 / 智慧职教 / 职教云 / 中国大学MOOC / 雨课堂）。

**如果 60 秒还没弹窗**：回到桌面端再点一次「启动」（会续传内核）。仍失败 → `05_TROUBLESHOOTING.md` 第 9 条。

---

## 3.3 进平台 + 交给用户登录

1. 在托管浏览器里点「**知道智慧树**」（或中国大学MOOC）
2. 等页面加载完，可能出现一个「界面分辨率提示」弹窗（"当前界面分辨率过小，可能影响…自动点击"）→ 点「**确定**」，然后按 3.4 调缩放
3. **把窗口交给用户登录**：这是独立 profile，不共享他平时浏览器的登录态，必然要求重新登录。**你不要代替他输账号，也不要点支付类按钮。**

**登录完成后**，让用户进课程 → 视频页。

---

## 3.4 缩放调整（智慧树必做）

智慧树的元素排得密，缩放大了模拟点击会点偏。操作：

```
Ctrl + 滚轮向下  → 调到 50%–75%
```

或者 `Ctrl + 减号` 按 2–3 次。调完**刷新页面**重新进课。

判断标准：页面所有元素不重叠、不互相遮挡，能看全文字。

---

## 3.5 验证

用户进到视频页后：

- 右侧出现 `OCS v5.4.0` 面板 → 通过
- 出现红字「当前页面需要下载 OCS 桌面端」→ **说明用户开的是平时的浏览器**，让他切回「Google Chrome for Testing」那个窗口
- 面板出现但不动 → `05` 第 4 条

---

## 3.6 自检清单

- [ ] `%LOCALAPPDATA%\Programs\OCS Desktop\OCS Desktop.exe` 存在
- [ ] 桌面端里已有一张浏览器卡片且状态是运行中
- [ ] 出现了「Google Chrome for Testing」窗口
- [ ] `%APPDATA%\OCS Desktop\bin\chrome` 目录存在（内核下载成功）
- [ ] 用户已在该窗口内重新登录
- [ ] 页面缩放在 50%–75%
- [ ] 视频页右侧有 OCS 面板且无红字
