# Personal Skills

个人维护的 Agent 技能集合，覆盖 Windows 桌面操作、飞书文档、中文写作、项目实践、性能分析和实验报告。

每个技能独立放在 `skills/<name>/`，入口为 `SKILL.md`，相关脚本、参考资料和模板随技能一起保存。

## 技能目录

| 技能 | 用途 | 运行条件 |
| --- | --- | --- |
| [computer-use-windows](skills/computer-use-windows/SKILL.md) | 读取 Windows 界面、截图、操作控件与表单 | Windows，已获准的桌面工具或 PowerShell UI Automation |
| [antigravity-windows-desktop](skills/antigravity-windows-desktop/SKILL.md) | 在 Antigravity 中连接并操作用户真实桌面 | Windows，宿主实际提供的桌面通道 |
| [feishu-cross-enterprise-copy](skills/feishu-cross-enterprise-copy/SKILL.md) | 飞书文档跨企业复制、核对及切回账号 | 已登录的飞书账号与电脑操作能力 |
| [humanizer-zh](skills/humanizer-zh/SKILL.md) | 润色中文，保留事实、语气和确定程度 | 文本或可读取的文档 |
| [project-practice](skills/project-practice/SKILL.md) | 按任务书完成项目、验证和证据交接 | 对应项目工具链 |
| [profile-and-verify](skills/profile-and-verify/SKILL.md) | 接入 profiler，验收性能、显存与内存证据 | 对应训练或推理环境，已授权的实验范围 |
| [technical-report-zh](skills/technical-report-zh/SKILL.md) | 把实验与优化结果写成结论先行、数字可追溯的中文技术报告，并核对链接、图号和数字 | 实验记录；核对脚本需要 Python 3.9+ |
| [lab-report-zh](skills/lab-report-zh/SKILL.md) | 中文实验报告、Word 模板与排版检查 | Python；Word/PDF 导出依赖见技能说明 |
| [word-experiment-report](skills/word-experiment-report/SKILL.md) | 建立报告工作区，组织源码、截图与 Word 交付 | PowerShell；报告工具依赖见技能说明 |

## 使用

```bash
git clone https://github.com/NPU-zjx/personal-skills.git
```

最直接的调用方式是向 Agent 提供技能文件的完整本地路径：

> 请阅读 `<仓库目录>/skills/profile-and-verify/SKILL.md`，验收 `<产物目录>` 中已有的 profiler 结果，不启动新实验。

客户端已经发现技能时，可用 `$profile-and-verify` 这类名称调用。安装位置与发现方式取决于客户端；把仓库克隆到任意目录不代表技能自动启用。技能也不会自行获得桌面、服务器或账号权限。

复制安装单个技能时，应复制整个技能目录；`feishu-cross-enterprise-copy` 还需能访问 `computer-use-windows`。报告技能的模板、图片与脚本也要一起保留。

## 维护

以后在本仓库内修改 `skills/`，按 [维护说明](CONTRIBUTING.md) 完成检查、记录变更并推送。仓库是发布与维护入口，旧本地目录不自动双向同步。

```bash
python scripts/validate_skills.py
git diff --check
git status --short
```

GitHub Actions 会检查技能索引、相对链接、Python 语法和常见敏感文件；这些检查不等于实际桌面操作、报告排版或 GPU 实验验收。

参见 [技能清单](catalog.json)、[变更记录](CHANGELOG.md)、[来源与许可](THIRD_PARTY_NOTICES.md)。
