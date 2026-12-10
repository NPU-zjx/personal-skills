# 维护说明

## 新增技能

1. 新建 `skills/<name>/SKILL.md`，在开头的 YAML 元数据中填写 `name` 和 `description`。名称使用小写字母、数字与连字符，并与目录名一致。
2. 写明适用范围、依赖、操作流程和验证方法。项目事实、账号、机器地址和实验结果放在项目工作区，不混入通用技能。
3. 脚本放在 `scripts/`，参考资料放在 `references/`，模板放在 `assets/`。使用相对链接，避免依赖某台电脑的个人路径。
4. 更新根目录 `catalog.json`、README 技能表和 `CHANGELOG.md`。引用第三方内容时同时更新来源及许可说明。

## 更新与验证

先阅读目标技能与相关文件。保留用户原有数据和已确认的约束；只运行与当前改动有关、且已经授权的检查。技能文档中的示例不构成实际运行实验或操作账号的授权。

提交前运行：

```bash
python scripts/validate_skills.py
git diff --check
git diff --stat
git status --short
```

修改报告生成器时，安装对应技能的 `requirements.txt` 并运行已有测试；涉及文档视觉变化时另做渲染检查。修改 PowerShell 脚本时先检查语法，实际桌面测试必须在获准的 Windows 会话执行。不要为了 CI 自动点击桌面或启动远程实验。

确认暂存区只包含本次修改，然后提交、推送：

```bash
git add <本次修改的文件>
git diff --cached --stat
git commit -m "docs: clarify profiler acceptance workflow"
git push origin main
```

提交标题具体描述改动，区分 `docs:`、`fix:`、`feat:` 与 `chore:`。大改动优先通过分支和 Pull Request 评审。上面的路径及标题是用法示例，实际操作按当前任务选择。

## 发布边界

仓库公开。不要提交密码、Token、Cookie、SSH 私钥、真实 MCP 认证配置、个人聊天记录、运行日志或项目实验产物。`.gitignore` 只用于过滤常见文件，不能代替检查暂存内容。

本次导入后的维护版本以本仓库为准。修改旧技能目录不会自动更新这里；需要时单独比较并同步相关文件，避免整目录覆盖新修改。
