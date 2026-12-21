# Review-first AI workflows for Obsidian

**English** · [简体中文](README.md) · [Engineering evolution](docs/EVOLUTION.md)

Turn selected Markdown notes into a follow-up list with links to the original evidence. The review tool checks quoted passages and source versions, shows the proposed actions, and writes only the proposals you approve. A quote establishes what a note says. You still decide whether the proposed inference follows from it.

| Workflow | What to bring | What to review |
| --- | --- | --- |
| Inbox triage | Inbox items and a few related notes | Suggested actions, destinations and possible duplicates |
| Retrieval | A question and notes selected by search or topic | A sourced answer, reusable methods and gaps in the evidence |
| Weekly review | Project cards, updates and outstanding actions | Stalled items, unresolved dependencies and next steps |
| Personal closeout | Project notes and acceptance records | Confirmed outcomes, unfinished actions and lessons to reuse |
| Team handoff | Shared project cards and approved summaries | Recorded decisions, unconfirmed commitments and handoff conditions |

## Architecture

```mermaid
flowchart TD
    Notes["Select Markdown files from a vault"] --> Packet["review.py packet · source paths, text and SHA-256"]
    Packet --> Model["Your AI environment or local Ollama"]
    Model --> Proposals["Proposal JSON with IDs and verbatim quotes"]
    Packet --> Preview["preview · check source versions and quotes"]
    Proposals --> Preview
    Preview --> Approval["Review the evidence and select IDs"]
    Approval --> Apply["apply · check preview token and revalidate"]
    Apply --> Queue["Sourced Markdown checklist in Reviews"]
    Queue --> Obsidian["Review in Obsidian Bases and act on selected items"]
```

[tools/review.py](tools/review.py) uses the Python standard library. Packet creation, preview and writeback run locally, and the preview token binds the packet to its proposal document. With `suggest-local`, [tools/ollama_local.py](tools/ollama_local.py) calls an available model in a local Ollama service. You can also generate the same proposal format in your chosen AI environment. The tool writes approved items under `Reviews/`. People check the original notes and update project state in Obsidian. [End-to-end example](#run-an-english-example-in-five-minutes) · [Local model details, Chinese](docs/offline.md)

## Run an English example in five minutes

From the repository root, use Python 3.9+ on macOS or Linux. This walkthrough uses a fictional note and a prepared model response. It runs locally with the Python standard library. The temporary copy lets you repeat it without altering the example.

```sh
review_dir="$(mktemp -d)"
cp -R examples/en/vault "$review_dir/vault"
python3 tools/review.py --vault "$review_dir/vault" packet --mode triage \
  Inbox/Handoff.md > "$review_dir/packet.json"
python3 tools/review.py --vault "$review_dir/vault" preview \
  --packet "$review_dir/packet.json" --proposals examples/en/triage.json
```

Read P1 and P2 alongside their source quotes. P1 proposes testing two handoffs with different evidence. P2 asks where an earlier template can be found. To accept only P1, replace the placeholder below with the **Review token** printed by the preview.

```sh
python3 tools/review.py --vault "$review_dir/vault" apply \
  --packet "$review_dir/packet.json" --proposals examples/en/triage.json \
  --review-token 'PASTE_THE_PREVIEW_TOKEN' --accept P1 --name handoff-trial
```

Open `Reviews/handoff-trial.md` under `$review_dir/vault`. The review tool prints this vault-relative path. In the generated note, the heading `已采纳的 AI 建议` means “Accepted AI suggestions.” The note contains the accepted action and a link back to its source. P2 stays in the preview. If a cited note or proposal changes, make a new packet or preview as appropriate and review it again. [Source note](examples/en/vault/Inbox/Handoff.md) · [Example response](examples/en/triage.json)

## Use your own vault

Choose the relevant notes for each run. Use the same packet/preview/apply sequence with `triage`, `retrieve`, `weekly`, `closeout` or `handoff`. The built-in Obsidian Bases use the stored value `待落实` for pending actions and `已处理` for reviewed items. Keep those literal values when using the supplied views. The sample vaults illustrate PARA folders, topic indexes, properties and project templates. [Personal vault, Chinese](demo-vault/Start.md) · [Team vault, Chinese](team-demo/Start.md)

To draft proposals with a local Ollama model, install it, make the model available locally, and supply its exact name from `ollama list`:

```sh
python3 tools/review.py --vault "$review_dir/vault" suggest-local \
  --packet "$review_dir/packet.json" --model YOUR_LOCAL_MODEL \
  > "$review_dir/proposals.json"
```

For retrieval, also supply `--question`. Review the generated proposals using `preview`. Model quality and time saved depend on your own tasks. For a useful comparison, track time to find the original note, corrections per proposal, and how long accepted actions stay open.

Run `python3 -m unittest discover -s tests -v` for the implementation checks, including stale sources, invalid quotes and explicit acceptance.
