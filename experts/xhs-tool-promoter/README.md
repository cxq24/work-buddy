**小红书工具推广官 · WorkBuddy 专家 · 1.0.0**

作者为 CC，联系邮箱为 2650709753@qq.com。本包按 WorkBuddy 开放平台专家规范制作，类型为 `agent`，入口为 `.codebuddy-plugin/plugin.json` 与 `agents/xhs-tool-promoter.md`，未包含 SKILL.md 或 Skill 目录。

接收小工具、Skill 包、截图、背景说明与已发布链接，研究真实功能和用户场景，制作自然笔记及配图，并通过运行时可用的工具协助关联作品、授权发布和检查结果。

**提交与使用**

在 https://open.workbuddy.cn/ 登录开发者账号，通过专家提交入口上传本包 ZIP。该入口和提交要求以当前开放平台页面为准。市场上架需要平台审核，本地校验通过不代表审核通过。客户端“我的专家”中的创建与分享也不等于市场上架。

上传 ZIP 保留 `xhs-tool-promoter/` 顶层目录，与官方示例 ZIP 一致。解压后不要删除 `.codebuddy-plugin` 隐藏目录。作者信息、名称和展示文案已写入配置，名称当前选用“小红书工具推广官”，提交前可自行核对。

召唤专家后，可直接发送以下任务。

> 这是我的产品包与已发布链接。请先读懂产品，选择一个真实用户场景，做一篇笔记和三张配图。先给我预览。

> 请使用我已登录的指定账号，关联刚才确认的作品，直接发布这一篇笔记并核实结果。

**实际能力依赖**

专家的方法与运行时执行工具共同完成任务。系统分配的读取与写入工具用于研究材料。网页查询需要搜索或抓取能力。自动关联和发布需要已连接、实际支持对应操作的小红书工具，或可操作当前官方发布界面的浏览器工具，以及用户登录和授权。

本包没有伪造小红书 API、连接器标识或挂载参数，也没有内置登录凭据。Skill 与小工具在当前账号内是否均提供可用关联入口，需要实际页面验证。入口不可用时，专家保留草稿并说明阻塞，不把普通链接冒充作品关联。

不要求为了使用专家而额外安装一个同名 Skill。若客户端没有浏览器操作能力，可连接合适的浏览器工具。官方 Agent Browser 是一种可选能力，具体安装和权限由用户的 WorkBuddy 环境管理。

图片可通过系统图片工具完成，也可运行本包的 HTML 排版脚本并用浏览器截图导出。脚本需要 Python 3.9+。使用 `--shot` 导出需要 Python Playwright 与可用 Chromium；仅生成 HTML 无第三方依赖。本包不自动安装软件或下载浏览器。

**辅助命令**

以下命令在解压后的专家包根目录运行，输出路径需尚不存在。Windows 可按本机环境将 `python3` 换成 `python`。

```sh
python3 scripts/research_package.py /path/to/product.zip --output /path/to/new-campaign/research.json
python3 scripts/make_cards.py examples/cards.json --output /path/to/new-card-preview --shot
python3 scripts/check_campaign.py /path/to/campaign.json
python3 scripts/check_campaign.py /path/to/campaign.json --publish
```

`examples/cards.json` 是明确标注的虚构产品排版演示，不用于真实推广。正式任务复制并填写内容规格，以 `screenshot` 指定相对于规格文件的真实截图路径；没有截图的卡片可用 `highlight` 做文字排版，不生成虚假界面。每张卡片还支持 label、headline、subtitle、footer。

默认竖图为 1080×1440，这是设计默认值。发布前由专家检查真实截图、字体、裁切、可读性及平台当前限制。`make_cards.py` 输出 HTML，添加 `--shot` 才会额外生成 PNG。脚本优先使用 Playwright 自带浏览器，缺失时查找本机 Chromium 或 Chrome，也可用 `--browser-executable` 指定已安装的兼容浏览器。字体依赖运行环境提供中文字体。

`check_campaign.py` 只检查本地必填项、长度、图片文件和记录的一致性，不负责核实账号、真实挂载、用户授权、社区规则或发布结果。审核和关联证据必须来自实际操作。`--publish` 的重复提交检查会阻止处于已尝试提交状态的任务通过，恢复任务应先查平台状态。

**交付与验证范围**

包结构以官方公开规范为依据，本地包含格式检查、脚本测试与制图导出验证。市场解析、召唤、实际产品研究质量、小红书登录、作品关联及发布，须在拥有对应工具与账号的 WorkBuddy 实例中验收。本包不承诺曝光或流量。

发布授权默认按当前任务判断。明确授权直接发布时无需重复确认；未授权时先预览。账号登录、验证码和平台要求的用户操作始终由用户完成。详细方法见 references 目录。
