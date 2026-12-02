# 用本机 Ollama 起草建议

[返回首页](../README.md) · [人工审阅如何运行](ai-review.md)

Obsidian 的笔记是本地 Markdown。使用本机模型时，起草、核对、写入审阅清单可在离线条件下完成。脚本使用 Python 标准库，固定向 `127.0.0.1:11434` 发送本批明确选中的资料。它查找已经安装的精确模型名，再请求结构化 JSON。它不下载模型，也没有其他推理地址。 [Obsidian 存储方式](https://obsidian.md/help/data-storage) · [Ollama 本地模型列表](https://docs.ollama.com/api/tags) · [结构化输出](https://docs.ollama.com/capabilities/structured-outputs)

## 第一次准备

提前安装 Ollama 并下载一个适合本机的模型。安装和首次下载需要联网。严格离线操作时，将 Ollama 配成禁云并对本机监听。若使用终端启动，先退出已运行的 Ollama 实例，在单独的终端运行以下命令。也可按官方说明在 Ollama 设置中禁用云功能再重启。模型准备好后断网运行。 [Ollama 本地配置](https://docs.ollama.com/faq)

```bash
OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 ollama serve
```

脚本能限定自己的连接地址，已有 Ollama 进程的配置和它的出站网络由运行环境决定。团队成员可各自在本机运行模型，只选择已经批准处理的材料。离线本身也不会为本地记录加密。

## 生成并验收一份建议

先按[五分钟复现](ai-review.md#五分钟复现)生成审阅包。用 `ollama list` 查看本机的精确模型名，把下方占位符换成模型名（含标签）。

```bash
python3 tools/review.py --vault demo-vault suggest-local \
  --packet "$REVIEW_RUN_DIR/capture.review-packet.json" \
  --model "<本机模型名和标签>" \
  > "$REVIEW_RUN_DIR/capture.review-proposals.json"

python3 tools/review.py --vault demo-vault preview \
  --packet "$REVIEW_RUN_DIR/capture.review-packet.json" \
  --proposals "$REVIEW_RUN_DIR/capture.review-proposals.json"
```

`retrieve` 模式需要加 `--question "你的具体问题"`。如果第一次生成不稳定，先缩小选择范围。检查原文、理由和待确认项，再选编号，用该次预览的标识生成审阅清单。即使输出的 JSON 合法，也要复核它是否正确理解了引文。

本项目用本机模拟 HTTP 服务验证了请求范围、响应结构和失败路径。有实际模型的机器可以用上面的同一命令复现，模型的输出质量和耗时需要再测。
