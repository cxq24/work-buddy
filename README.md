**WorkBuddy 专家与 Skill 产品仓库**

保留各产品源码、说明、样例和可提交的 ZIP。当前已有两个专家包；Skill 按实际产品需要增加。

| 产品 | 类型与版本 | 用途 | 源码与试用说明 | 提交包 |
|---|---|---|---|---|
| 小红书工具推广官 | 专家 1.0.0 | 工具与 Skill 研究、笔记配图、关联和授权发布 | [说明](experts/xhs-tool-promoter/README.md) | [ZIP](dist/xhs-tool-promoter-1.0.0.zip) |
| 小红薯账号运营官 | 专家 0.1.1 测试版 | 账号分析、公开对标、本周运营安排和下一篇草稿 | [说明](experts/xhs-review-planner/README.md) | [ZIP](dist/xhs-review-planner-0.1.1.zip) |

小红薯账号运营官按次运行。读取已登录账号需要 WorkBuddy 提供可操作对应会话的浏览器或获准连接器。参见[试用清单](experts/xhs-review-planner/references/delivery.md)和[本地验证记录](experts/xhs-review-planner/TESTING.md)。

运行 `python3 -m unittest discover -s tests -v` 检查本地脚本。打包使用：

```sh
python3 tools/build_expert.py --package xhs-review-planner
python3 tools/build_expert.py --package xhs-tool-promoter
```

无参数时仍打包原工具推广官。各包独立保存源码与版本，dist 中提供 ZIP 与 SHA256；不将用户的账号数据或登录凭据放入产品包。

**小红书工具推广官**

这是供 WorkBuddy 专家市场提交的专家包项目。作者为 CC。包定义使用 `expertType: agent`，不含 SKILL.md。

[下载 1.0.0 专家包](https://github.com/cxq24/work-buddy/raw/refs/heads/main/dist/xhs-tool-promoter-1.0.0.zip) · [查看 ZIP 文件](https://github.com/cxq24/work-buddy/blob/main/dist/xhs-tool-promoter-1.0.0.zip)

源码位于 [experts/xhs-tool-promoter](experts/xhs-tool-promoter/README.md)。生成的提交包放在 dist 目录。平台规范与能力边界见 [platform-evidence.md](experts/xhs-tool-promoter/references/platform-evidence.md)。

在本项目目录运行以下命令验证并打包。

```sh
python3 -m unittest discover -s tests -v
python3 tools/build_expert.py
```

修改头像源图后可运行 `python3 tools/draw_avatar.py`。该开发辅助脚本需要 Pillow，提交包自身不需要 Pillow。

包内包含专家定义、头像、产品研究与内容方法、发布流程、输入包清点脚本、配图排版脚本和发布前记录校验脚本。真实关联发布通过 WorkBuddy 运行时实际提供的浏览器或连接器完成。
