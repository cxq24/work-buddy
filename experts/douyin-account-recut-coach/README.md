# 抖音账号复盘与剪辑教练 1.1.1

面向使用 WorkBuddy 的创作者。复盘自己的账号，拆解同类作品，把下一条视频的优化建议交给剪辑人员或其他 AI。专家不负责制作、导出或发布成片。

## 下载与试用

| 使用场景 | 下载 |
|---|---|
| WorkBuddy 专家 ZIP 上传入口 | [专家包](https://raw.githubusercontent.com/cxq24/work-buddy/main/experts/douyin-account-recut-coach/douyin-account-recut-coach-1.1.1.zip) |
| 首次测试，需要说明和可选的浏览器连接组件 | [完整测试包](https://raw.githubusercontent.com/cxq24/work-buddy/main/experts/douyin-account-recut-coach/Douyin-Coach-WorkBuddy-1.1.1.zip) |

完整测试包需先解压。按其中的《01-安装与使用》操作，仅将内层专家 ZIP 交给支持此格式的入口。两个下载中的专家包完全相同。可用 [SHA256SUMS](SHA256SUMS) 核对。

第一次建议先对专家说：

> 用合成数据做一次完整复盘，给出账号分析、同行对标、下一条优化方向和可单独转交的剪辑参考稿。不要访问网页或写入长期档案。

需要 Python 3.10 或更高版本。加上策划的完整流程会生成以下文件。

| 文件 | 用途 |
|---|---|
| `account-report.md` | 账号与逐条作品的数据、对比和缺项 |
| `next-video.md` | 优先优化方向、同行做法、判断依据与复测指标 |
| `editor-brief.md` | 给制作方的参考镜头、口播与字幕，见[合成示例](editor-brief-demo.md) |

## 浏览器使用范围

扩展和本地 MCP 独立于专家，需要另行设置。只用用户已打开并点选的抖音标签页。登录状态由浏览器和平台管理。网页可能仅提供部分字段，抽帧不含原声。离线测试不需要浏览器。账号档案存放在用户指定的私有工作区，请勿将生成的配对文件、后台资料或本地档案上传到公开仓库。

已验证本地合成数据、交接稿、账号存储、MCP 图文传输和模拟标签切换。真实 WorkBuddy 客户端导入、扩展实装和抖音页面兼容性待实机验证。
