# Antigravity 接入与安装

本机已完成接入并通过 GUI 验收，当前部署优先查看 [deployment.md](deployment.md)。以下是可移植安装说明。

核查日期：2026-12-10。下面是官方文档及项目 README 支持的配置；不代表已在用户的 Antigravity 中运行验收。

## 安装本技能

Antigravity 当前文档列出的全局技能目录为：
`%USERPROFILE%/.gemini/config/skills/antigravity-windows-desktop/`

工作区目录为：
`<workspace>/.agents/skills/antigravity-windows-desktop/`

将整个技能文件夹（含 scripts 和 references）复制进去。Antigravity IDE 的 Customizations 可查看是否发现技能；CLI 可重新加载技能或开始新对话。旧版本也可能使用 `~/.gemini/antigravity/skills/`；以当前客户端实际发现结果为准，避免在多个目录维护同名的不同版本。

官方依据：
- [Agent skills](https://antigravity.google/docs/skills/)
- [Customization discovery](https://antigravity.google/docs/customization-discovery/)

## 路线一：本机 PowerShell

本包 desktop.ps1 提供只读 Diagnose、Inspect、Screenshot，以及 UIA Invoke、SetText。
input.ps1 提供聚焦、坐标点击、快捷键、纯文本粘贴、滚动。

需要运行在用户的 Windows 交互桌面，并且宿主允许本机命令执行。技能文件无法解除沙箱或策略限制。

初次验收只做：
1. Diagnose 能找到用户的 msedge 窗口；
2. Inspect 显示正确页面标题；
3. 截图文件能被 agent 的图像工具实际查看。
4. 再在临时空白文档验证输入；不要把生产文档当安装测试。

## 路线二：Windows-MCP

项目：[CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP)。

它以本机桌面为操作对象，提供截图、界面快照及输入等能力；适合复用已登录的 Edge，也能处理文件选择器和其他 Windows 软件。工具与参数以连接后 schema 为准。

先确认本机有 uvx（PowerShell 用 `Get-Command uvx`）。
以下是需要**合并**到现有 MCP 配置的示例，不可覆盖其他服务器配置：

```json
{
  "mcpServers": {
    "windows-desktop": {
      "command": "uvx",
      "args": ["windows-mcp", "serve"]
    }
  }
}
```

GUI 程序可能没有继承终端 PATH，此时将 command 改为本机实际 uvx.exe 的绝对路径。初次运行可能下载依赖。验收后需要可复现部署时，使用已验证的明确版本号，不把浮动 latest 当固定版本。

在 Antigravity IDE 中从 MCP Servers → Manage MCP Servers → View raw config 打开实际配置文件。当前官方文档列出的全局位置为 `~/.gemini/config/mcp_config.json`，工作区位置为 `.agents/mcp_config.json`。不要混用 Gemini CLI 的 settings.json 示例。

配置后按客户端方式重新加载 MCP，先截图/只读快照核对目标桌面，再做临时页面输入测试。仅有配置文件不代表连接成功。

官方依据：[Antigravity MCP](https://antigravity.google/docs/mcp/)。
以上 Windows-MCP 参数来自项目 README；本包不自动下载、运行 MCP 服务或更改用户配置。

## 路线三：只需要现有 Edge/Chrome 的网页

项目：[microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp)。
其 `--extension` 模式通过 Playwright Extension 连接正在运行的 Edge/Chrome，能够复用已登录标签页；需要安装扩展并由用户在界面完成连接授权。

```json
{
  "mcpServers": {
    "existing-browser": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest", "--extension"]
    }
  }
}
```

这是接入示例；需要重现环境时固定验证过的版本。不要把新建 persistent profile 或指定 edge 可执行文件等同于已接入用户现有 profile。不要自动复制 Cookie 或关闭用户浏览器来抢占配置目录。

## 更重的完整框架

[microsoft/UFO](https://github.com/microsoft/UFO) 的 Windows agent 使用 UIA、Win32 等集成桌面控制。适合研究完整桌面 agent 架构；对当前“给 Antigravity 加一套桌面工具”的需求，MCP 通常更直接。这是工程适配判断，未在用户的 Antigravity 内比较测试。

## 可直接交给 Antigravity 的请求

> 读取 antigravity-windows-desktop 技能。检查你真实拥有的本机命令执行或桌面 MCP，先只读观察我已经打开的 Edge：报告页面标题、账号/企业和当前文档。若无法接触桌面，运行 Diagnose 并报告进程、窗口句柄、会话及审批通道情况；不要改开隔离浏览器，不要绕过被拒绝的限制。
