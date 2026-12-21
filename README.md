# 用 AI 持续管理 Obsidian

[English](README.en.md) · **简体中文** · [工程演进记录](docs/演进记录.md)

每天收进来的笔记怎么分流？跨几个项目的经验下次去哪找？每周复盘时，哪些项目只写了「进行中」却没有下一步？

我把这些事和个人项目结案、团队交接放进同一个流程。**Obsidian 保存笔记和项目状态，AI 按原文提出整理建议，人决定是否采纳。** 我写了一个本地审阅工具，把采纳的建议存成带出处的行动清单，再用 Obsidian 的 Bases 跟踪哪些还待落实。

[五分钟跑一遍样例](docs/ai-review.md#五分钟复现) · [个人结案与团队交接](docs/personal-team.md) · [本机模型](docs/offline.md) · [验收与度量](docs/evaluation.md)

## AI 每次帮我做什么

| 场景 | 我给 AI 什么 | 我拿回什么 |
| --- | --- | --- |
| 新笔记积累到一批 | 本次收件和我挑出的少量候选笔记 | 建议去向、可执行的下一步、待核对的重复候选 |
| 找以前做过的方法 | 问题和我从搜索或主题索引选中的笔记 | 带原文依据的答案、可复用的做法、目前缺少的证据 |
| 周末看项目和知识库 | 进行中和等待的项目卡、已选的进展记录、上次待落实项 | 停滞项、待确认的状态、下一步建议和可补的链接 |
| 个人项目准备结案 | 项目卡、验收记录和相关方法笔记 | 已证实的结果、遗留动作和可沉淀的经验 |
| 团队决定和交接 | 共用项目卡和批准分享的摘要 | 有出处的决定、待确认承诺和交接条件 |

AI 提议的归类可以编辑，无法核实的项留待确认。我的周复盘会回看待落实清单，人工改项目状态、补链接或整理笔记，再把该批审阅标记为「已处理」。

## 系统架构

```mermaid
flowchart TD
    Notes["从 Vault 选择 Markdown 文件"] --> Packet["review.py packet · 来源路径、正文、SHA-256"]
    Packet --> Model["选用的 AI 环境或本机 Ollama"]
    Model --> Proposals["带编号和原文引文的建议 JSON"]
    Packet --> Preview["preview · 校验来源版本和引文"]
    Proposals --> Preview
    Preview --> Approval["人工核对并选定编号"]
    Approval --> Apply["apply · 检查预览标识并重新校验"]
    Apply --> Queue["Reviews 中带来源链接的 Markdown 清单"]
    Queue --> Obsidian["在 Obsidian Bases 回看并人工落实"]
```

[tools/review.py](tools/review.py) 只用 Python 标准库。打包、预览和落盘可在本机运行，预览标识绑定此次资料包与建议。采用 `suggest-local` 时，[tools/ollama_local.py](tools/ollama_local.py) 调用本机已准备好的 Ollama 模型。也可以在自选 AI 环境生成同样格式的建议。工具把获批项写到 `Reviews/`，由人通过 Obsidian 核对原文并更新项目状态。 [端到端命令](docs/ai-review.md#五分钟复现) · [本机模型](docs/offline.md)

## 一个工作例子

收件箱里有条「两个小组对周报中的完成标准理解不同」。AI 建议用两条样例测试汇总，一条有验收证据，一条缺证据。另有一项建议把「状态口径」方法补到交接项目卡上。我可以先采纳试跑方案，把补链接留待确认。工具写出一条有原文链接的审阅清单，原始随记和项目卡保留原样。周复盘时，我用新的进展记录重新检查交接能否启动。

[原始随记](demo-vault/Inbox/Raw%20capture.md) · [分流建议样例](examples/triage-proposals.json) · [周复盘建议样例](examples/weekly-proposals.json)

## Obsidian 的分工

- **目录服务于行动。** 用轻量 PARA 判断一条记录该进项目、长期责任、参考资料还是归档。明确交付且涉及多步的事才建项目卡，单步进待办。 [PARA 原文](https://fortelabs.com/blog/para/)
- **主题索引服务于查找。** 同一篇方法笔记可以从多个主题和项目打开，正文有一个主位置。主题入口写清何时适用，值得复用的知识再拆出。 [Nick Milo 关于主题索引的说明](https://nickmilo.substack.com/p/navigating-the-consequences-of-the)
- **属性服务于筛选。** 项目阶段、知识成熟度、优先级和隐私分别管理。Bases 展示项目和 AI 审阅队列，模板提供起点。 [Obsidian Bases](https://obsidian.md/help/bases) · [Properties](https://obsidian.md/help/properties) · [Templates](https://obsidian.md/help/plugins/templates)

## 已实现与可验证的范围

`tools/review.py` 使用 Python 标准库。它打包显式选中的 Markdown、检查引用和来源版本、预览 AI 建议，用预览标识绑定审核过的内容，只按确认的编号生成新的审阅笔记。你可以自选模型，也可以用 `suggest-local` 连接本机 Ollama 起草建议。安装并准备好本地模型后，可按文档在断网条件下运行。引用匹配只能证实某句话在原文中出现，采纳前仍要核对推断。

公开仓库用独立的[个人 Vault](demo-vault/Start.md)和[团队 Vault](team-demo/Start.md)演示。数据和示例响应均为虚构。Notion 导出是我使用本地库的背景。这个项目的验证重点是日常审阅如何接回行动，长期能省多少时间请按实际任务记录。 [本地命令与提示词](docs/ai-review.md) · [测试和度量](docs/evaluation.md)
