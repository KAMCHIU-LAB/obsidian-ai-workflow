# Engineering evolution

[简体中文](演进记录.md)

Each milestone records the problem or constraint and the engineering decision that followed. Dated evidence describes verification recorded at that version, with source commits for review.

## 2026-12-02 · Convert AI suggestions into reviewable actions

AI organization suggestions needed traceable source evidence, human approval, and follow-up before becoming part of daily knowledge-base work. An isolated Obsidian demo with synthetic notes connected source material, suggestions, and actions through review queues and templates.

- Commits · [03af110](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/commit/03af110)
- Evidence · The commit records checks of local links and configuration, Obsidian views, templates, and inbox routing.

## 2026-12-02 · Make review a recurring workflow

Inbox triage, cross-note retrieval, and weekly review needed a repeatable workflow that preserved source notes and prevented stale suggestions from being applied. Packet creation, preview, and selective apply checked source versions, quotes, and preview tokens before writing approved actions to the review queue.

- Commits · [0955794](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/commit/0955794)
- Evidence · 11 CLI tests and live Obsidian queue entry/exit checks passed. Long-term time savings remained unmeasured.

## 2026-12-02 · Extend the review gate to closeout and team handoff

Personal closeout and team handoff needed to distinguish confirmed completion, unverified commitments, and outstanding actions, while local model calls constrained source exposure. The existing review gate was reused for both workflows, with optional loopback Ollama drafting and a synthetic team example.

- Commits · [1fb7b3d](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/commit/1fb7b3d)
- Evidence · 17 tests, live Obsidian evidence links and queue, and a loopback mock server were verified. Live Ollama inference and team adoption had yet to be evaluated.

## 2026-12-04 · Provide a complete English selective-review example

English-language users needed to reproduce the workflow independently from source material to action. An English README, fictional notes, and a prepared proposal document demonstrated packet creation, preview, and selective apply by ID.

- Commits · [5e08f48](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/commit/5e08f48)
- Evidence · The commit records 17 existing tests and verification of the English packet, preview, and selective apply example.

## 2026-12-05 · Clarify the path from model proposals to human follow-up

The review entry points worked, but readers needed to trace source validation, model output, human approval, and final writeback. Bilingual end-to-end diagrams identified packet creation, preview, selective apply, revalidation, and the Obsidian follow-up queue.

- Commits · [8589b17](https://github.com/KAMCHIU-LAB/obsidian-ai-workflow/commit/8589b17)
- Evidence · The commit records local Mermaid rendering and checks of README links and the staged diff.

## 2026-12-21 · Maintain a continuing engineering record

Engineering decisions were distributed across commits and documentation, making problems, constraints, and evolution difficult to trace chronologically. This update adds bilingual engineering records, original commit references, and evidence pointers for continuing maintenance in future releases.

- Evidence · This documentation update checks historical commits, both README entries, and relative links in the records.
