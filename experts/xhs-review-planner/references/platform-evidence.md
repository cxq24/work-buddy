# 依据与验证范围

「小红薯账号运营官」为 0.1.1 测试专家包，类型 agent，作者 CC。格式沿用仓库既有 WorkBuddy 专家包规范与字段，包含 plugin.json、单一 agent 定义、头像、说明、方法和本地数据处理脚本。不依赖额外同名 Skill。

2026-12-13 复核[专家包规范](https://open.workbuddy.cn/docs/expert)及[开发者公约](https://open.workbuddy.cn/docs/developer-agreement)第 2.1、2.2 节。市场名称与插件标识分开配置。CC 为独立作者，第三方平台名称用于说明适用场景。审核结果以开放平台通知为准。

相关文档

- 专家包规范：https://open.workbuddy.cn/docs/expert
- 专家使用说明：https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Expert-Center
- 浏览器能力说明：https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/WorkBuddy-Zero-Cost-Skill-Top-10/Agent-Browser
- 定时任务：https://www.workbuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Automation-Guide
- 小红书小工具 API 清单：https://miniapp-sandbox.xiaohongshu.com/minitool/guide/docs/platform-api-list.md
- 小红书发布笔记：https://miniapp-sandbox.xiaohongshu.com/minitool/guide/docs/platform-api-post-note

2026-12-12 本版通过 HTTPS 获取并阅读专家包规范正文，复核 agent 入口、maxTurns、中文市场描述 40–50 字、头像 512×512 且不超过 500KB、分类和可选依赖声明。工具权限由平台分配；标签与快捷提示沿用仓库的各三项。本版本地检查这些格式，不把本地通过等同市场审核或运行时通过。

本包没有独立小红书 API、账号 OAuth 应用、后台抓取服务或数据库。用户登录后通过当前真实可操作的官方界面与获准连接器读取。全量指当前筛选范围内可访问的笔记，不能保证平台提供无限历史或任意账号私有指标。公开搜索不是全站数据库。

小工具发布回调不能证明审核通过，也不能推导出后台指标读取权限。不得把用于发布的 SDK 当作账号分析 API。页面可能变动，按真实工具协议和当前界面处理，不绑定未验证的路由、选择器或接口。

本地验证：包结构、计算脚本、样例数据、重复导入与冲突/缺值/不同统计口径等用例、ZIP 完整性。未验证：用户 WorkBuddy 客户端解析与召唤、浏览器登录、实际后台翻页与详情读取、真实公开搜索、发布与定时任务。上述事项属于交付后的运行验收，不写作已经通过。
