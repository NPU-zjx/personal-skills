# 验证记录

日期：2026-12-10。

后续更新：已部署 Windows-MCP 0.8.1 并合并全局 MCP 配置；Antigravity 新会话已完成真实 Edge 标签识别、打开测试新标签、读取随机验证码、填写并点击验证的 GUI 验收。Codex 独立核对 UIA 的 PASS 文本和 Antigravity 截图。详情见 deployment.md。下面保留技能初次创建时的测试记录，不代表当前 MCP 仍未安装。

- SKILL.md 通过 skill-creator 的 quick_validate.py。
- desktop.ps1 和 input.ps1 通过 PowerShell 语法解析。
- desktop.ps1 来自本机既有 computer-use-windows 技能，曾在本对话经审批的宿主桌面通道完成 Edge UIA 检查、截图及飞书界面操作。
- 本次在默认沙箱运行 Diagnose 能输出结构化结果，但看不到 msedge 进程；这是当前执行环境的观测，不是用户没打开浏览器的结论。
- 本次未成功建立可被进程主窗口枚举识别的临时 WinForms 测试窗口，因此新增 input.ps1 尚未完成正向 GUI 输入验收。它不应被标注为已在 Antigravity 实测通过。
- 未安装或运行 Windows-MCP、Playwright MCP，未更改 MCP 配置；配置来自对应项目 README。
- Antigravity 仍需自行发现技能、获得获准的桌面执行通道并完成 setup.md 的只读验收。安装文件不等于已经接通工具。
