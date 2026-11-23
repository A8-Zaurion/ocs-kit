这个文件夹是给「能操作电脑的 AI」用的，对话型 AI（豆包/Kimi等）请忽略。

适用前提：你有文件读写权限，能执行 PowerShell。
如果你的用户只是在聊天窗口里跟你说话，他不会用这些脚本 —— 请回到 01_STEP_BY_STEP.md 走人工指导路线。

文件说明：
1-install-tampermonkey.ps1   用注册表策略强装篡改猴（HKCU，免管理员；副作用：Edge 显示"由组织管理"）
2-install-ocs-userscript.ps1 把脚本落到 Downloads 并打开 file:// 触发篡改猴安装拦截
3-install-ocs-desktop.ps1    下载 111MB 安装包并静默安装（加 -Launch 直接启动）
verify-setup.ps1             只读体检，不改任何东西，随时可跑
9-remove-edge-policy.ps1     回滚第 1 个脚本写的注册表策略

执行顺序：1 → 2 →（智慧树/MOOC 再加 3）→ verify → 交付前跑 9 回滚策略。

注意：
- 脚本内容为纯 ASCII，避免 PowerShell 5.1 读中文脚本乱码。
- 所有下载都走官方 CDN（cdn.ocsjs.com），不依赖 GitHub。
- 篡改猴的「允许用户脚本」「允许访问文件 URL」「开发人员模式」三个开关无法用脚本代替，必须人工点，交付时务必确认。
