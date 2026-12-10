---
name: computer-use-windows
description: 在 Windows 上读取应用界面、截图、点击控件和填写表单。用户要求操作本机软件或已登录浏览器时使用；优先使用现有电脑或浏览器工具，在允许本地执行时可用 PowerShell UI Automation。
---

# Windows 电脑操作

把用户要求的界面操作实际执行并验证结果。本技能提供操作方法，不会启用缺失的工具或扩大系统权限。

## 选择入口

- 先检查本会话实际提供的 computer、browser、chrome 工具和对应使用说明。有适用工具时按其规则使用。
- 没有专用工具时，若本地执行接口及本会话指令允许，可使用本技能 `scripts/desktop.ps1`。不要只因缺少名为 computer_use 的工具就判定不能操作。
- 若运行环境不是 Windows、无法接触用户桌面或访问被拒绝，说明具体限制；不要用其他执行通道规避限制。

## 操作流程

1. 用 Inspect 读取目标窗口，或截图后实际查看图片。首次先做只读检查。
2. 根据当前界面选择控件。优先使用 AutomationId；否则使用准确名称。有多个窗口或多个匹配控件时，缩小选择范围，不猜第一个。
3. 在用户已授权的任务范围内执行操作。登录、验证码及密钥由用户直接在界面处理，避免读取或输出密码、令牌、Cookie。
4. 每次页面跳转或弹窗后重新观察；点击成功只是动作完成，提交成功需用记录、状态或结果验证。

表单提交、发布、购买、删除等外部操作必须有与具体任务相符的授权。单独调用本技能不构成这些动作的授权。只在实际缺少授权或信息时询问，不重复确认已有授权。

## PowerShell 辅助脚本

下列路径以技能目录为基准。PowerShell 7 或 Windows PowerShell 均可调用；截图路径使用当前任务允许写入的绝对路径。

```powershell
& '<技能目录>/scripts/desktop.ps1' -Action Inspect -ProcessName msedge
& '<技能目录>/scripts/desktop.ps1' -Action Diagnose -ProcessName msedge
& '<技能目录>/scripts/desktop.ps1' -Action Screenshot -ProcessName msedge -OutputPath 'D:/当前工作区/screen.png'
& '<技能目录>/scripts/desktop.ps1' -Action Invoke -ProcessName msedge -Name '查看提测记录'
& '<技能目录>/scripts/desktop.ps1' -Action SetText -ProcessName msedge -AutomationId 'branch' -Text 'zjx-competition'
```

- `-WindowTitle` 是可选的窗口标题通配筛选；匹配多个窗口时必须缩小范围。
- `-ControlType Button` 等可进一步区分同名控件。
- Inspect 输出名称、控件类型、标识及屏幕坐标，不读取输入框内容。
- Screenshot 保存整个主屏幕；执行后用本会话图片查看工具检查文件，注意用户桌面可能包含无关内容。
- Invoke 使用控件公开的 Invoke、SelectionItem 或 ExpandCollapse 模式。模式不支持时明确报错；不要把报错当成功。
- 原生控件定位失败时，可以依据最新截图使用获准的截图/鼠标工具。注意 DPI 缩放：截图像素、UIA 坐标和逻辑坐标可能不同，先核对位置。不要用坐标反复盲点。

## 结果与排障

### 进程存在，但窗口句柄为 0

默认沙箱可能允许枚举 Edge 进程，却无法取得桌面窗口句柄，即使进程与执行环境的 SessionId 相同。`Expected one matching window; found 0` 或无句柄错误不能单独证明用户没有打开 Edge。

先运行 Diagnose。若进程存在而 WindowHandleCount 为 0，检查本会话执行工具是否有获准的桌面/宿主执行通道。例如，提供 `sandbox_permissions` 参数的 exec_command 可能允许以 `require_escalated` 请求经审批的宿主执行；只能通过该工具既有审批机制，对同一个只读 Inspect 做一次验证。此参数并不等于 Windows 管理员权限，也不保证其他对话可用。已有明确拒绝或禁止时停止该路线。

如果获准通道能读到窗口，再继续任务；如果没有此通道、请求被拒绝或仍无法访问，报告实际观测及限制，不声称技能能够解除隔离，也不要反复启动 Edge 或不断重试同一命令。

保存任务需要的截图及简短执行记录，区分“已操作”“已提交”“处理中”“失败”“成功”。截图必须来自真实运行，不能用预期结果代替。

遇到失败先查可见错误及受支持的诊断信息。先验证焦点、选择器、页面状态和权限；不要因观察超时就重复提交。不要读取浏览器凭证存储、绕过登录或网页权限，也不要把开发者工具或内部组件状态读取作为默认操作方式。
