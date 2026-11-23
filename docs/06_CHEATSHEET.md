# 03 速查表

> 一张纸的全部事实。答不上来的细节，宁可从这张表里念，也不要凭印象编。

## 版本（2026-11-11 实测）

| 项目 | 版本 | 大小 |
|---|---|---|
| OCS 网课助手脚本 | 5.4.0 | 985,417 字节（约 962 KB） |
| OCS 桌面端 | 3.9.1 | 111,509,660 字节（约 106 MB） |
| 篡改猴（Tampermonkey） | 5.5.1 | 商店自动更新 |

## 网址

| 用途 | 地址 |
|---|---|
| 官方网站 / 全部文档 | https://docs.ocsjs.com |
| 脚本下载（推荐） | https://cdn.ocsjs.com/ocs.user.js |
| 脚本备用（GitHub） | https://github.com/ocsjs/ocsjs/releases/download/5.4.0/ocs.user.js |
| 脚本备用（Greasyfork） | https://update.greasyfork.org/scripts/417755/ocs.user.js |
| 桌面端下载（Windows） | https://cdn.ocsjs.com/app/electron-updater/ocs-3.9.1-setup-win-x64.exe |
| 桌面端所有版本（含 Mac/Ubuntu） | https://github.com/ocsjs/ocs-desktop/releases/latest |
| 篡改猴 Edge 商店页 | https://microsoftedge.microsoft.com/addons/detail/iikmkjmpaadaobahmlepeloendndfphd |
| 题库（言溪，官方推荐） | https://tk.enncy.cn |

## 本机路径（Windows）

| 东西 | 位置 |
|---|---|
| 篡改猴扩展数据 | `%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Extensions\iikmkjmpaadaobahmlepeloendndfphd` |
| OCS 桌面端程序 | `%LOCALAPPDATA%\Programs\OCS Desktop\OCS Desktop.exe` |
| OCS 桌面端数据 | `%APPDATA%\OCS Desktop`（里面有 `bin\chrome` 内核、`userDataDirs` 各浏览器配置） |
| 桌面端本地端口 | 15319 |

## 名称对照（用户说法 ↔ 官方名称）

| 用户可能说 | 实际是 |
|---|---|
| 油猴、猴油、GM 脚本 | 篡改猴 / Tampermonkey（Edge 扩展） |
| 脚本猫 | ScriptCat，另一个脚本管理器，桌面端内置用的是它 |
| 刷课插件、网课助手、OCS | OCS 网课助手 |
| 那个黑色小方块 | 篡改猴图标 |
| Chrome for Testing、专用浏览器 | OCS 桌面端启动出来的隔离浏览器 |

## 支持的平台

超星学习通（chaoxing.com）、知到智慧树（zhihuishu.com）、智慧职教、职教云、中国大学 MOOC（icourse163.org）、雨课堂。

**其中智慧树和中国大学 MOOC 必须用桌面端**，其余浏览器脚本即可。

## 脚本的边界（别夸大能力）

- 能：自动播放、倍速、静音、自动下一节、黑屏自动刷新、定时停止、自动答题（需题库）、在线搜题（需题库）
- 不能：自动登录、自动签到（部分平台有签到脚本另说）、破解付费课程、绕过人脸识别/摄像头监考
- 视频进度和答题**都依赖页面开着**，关掉就停

## 出处

OCS 是 MIT 开源项目，源码在 https://github.com/ocsjs/ocsjs（默认分支 `5.0`，pnpm monorepo）。脚本本身免费，题库是第三方付费服务（言溪：2000 次 5 元档）。

---

## Agent 常用命令（复制即用）

```powershell
# 1) 体检（只读，随时可跑）
powershell -ExecutionPolicy Bypass -File scripts\verify-setup.ps1

# 2) 鼠标 / 坐标 / DPI 校准
python scripts\click_calibrate.py

# 3) 装篡改猴（无人值守，副作用：Edge 显示"由组织管理"）
powershell -ExecutionPolicy Bypass -File scripts\1-install-tampermonkey.ps1

# 4) 落地脚本并打开 file:// 触发安装拦截
powershell -ExecutionPolicy Bypass -File scripts\2-install-ocs-userscript.ps1

# 5) 装桌面端（加 -Launch 直接启动）
powershell -ExecutionPolicy Bypass -File scripts\3-install-ocs-desktop.ps1 -Launch

# 6) 交付前回滚注册表策略
powershell -ExecutionPolicy Bypass -File scripts\9-remove-edge-policy.ps1

# 7) 两个速查
Test-Path "$env:LOCALAPPDATA\Microsoft\Edge\User Data\Default\Extensions\iikmkjmpaadaobahmlepeloendndfphd"
(Get-Clipboard -Raw).Length
```

## 本机 UI 入口（省得来回找）

| 要改什么 | 地址 |
|---|---|
| 扩展三个开关 | `edge://extensions` → 篡改猴 → 详细信息 |
| 篡改猴脚本列表 | `chrome-extension://iikmkjmpaadaobahmlepeloendndfphd/options.html` |
| 篡改猴设置面板（从 URL 安装） | 同上，末尾加 `#nav=utility` |
| OCS 面板设置 | 网课页面右侧面板 → ⚙️ 图标 →「⚙️ 全局设置」 |
