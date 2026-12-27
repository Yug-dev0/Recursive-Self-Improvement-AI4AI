<p align="center">
  <img src="assets/banner.png" width="100%" alt="Awesome RSI → AI4AI: Recursive Self-Improvement & AI for AI Research Database">
</p>

<h1 align="center">Awesome RSI → AI4AI</h1>

<p align="center">
  <a href="https://awesome.re"><img src="https://awesome.re/badge.svg" alt="Awesome"></a>
  <img src="https://img.shields.io/badge/papers-{{TOTAL}}-1F3A5F" alt="Papers">
  <img src="https://img.shields.io/badge/verified-{{VERIFIED}}%20arXiv%2FOpenAlex%20%7C%20{{MANUAL}}%20manual-2A9D8F" alt="Verification">
  <img src="https://img.shields.io/badge/updated-{{UPDATED}}-2A9D8F" alt="Last update">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-CC0--1.0-lightgrey" alt="License: CC0-1.0"></a>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-E76F51" alt="PRs welcome"></a>
</p>

<p align="center">
  Maintained by <a href="https://github.com/Yug-dev0"><strong>Yug Patel</strong></a> · <a href="mailto:yug.dev04@gmail.com">yug.dev04@gmail.com</a> · <a href="https://github.com/Yug-dev0">@Yug-dev0</a>
</p>

---

A curated, tagged, and machine-verified literature database on **Recursive Self-Improvement (RSI)** and **AI for AI (AI4AI)**: AI systems whose improvements feed back into their own ability to improve, and AI systems that perform the research and engineering that builds the next generation of AI. Self-evolving agents and self-improving models are included when their loop is recursive, or when they serve as the canonical baseline against which a recursive loop is compared.

This list accompanies the survey *From Recursive Self-Improvement to AI for AI: A Survey and Perspective on Verification-Bounded Self-Evolving AI* (preprint coming soon).

## Scope

Every entry in [`data/papers.yaml`](data/papers.yaml) falls into one of three core roles (plus canonical baselines):

- **RSI (`core-rsi`)**: Builds or analyzes a loop in which the improved artifact becomes part of what does the improving—e.g., a trained model generating the next round's training signal, or an agent editing the code that edits it. Theory and limits of such loops also count.
- **AI4AI (`core-ai4ai`)**: Uses AI to produce or improve what AI is built, trained, or evaluated with—ML engineering, objectives and optimizers, architectures, kernels, training data and environments, alignment/evaluation research, and AI scientists working on ML.
- **Support (`support`)**: Measures, forecasts, governs, or surveys RSI and AI4AI.

A focused **Background and Adjacent Precursors** section keeps canonical baselines whose improvement procedure stays fixed (such as self-refinement and prompt/memory optimization) and adjacent training precursors. Generic LLM or agent surveys, AI for the natural sciences, and domain applications are out of scope. Entries removed during the September 2026 re-scoping and duplicate merges are documented in [`data/excluded.yaml`](data/excluded.yaml).

## Visual Overview

<p align="center">
  <img src="assets/overview.png" width="94%" alt="One improvement loop (P → V → U) and three routes from RSI to AI4AI: weights, agent code, and the AI research pipeline">
  <br>
  <sub><b>Figure 1:</b> Anatomy of an improvement loop (Proposer <code>P</code> → Verifier <code>V</code> → Update rule <code>U</code>) and the three routes by which AI improves AI.</sub>
</p>

<p align="center">
  <img src="assets/timeline.png" width="94%" alt="Milestones from 1966 to 2026 across recursive training, self-modifying agents, AI R&D automation, and foundations">
  <br>
  <sub><b>Figure 2:</b> Key milestones from 1966 to 2026 across recursive training, self-modifying agents, AI R&D automation, and classical foundations.</sub>
</p>

<p align="center">
  <img src="assets/distribution.png" width="94%" alt="Dataset breakdown across the 9 taxonomy sections, publication years, and editorial scopes">
  <br>
  <sub><b>Figure 3:</b> Breakdown of all {{TOTAL}} curated entries across taxonomy sections, release years, and editorial scope.</sub>
</p>

## How the List Is Organized

We describe every system as an improvement loop: a **proposer (`P`)** suggests a candidate change to some artifact, a **verifier (`V`)** decides whether the change is an improvement, and an **update rule (`U`)** keeps, rejects, or revises it. Sections follow the three routes by which AI improves AI:

1. **Weights**: the model trains on a signal it generates.
2. **Agent code**: the system rewrites its own improver.
3. **The AI research pipeline**: AI improves the artifacts from which the next model is built.

These are followed by **Closing the Loop** (where the routes meet), **Measuring RSI and AI4AI**, **Safety, Governance, and Forecasting**, and **Background and Adjacent Precursors**. Entries carry these tags once coded (a missing tag means not yet coded):

| Tag | Values |
|---|---|
| What improves (locus) | `Output` `Context/Memory` `Weights` `Scaffold/Code` `ML artifact` `Research pipeline` |
| What decides (signal) | `Self-judgment` `Model judge / RM` `Execution / tests` `Ground truth / rules` `Human` `Benchmark score` `Mixed` |
| 🔁 | Recursive: the change feeds back into the system's own ability to improve |
| 🆕 | First released in July 2026 or later |

Within each subsection, entries are sorted from newest to oldest. Each work appears once; a companion blog post or report section is kept only when cited separately (marked `Companion to <key>`).

<details>
<summary><b>Repository Pipeline & Quick Start</b> — search, analyze, export, verify, audit, and regenerate documentation locally</summary>

This repository separates structured data ([`data/`](data/)) from generated outputs ([`README.md`](README.md) and [`rsi-ai4ai.bib`](rsi-ai4ai.bib)) via [`scripts/`](scripts/) and validates everything with [`tests/`](tests/):

```bash
pip install -e ".[dev]"                # installs PyYAML + pytest + ruff
python3 scripts/verify.py              # verify entries against arXiv / OpenAlex (use --key <key> for one entry)
python3 scripts/build_readme.py        # validate schema & closure invariants, then regenerate README.md
python3 scripts/export_bib.py          # export all entries to rsi-ai4ai.bib (--check verifies sync)
python3 scripts/normalize.py --dry-run # preview title/key normalization and duplicate merges
python3 scripts/agreement.py score     # compute inter-coder closure agreement (Cohen's kappa)
python3 scripts/stats.py --format markdown  # summarize sections, scopes, closure tags, code links, and audit levels
python3 scripts/query.py --scope core-rsi --keyword "Darwin"  # search & filter corpus (table/json/markdown/keys/bib)
python3 scripts/export_data.py --format jsonl --out papers.jsonl  # export enriched dataset (json/jsonl/csv/ris)
python3 scripts/audit.py               # cross-validate papers, evidence audit, excluded archive, cache, and BibTeX
make check                             # run pytest, audit.py, README --check, and BibTeX --check
```

| Path | Purpose |
|---|---|
| [`data/papers.yaml`](data/papers.yaml) | Canonical YAML database of all {{TOTAL}} entries |
| [`data/taxonomy.yaml`](data/taxonomy.yaml) | 9-part section hierarchy and subgroup definitions |
| [`data/verification.json`](data/verification.json) | Cached arXiv / OpenAlex verification metadata |
| [`data/evidence_audit.yaml`](data/evidence_audit.yaml) | Verbatim PDF quote audit (levels `E0`–`E3`) for key systems |
| [`data/excluded.yaml`](data/excluded.yaml) | Archive of out-of-scope and merged duplicate entries |
| [`data/agreement/`](data/agreement/) | Stratified 60-item inter-coder agreement sample and adjudication log |
| [`scripts/`](scripts/) | Python CLI pipeline for verification, search, analytics, exports, auditing, and rendering |
| [`tests/`](tests/) | Unit and live integration test suite (`pytest` / `unittest`) |

</details>
