# 工作流演示

本库所有业务数据均为虚构。[在线案例](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow) · [AI 审阅记录](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/blob/main/docs/ai-review.md)

1. 打开[原始随记](Inbox/Raw%20capture.md)，按 S1、S2、S3 比对审阅记录。这条原始输入留在演示用收件箱里，方便反复查看。
2. 打开[项目工作台](Projects/Workbench.base)，切换「当前推进」和「等待跟进」，查看下一步和等待依赖。
3. 分别从[工作执行](Topics/Work%20execution.md)和[工具与方法](Topics/Tools%20and%20methods.md)打开同一篇笔记。
4. 在周末插入[周复盘模板](Templates/Weekly%20review.md)，检查收件箱、项目下一步和可沉淀知识。

试跑后，打开[项目试跑记录](Projects/Trial%20record.md)，试着区分已验证结果、未交付项和可复用经验。 [个人结案与团队交接](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/blob/main/docs/personal-team.md)

## AI 审阅待落实

跑完在线案例的「五分钟复现」后，这张表会出现带来源链接的审阅清单。在 Obsidian 落实清单，再把 `review_state` 改为「已处理」。

![[Reviews/Queue.base#待落实]]

## 待整理

![[Inbox/To triage.base#待整理]]

## 当前推进

![[Projects/Workbench.base#当前推进]]

## 等待跟进

![[Projects/Workbench.base#等待跟进]]

## 在 Obsidian 体验

下载整个仓库，选「打开文件夹作为仓库」，路径指向 `demo-vault`。打开 `Start.md`，在阅读视图看嵌入视图。示例使用 Obsidian 核心 Bases 和 Templates。

复制本库再做分流实验。在命令面板使用「新建笔记」，检查新条目进了 `Inbox`。移动到其他目录，它就会退出待整理视图。用「Templates: Insert template」可以插入项目卡和周复盘模板。
