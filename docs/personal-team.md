# 个人结案与团队项目交接

[返回项目首页](../README.md) · [审阅命令基础](ai-review.md) · [本机模型](offline.md)

把一个项目做完，和把进展讲清楚，是笔记最容易拖到下周的两件事。个人结案用验收记录校对完成状态，团队交接用批准的摘要核对谁确认了什么。两者共用同一套 AI 审阅，但各自保留一份有明确维护人的主记录。

## 个人结案和知识复用

选项目卡、最新验收记录和相关方法笔记。让 AI 分开给出「已证实的结果」「未完成的动作及去向」「可能复用的方法」。没有直接验收证据的事项继续留在进行中或等待。某条方法在另一个实际场景用过并留下结果，再考虑把它提到「已沉淀」。

```bash
PROJECT_REVIEW_DIR="$(mktemp -d)"
python3 tools/review.py --vault demo-vault packet --mode closeout \
  "Projects/Weekly report template.md" "Projects/Trial record.md" \
  "Knowledge/Normalize status before aggregation.md" \
  > "$PROJECT_REVIEW_DIR/closeout.review-packet.json"
python3 tools/review.py --vault demo-vault preview \
  --packet "$PROJECT_REVIEW_DIR/closeout.review-packet.json" \
  --proposals examples/closeout-proposals.json
```

样例里，两条记录已试跑通过，但交付模板和说明仍缺。C1 记录试跑结果，C2 推荐先补交付物，C3 提炼「缺证据先挂起」并保留知识成熟度。把采纳项放入审阅清单，再在项目卡和方法笔记中各写一条可回查的记录。[试跑原文](../demo-vault/Projects/Trial%20record.md) · [结案建议 JSON](../examples/closeout-proposals.json)

## 团队决策和交接

团队项目有一篇共用 Markdown 卡作为状态来源，由团队指定的人合并更新。个人 Vault 里的草稿、判断和反思留在个人库。需要交接的部分先经人工删减、批准，再写成单独摘要。人在工作副本里审阅，通过后把确认过的字段和证据写入共用卡。团队侧的新结果进入个人经验库时走同样的筛选。

| 谁做 | 负责的工作 |
| --- | --- |
| 记录人 | 提供可共享的摘要，区分事实、讨论选项和明确承诺 |
| AI | 提炼决定和适用范围，标出缺少的验收条件，建议待确认问题 |
| 项目维护人 | 确定哪条来自真正的决定，把确认后的结果更新到共用卡 |
| 认领人 | 亲自确认负责人、日期和交付内容，提出变更时补一条来源记录 |

### 复现一次交接

```bash
PROJECT_REVIEW_DIR="$(mktemp -d)"
cp -R team-demo "$PROJECT_REVIEW_DIR/team"
python3 tools/review.py --vault "$PROJECT_REVIEW_DIR/team" packet --mode handoff \
  "Projects/Weekly status.md" "Updates/Approved excerpts.md" \
  > "$PROJECT_REVIEW_DIR/handoff.review-packet.json"
python3 tools/review.py --vault "$PROJECT_REVIEW_DIR/team" preview \
  --packet "$PROJECT_REVIEW_DIR/handoff.review-packet.json" \
  --proposals examples/handoff-proposals.json
```

预览 H1 后，维护人可把「采用事项、状态、证据三个字段试用」写入项目卡，并把决定状态改为「已确认」，适用范围仍是试用。H2 保留负责人和日期的空白，周五只是讨论选项。H3 写进待办的第一步是请团队确认认领人与时间。按[采纳命令](ai-review.md#五分钟复现)可以在临时工作副本生成审阅清单；共用卡需要维护人另行修改。[共用卡](../team-demo/Projects/Weekly%20status.md) · [批准的摘要](../team-demo/Updates/Approved%20excerpts.md) · [交接建议 JSON](../examples/handoff-proposals.json)

共享方式由团队选择。使用 Git 时，适合让维护人以小提交或审阅合并更新同一篇共用卡。离线时可以先在本地记录，联网后再走团队确认流程。共享仓库只收批准的记录，工作副本的 AI 审阅包、日志和个人笔记保留在本地范围内。不同角色的文件访问由团队存储权限管理。 [Obsidian 本地数据与同步](https://obsidian.md/help/data-storage)

## 后续还有哪些可做

先看上述两条流程能否减少反复确认。下一步可以按实际症状选工具。经常找不到旧结论时，给重要决定记下「当时的假设」和「何时复查」，按复查日期整理。经常重复分流时，用选定笔记和原文哈希筛出完全重复的候选，再人工查独有信息。只有主题索引和关键词检索开始漏掉重要内容时，才值得试本地全文索引或语义搜索，并记录检索命中率、维护时间和索引的数据范围。
