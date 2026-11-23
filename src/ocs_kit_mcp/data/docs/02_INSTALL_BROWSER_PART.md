# 02 装浏览器侧：篡改猴 + OCS 脚本

> 谁执行：**你（AI）**。目标平台若不是智慧树/MOOC，做完这一章就基本交付了。
> 全程约 8 分钟。命令与鼠标点击混用，鼠标动作请遵守 `01` 的 1.5 铁律。

---

## 2.0 先跑体检（30 秒，能省掉一半返工）

```powershell
powershell -ExecutionPolicy Bypass -File scripts\verify-setup.ps1
```

看两行：
- `Tampermonkey (Edge)` — 装没装
- `Tampermonkey enabled?` — **有没有被整体禁用**（实测过：Edge 更新后会静默把扩展关掉，此时任何安装方式都不拦脚本，面板也不显示）

`FAIL` 就按提示处理：被禁用 → 打开 `edge://extensions/?id=iikmkjmpaadaobahmlepeloendndfphd`，把右上角那个总开关打开（它和"允许用户脚本"是两个不同的开关，很容易混）。

---

## 2.1 装篡改猴（Tampermonkey）

**先检查是否已经装过**（避免重复劳动）：

```powershell
Test-Path "$env:LOCALAPPDATA\Microsoft\Edge\User Data\Default\Extensions\iikmkjmpaadaobahmlepeloendndfphd"
```

返回 `True` → 已装，跳到 2.2。返回 `False` → 继续。

### 方式一：商店手动装（推荐，最稳）

用浏览器打开：
```
https://microsoftedge.microsoft.com/addons/detail/iikmkjmpaadaobahmlepeloendndfphd
```

点击序列：
1. 页面加载完，找到蓝色主按钮「**获取**」→ 点它
2. 会出现**系统级确认弹窗**（不是网页弹窗，截图里能看到一个居中的小对话框）→ 点「**添加扩展**」
3. 等 5 秒，右上角出现篡改猴黑色图标

**这一步最常见的失败**：确认弹窗被浏览器主窗口遮住。用截图确认它是"最上层窗口"，如果没看到弹窗，等 3 秒再截一次图。

### 方式二：注册表强装（无人值守，有副作用）

```powershell
powershell -ExecutionPolicy Bypass -File scripts\1-install-tampermonkey.ps1
```

副作用：Edge 会显示「由组织管理」。交付前跑 `scripts\9-remove-edge-policy.ps1` 回滚。
**装完必须完全退出 Edge 再打开**（任务管理器确认 `msedge.exe` 全部退出），否则策略不生效。

---

## 2.2 打开篡改猴的三个开关（**漏一个就等于白装**）

打开地址：`edge://extensions`

点击序列：
1. 左下角「**开发人员模式**」开关 → 打开（如果已经是开的，跳过）
2. 找到「篡改猴 / Tampermonkey」卡片 → 点「**详细信息**」
3. 详情页向下滚动，找到两个开关，都打开：
   - 「**允许用户脚本**」（Allow User Scripts）
   - 「**允许访问文件 URL**」（Allow access to file URLs）

**验证方法**（比肉眼靠谱）：截图后看这三个开关是不是都处于"开"的样式（通常为蓝色）。三个开关的坐标一旦被你定位，记下来，后面重装时复用。

> 为什么必须这三个：Edge 2025 年起强制拦截用户脚本。少「允许用户脚本」→ `.user.js` 会以纯文本显示、篡改猴不拦截；少「允许访问文件 URL」→ 本地方式安装会被拦。

---

## 2.3 安装 OCS 脚本

### 方式一：本地文件（**实测最可靠，优先用**）

```powershell
Copy-Item files\ocs.user.js "$env:USERPROFILE\Downloads\ocs.user.js" -Force
Get-Item "$env:USERPROFILE\Downloads\ocs.user.js" | Select-Object Length
# 期望 985417 字节；如果差太多说明文件损坏
```

然后用浏览器打开（注意用正斜杠）：

```
file:///C:/Users/<用户名>/Downloads/ocs.user.js
```

篡改猴会拦截并弹出安装页（标题「OCS 网课助手」，版本 v5.4.0）→ 点「**安装**」。

> ⚠️ **装成功之后不要再重复装同一个版本。** 篡改猴对已存在的同名脚本会提示「即将**重新安装**用户脚本 — 将重置所有脚本的设置」，点下去会把题库配置一起清空，等于白配。看到「重新安装」字样就点「取消」。

⚠️ 安装页的「安装」按钮**经常比截图里的位置偏**，因为弹窗有动画。正确做法：点之前先截图，按当前截图里的按钮中心点；点完再截图确认弹窗已关闭。

### 方式二：在线链接（备选，可能失败）

```
https://cdn.ocsjs.com/ocs.user.js
```

**已知失败模式**：篡改猴的「从 URL 安装」在其设置面板里，后台请求**不走系统代理**，在有代理/受限网络里会一直转圈。遇到就换方式一，不要在方式二上反复试。

---

## 2.4 验证

### 程序化验证（优先）

```powershell
powershell -ExecutionPolicy Bypass -File scripts\verify-setup.ps1
```

期望看到：`Tampermonkey (Edge)  PASS  installed, version 5.5.x`

### 界面验证

打开篡改猴面板：`chrome-extension://iikmkjmpaadaobahmlepeloendndfphd/options.html`
（Edge 里 `chrome-extension://` 同样有效）
点「已安装脚本」，列表里应有「**OCS 网课助手 5.4.0**」，状态绿色已启用。

### 真实页面验证（最终标准）

让用户（或你）打开任意网课视频页，5 秒内右侧应出现 OCS 悬浮面板。

- 面板出现 → 浏览器侧完成。目标是智慧树/MOOC 就继续 `03`，否则跳到 `04` 配题库。
- 面板不出现 → `05_TROUBLESHOOTING.md` 第 1 条，**不要重装**。

---

## 2.5 这一章的自检清单

- [ ] 篡改猴扩展目录存在
- [ ] 三个开关全开（开发人员模式 / 允许用户脚本 / 允许访问文件 URL）
- [ ] 篡改猴面板里有 OCS 5.4.0 且为启用状态
- [ ] 网课页面右侧出现 OCS 面板
- [ ] 如果用过方式二装篡改猴，记得交付前回滚注册表策略
