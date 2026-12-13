# 标准化数据格式 v1

review-input.json 中所有账号、内容、数值和 example.com 链接均为虚构。只演示格式，不能用于生成真实账号结论。

## 顶层

- schema_version：整数 1。
- goal：本次真实目标。
- owner_account_id：当前自己的账号稳定标识；不能仅使用易重名昵称。
- coverage：本轮清点范围与计数，不能拿历史成功掩盖本轮失败。
- notes：笔记内容版本。相同 kind+account_id+note_id+observed_at 必须一致；改标题/正文后以新 observed_at 保存新版本。
- snapshots：指标快照。相同账号、笔记、时间、范围与区间不可出现冲突值。

history.json 可以用同一格式再次导入。输入顶层与记录字段采用白名单；不要保存密码、Cookie、令牌等秘密，白名单也不能清洗自由文本中所有潜在个人信息，需先脱敏。

## notes

kind 为 own 或 benchmark；account_id、note_id、title、url、observed_at 和 content_status 必填。

published_at 可为 null 或省略。content_status 是 reviewed、partial 或 unread，指专家实际读取内容的状态。content_summary 写真实摘要及未读范围；topic、format 为人工或专家依据内容归纳的简短标签。

同一笔记改标题后继续使用原 note_id。时间必须是带时区的 ISO 时间，脚本统一为 UTC。标准链接使用稳定 URL，脚本移除查询串与片段，不保存临时签名。

## snapshots

必填身份与 captured_at；metric_scope 为 cumulative 或 daily。来源至少包含 source_url 或 evidence_file。evidence_file 指向实际脱敏证据的路径，脚本不打开该文件，专家须自行核验并保留原 evidence 目录。历史文件本身不内嵌截图。

metrics 支持 impressions、reads、likes、comments、saves、shares、follows、inquiries。精确非负整数或 null；省略按 null 处理，不能用缺失补零。raw_metrics 保留近似表达，对应 metrics 值须留空。对标的两个字段都只允许公开互动项。benchmark 只接受公开互动的数字，不接受私有阅读、曝光、涨粉、咨询的数值。

daily 必须给 period_start、period_end（带时区，前者小于后者，后者不晚于采集时间），指明确统计窗口，不自动根据本地时区猜测日期。cumulative 不带这两个字段。不同日区间分别输出，不相加；同日多次查询只比较同区间快照。

脚本不解释平台百分比口径，也不计算因果或跨账号评分。保存/互动/咨询率均以 reads 为分母，缺项或 0 分母时结果为 null。

## coverage

scope、stop_reason 是清楚描述；total_visible 是平台可见总数，未知为 null。

enumerated 是当前范围去重后的清点数；content_reviewed 是完整审阅数；metrics_reviewed 是至少记录了一项精确数值或近似原文的笔记数。只访问了空的指标页时记入缺口。reached_end 只在有末尾证据时为 true。计数不一致会被拒绝或发出警告；脚本只能核对结构，不能证明页面真已读完。

数据冲突需要回源核对。纠错时保留原文件，以核实后的正确记录替换错误导入源，并重建对应历史；不要为冲突值捏造采集时间逃避检查。

## 本轮与历史

只把本轮取得的记录放入输入文件，上轮的 history.json 用 --history 单独传入。可直接读取 0.1.0 的合规历史文件。若旧数据包含对标私有指标或同一指标的近似与精确双重填报，先保留原件，核实并修正副本后再合并。

analysis.json 的 current_batch 统计本轮自有笔记的实际篇数及新增指标快照数。带入历史后，unique_own_notes 和 snapshot_count 包含往期。CSV 和 JSON 中的 in_current_batch 标记该行对应的快照是否出现在本轮输入，new_snapshot 则标记它此前是否未收录。补录的早期快照不代表刚发生的变化。delta 始终表示同口径最后两次采集的差值，需结合采集时间判断是否属于本轮。
