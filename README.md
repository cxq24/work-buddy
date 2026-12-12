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
