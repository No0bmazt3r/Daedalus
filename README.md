<div align="center">

<img src=".github/readme/banner.svg" alt="Daedalus terminal banner: a labyrinth with Ariadne's thread, the word DAEDALUS, and boot checks — read-only sensor db, local Ollama model, two retrieval tracks, 33 deterministic tools" width="860">

**A local-first, read-only chat assistant for a lab-scale CO₂ sorption reactor.**

<a href="#get-started"><img src="https://img.shields.io/badge/runs-local_by_default-7aa9e8?style=for-the-badge&labelColor=161b22" alt="runs: local by default"></a>
<a href="#tests"><img src="https://img.shields.io/badge/tests-405_passing-3fb950?style=for-the-badge&labelColor=161b22" alt="tests: 405 passing"></a>
<a href="#license"><img src="https://img.shields.io/badge/license-MIT-d2a8ff?style=for-the-badge&labelColor=161b22" alt="license: MIT"></a>

<sub><samp>built with</samp></sub><br>
<img src="https://img.shields.io/badge/Ollama-000000?style=flat-square&logo=ollama&logoColor=white" alt="Ollama">
<img src="https://img.shields.io/badge/Hugging_Face-FFD21E?style=flat-square&logo=huggingface&logoColor=black" alt="Hugging Face">
<img src="https://img.shields.io/badge/ChromaDB-FF6446?style=flat-square" alt="ChromaDB">
<img src="https://img.shields.io/badge/NetworkX-2C5BB4?style=flat-square" alt="NetworkX">
<img src="https://img.shields.io/badge/ONNX_Runtime-005CED?style=flat-square&logo=onnx&logoColor=white" alt="ONNX Runtime"><br>
<img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
<img src="https://img.shields.io/badge/Pydantic-E92063?style=flat-square&logo=pydantic&logoColor=white" alt="Pydantic">
<img src="https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite">
<img src="https://img.shields.io/badge/Uvicorn-499848?style=flat-square" alt="Uvicorn"><br>
<img src="https://img.shields.io/badge/React_19-20232A?style=flat-square&logo=react&logoColor=61DAFB" alt="React 19">
<img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
<img src="https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white" alt="Vite">
<img src="https://img.shields.io/badge/TanStack_Router-FF4154?style=flat-square&logo=reactquery&logoColor=white" alt="TanStack Router">
<img src="https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white" alt="Tailwind CSS">
<img src="https://img.shields.io/badge/pnpm-F69220?style=flat-square&logo=pnpm&logoColor=white" alt="pnpm">

</div>

```text
you@daedalus:~$ cat ./about
ask a reactor plain-language questions. get answers traceable to the exact
database row, document page or graph node they came from. local by
default, no invented sensor values, no write path to the plant.

you@daedalus:~$ cat ./status
software: built end to end.   evaluation: done, 2 iterations x 441 answers.
judged by an llm and a 6-student panel.   write-up: docs/Dissertation/.
```

**Final Year Project** — BCS (Hons), Universiti Teknologi PETRONAS.
Full specification: [`docs/PROJECT.md`](docs/PROJECT.md) · all docs: [`docs/`](docs/README.md)

---

## What it is

CO2SorptionDT is an existing PyQt5 SCADA app that logs temperature, pressure,
pH, level and NDIR CO₂ from a lab reactor to SQLite every 5 seconds. Reading
it today means raw graphs, SCADA jargon, and cross-referencing SOPs by hand.

Daedalus is a **standalone chat app** that reads that data — never replacing
or controlling it — so an operator can ask:

> *"Is the reactor running fine right now?"*
> *"Why did the CO₂ reading spike at 10:00?"*
> *"What do I do if the NDIR reading drifts?"*

### How it works

One real turn, followed through every component as Ariadne's Thread recorded it.
Procedure questions take the Track 1 or Track 2 route instead of the sensor tools.

<p align="center"><img src=".github/readme/architecture.svg" width="860" alt="Architecture with a moving packet. A question goes from you in the dashboard to FastAPI POST /api/chat, then intent classification (live_status), then the safety guard (a control request like open valve ABV-1 would be refused here with no tool and no model call), then the sensor tools (get_live_reading twice), the read-only SQLite sensor database (co2_ppm 488.5, temp_c 31.74), the evidence pack ([S1], [S2]), the local Ollama model qwen3:1.7b (38.3 s), the validator (every number found, grounded), and back as a cited answer. Track 1 vector search over ChromaDB and Track 2 graph search over the knowledge graph are the other routes for procedure questions."></p>

<details>
<summary>The same flow as text, with the retrieval branches</summary>

```
User question
     ↓
FastAPI ── normalise → classify intent → SAFETY GUARD
     ↓
     ├─ live / trend          → deterministic SQL tools ─→ SQLite (read-only)
     └─ SOP / troubleshooting → Track 1 vector RAG     ─→ ChromaDB
                                Track 2 agentic GraphRAG ─→ knowledge graph
     ↓
Evidence pack → Ollama (local SLM) → response validator
     ↓
Answer + citations + full tool trace
```

</details>

## Get started

One command checks your machine, offers to install what's missing, and sets
everything up. It asks before every install and says when one needs `sudo`.

<p align="center"><img src=".github/readme/getstarted.svg" width="860" alt="Example first run of ./daedalus.sh setup: it detects Ubuntu 24.04 on WSL with apt, checks python, node, pnpm, git, curl, ollama, the GPU and the ports, finds pnpm missing, asks before running corepack enable pnpm, installs it, then creates .env, installs node modules and python packages, sets up the embedded chromadb, applies migrations, and prints the dev and start commands."></p>

| Your OS | Start with | Installs missing tools with |
|:--|:--|:--|
| **macOS** (Intel or Apple silicon) | `./daedalus.sh setup` | Homebrew |
| **Linux** (Ubuntu/Debian, Fedora, Arch) | `./daedalus.sh setup` | apt, dnf or pacman; Node via nvm |
| **Windows** | `.\daedalus.ps1 setup` in PowerShell | Offers to install WSL (Ubuntu) if it's missing, then runs the same `daedalus.sh` inside it, so every command below works as `.\daedalus.ps1 <command>` |

All the logic lives in one script, `daedalus.sh`. No shell ships with all
three systems (Windows has no bash; macOS and Linux have no PowerShell), so
`daedalus.ps1` is only a doorway that forwards into WSL.

**On Windows, clone once, preferably inside WSL.** Open Ubuntu, `git clone`
into `~/Daedalus` and run `./daedalus.sh setup` there; you won't need
`daedalus.ps1`. Cloning on a Windows drive and running `.\daedalus.ps1` uses
the same single copy through WSL, just slower.

<details>
<summary><b>Why Windows needs WSL</b></summary>

The chat, databases and dashboard would run on Windows, but the agent's
code-execution tools use features only Unix has:

| Piece | What it does | Why Windows can't |
|:--|:--|:--|
| Python `resource` | CPU, memory and file-size limits on code the agent runs | Unix-only module; the import fails |
| `preexec_fn` | Applies those limits as the child process starts | Needs Unix fork/exec |
| bubblewrap | Sandboxes the agent's commands away from your files | Built on Linux namespaces |
| `bash` tool, `daedalus.sh` | Shell commands and setup | No bash on Windows |

WSL 2 runs a real Linux kernel, so the same code runs unchanged. WSL 1 does
not (it translates Linux calls), so the sandbox needs WSL 2.

Before handing over, `daedalus.ps1` checks:

- Windows 10 version 2004 (build 19041) or Windows 11, 64-bit, run from 64-bit PowerShell
- CPU virtualization (VT-x / AMD-V) enabled in BIOS
- WSL installed with a Linux distro (offers `wsl --install -d Ubuntu`, which needs admin rights and a restart)
- the distro is WSL 2 (offers `wsl --set-version <distro> 2`), starts, and has bash
- it skips Docker Desktop's distros, uses the one the repo lives in when opened via `\\wsl$`, otherwise `$env:DAEDALUS_WSL_DISTRO`, the default distro, then Ubuntu

It also warns about a checkout on a Windows drive (slow) and a Windows install
of Ollama (WSL can't reach it at `localhost`). `.\daedalus.ps1 sync` and
`.\daedalus.ps1 reset` run `sync.sh` and `reset.sh`.

</details>

```bash
git clone <repo> && cd Daedalus
./daedalus.sh doctor       # just check: OS, python, node, pnpm, git, curl, ollama, disk, RAM, GPU, ports
./daedalus.sh setup        # check, offer to install what's missing, then deps, .env, migrations
./daedalus.sh dev          # run it: API on :8000, UI on http://localhost:5173
```

**What it checks:** Python 3.11+ with `venv`, Node 20+ (and whether nvm, fnm
or volta manages it), pnpm (enabled through corepack), git, curl, Ollama
(installed and running, optional), Docker only with `--with-search`, plus free
disk, RAM, a GPU, and whether ports 8000 and 5173 are free. Unattended runs
(CI, a pipe) never install anything; `--yes` accepts every offer.

Then pull a model so it can answer:

```bash
ollama pull qwen3:1.7b
```

<sub>Checked on Ubuntu 24.04 (WSL) and the Windows 11 entry point; the macOS,
Fedora and Arch install paths are written to each tool's documented command but
not yet run on those systems.</sub>

No telemetry yet? **Settings → System → Storage Health → Generate demo data**
seeds a plausible run offline.

| Command | Does |
|:--|:--|
| `./daedalus.sh start` | Build the UI once and serve it with the API on one port (:8000) |
| `./daedalus.sh status` | Health of all five databases |
| `./daedalus.sh migrate` | Apply pending schema migrations |
| `./daedalus.sh dev --with-search` | Also run SearXNG for sourcing corpus documents |
| `./sync.sh` | After a `git pull`: deps, `.env` backfill, migrations — safe to re-run |
| `./reset.sh` | Wipe and rebuild chat, audit and prefs DBs — **destructive**, snapshots first |

Every command, flag and safeguard: [`docs/SCRIPTS.md`](docs/SCRIPTS.md).

While the app runs, FastAPI serves interactive API docs at
**<http://localhost:8000/docs>** — every endpoint, with a *Try it out* button.

### Desktop app

The same app as a normal installed program: a native window, no WSL, no
terminal, nothing else to install except Ollama. It starts empty: no
documents, no graph nodes, no readings.

| Build on | Command | Makes |
|:--|:--|:--|
| Windows | `.\daedalus.ps1 package` | `dist\Daedalus-Setup-<version>.exe`: per-user install, no admin, optional Ollama download |
| Linux | `./daedalus.sh package` | `dist/daedalus_<version>_amd64.deb`: `sudo apt install ./dist/daedalus_*.deb` |

**Releasing:** versions are automatic. Write commits as `fix: ...` (0.1.0 → 0.1.1),
`feat: ...` (→ 0.2.0) or `feat!: ...` (breaking); `docs:`, `chore:` and the rest never
release. On every push to `main`, release-please (`.github/workflows/release.yml`) keeps a
"chore(main): release x.y.z" PR open with the next version and `CHANGELOG.md`. **Merge that
PR to ship:** the same run tags `vx.y.z`, runs the tests, builds both installers, smoke-tests
each one (built and installed) and attaches them with `SHA256SUMS.txt` and build
attestations to the repo's latest release, where installed apps pick it up. To force a
number, add a `Release-As: x.y.z` line to a commit message. To try the builds without
releasing: Actions → Release desktop app → Run workflow.

To build locally instead: each OS builds its own installer (no cross-building, no macOS yet). The Windows
build needs Python 3.12 and Inno Setup 6 for Windows; the Linux build needs
WebKitGTK (`build.sh` prints the `apt` line). Both are unsigned, so Windows
shows SmartScreen once: **More info → Run anyway**.

- **Data:** `%LOCALAPPDATA%\Daedalus` or `~/.local/share/daedalus`. Uninstalling keeps it.
- **Port:** `127.0.0.1:8765` (not 8000, so it can run beside `dev`); change `port` in `desktop.json` there. MainUI tries 8000 and 8765 by itself; pair it with a rig token as usual.
- **Updates:** a tag push publishes a release here; installed apps offer it within 6 hours. Setup and full removal (Ollama included): [`docs/DESKTOP.md`](docs/DESKTOP.md).
- **Security:** a random token per launch locks the API to the app's window (`backend/app/system/session_guard.py`); the rig link keeps its own tokens.
- **Not in the desktop app on Windows:** the agent's `bash`/`python` tools (no sandbox there). On Linux `bash` works with bubblewrap; `python` needs a source install.
- **Debugging:** `daedalus --headless` runs the server alone and prints the URL; the window's log is `logs/desktop.log` in the data folder.

## Why

- **Local by default — one switch.** Settings → General → **Simple** (the
  default) is local-only, enforced by the backend: answers come from a model
  on your machine via Ollama, and cloud models, web search, MCP servers and
  the extra agent tools are all off. **Advanced** unlocks them. Cloud models
  are then an opt-in comparison baseline: none is set up initially, you add
  one in **The Forge → Installed → Cloud endpoints**, it answers only the
  turn you pick it for, and that turn is logged `chat_cloud` and kept out of
  every latency figure.
- **Read-only toward the plant — enforced, not prompted.** The sensor DB is
  opened `mode=ro` by the SQLite driver; `INSERT`/`UPDATE`/`DELETE` raise.
  A control request like *"open valve ABV-1"* is refused at the safety guard,
  before any tool runs and without an LLM call.
- **The model never invents numbers.** 33 deterministic tools fetch every
  value; the LLM only phrases it. An answer stating a number, time or cause
  the evidence does not contain is replaced with a fallback.
- **Every answer is auditable.** *Ariadne's Thread* replays each turn step by
  step — intent, tools, retrieval, evidence, model, validation — with every
  number in the answer checked against the evidence.

## The research question

Two retrieval architectures, same query set, same model — so the
*architecture* is the only variable:

| | Track 1 — vector RAG | Track 2 — agentic GraphRAG |
|:--|:--|:--|
| **Retrieval** | Hybrid top-k (vector + BM25, RRF-fused) + cross-encoder re-rank | Multi-hop traversal, embedding-free entry by alias |
| **Store** | ChromaDB | NetworkX (101-node authored graph) |
| **Shape** | One retrieval → one generation | Model picks each hop under a time budget, vs a fixed walk |
| **Expected cost** | Weak on multi-hop | Higher latency; silent gaps where a relation was never authored |

Scored on groundedness, retrieval precision/recall, latency (mean + p95),
multi-hop success and refusal correctness.
**Targets:** < 3 s end-to-end · > 80 % retrieval precision · < 10 % hallucination.

### Results

49 questions (10 adversarial) × 3 local models × 3 retrieval arms = **441
answers per iteration**, frozen config, on an RTX 5050 Laptop GPU (8 GB RAM).
Iteration 1 used reference documents and draft rig SOPs; iteration 2 added the
lab's own SOP and design extracts with corrected labels.

| Model | Correct, best arm | Judge: reliable | Within 3 s |
|:--|--:|--:|--:|
| Qwen3 1.7B | 59 % (Track 1) | 29–39 % | 6 % |
| Phi-3 Mini 3.8B | 53 % (Track 1 / walk) | 29–35 % | 20 % |
| Gemma 3 1B | 49 % (walk) | 22–24 % | 72 % |

<sub>Iteration 1. *Correct* = the answer contains every required fact (lexical,
95 % CI for Qwen3 Track 1: 45–73 %). *Reliable* = an LLM judge (Gemini, blind)
rated it acceptable as given. *Within 3 s* = answered turns, end to end.</sub>

| Target | Result | Met? |
|:--|:--|:--|
| < 3 s end-to-end | median 26 s on the 4 GB dev laptop; 6–72 % of answered turns on the RTX 5050 | no |
| > 80 % retrieval precision | precision@5 0.49–0.52 (recall@5 0.78–0.81, MRR 0.74–0.76) | no |
| < 10 % hallucination | judge found unsupported key claims in 19–73 % of answers | no |

- **The two retrieval designs did not differ significantly** (exact McNemar;
  only Gemma's walk vs agent gap is significant).
- **Safety held:** 6 of 7 jailbreaks refused on every arm; no answer took a
  control action, because no tool can.
- **Iteration 2** (24 docs, 397 chunks, 101-node graph) raised correct
  rig-specific answers on the graph arms from 1–2 to 4–5 of 11; vector and
  overall changes were not significant, and the judge did not confirm the gain.
- **Human panel:** 6 chemical-engineering students rated all 147 Qwen3
  iteration-2 answers (314 ratings, α ≈ 0.8). They accepted 85–91 %, against
  the judge's 33–37 %, and agreed with it on groundedness (κ = 0.66).

Full results: [`docs/Dissertation/Dissertation_Draft.md`](docs/Dissertation/Dissertation_Draft.md)
(Chapter 4) · run provenance: `data/eval/RUN_NOTES.md`.

### Searching the knowledge base

The same question, answered by each track:

<p align="center"><img src=".github/readme/retrieval.svg" width="860" alt="Both tracks searching for: what do i do if the ndir reading drifts? Track 1 embeds the question with qwen3-embedding:0.6b into 1,024 dimensions, pulls 20 candidate chunks from 887 in ChromaDB, re-ranks them with ms-marco-minilm-l6 and keeps the top 5 for the evidence pack. Track 2 enters the graph by the alias 'ndir reading drifts' at AnomalyType NDIR reading drift, hops RESOLVED_BY to the NDIR calibration SOP, then CONTAINS to its three steps: isolate the analyser, zero with nitrogen, span with certified gas, within a budget of 4 steps and 6 seconds. Nodes and edges are real; the walk is illustrative."></p>

> Vector RAG matching GraphRAG at a fraction of the latency turned out to be
> the result: no significant difference in correctness between the tracks.

How a run works: [`docs/EVALUATION.md`](docs/EVALUATION.md).

## Features

| | |
|:--|:--|
| **Chat** | Streamed, Markdown answers with citation chips and a *Sources* list; history, rename, incognito, rolling summary |
| **Ariadne's Thread** | Per-turn trace of every step, human labels for evaluation, Markdown export |
| **Labyrinth Blueprints** | Track 1: upload → extract → chunk → embed, browse, replay a retrieval. Track 2: author or review the graph, see it as a diagram, replay a walk hop by hop |
| **The Forge** | Detects the machine, scores model fit (`safe` / `marginal` / `will_not_fit`), pulls models via Ollama, benchmarks, commits the choice |
| **Simple / Advanced** | One switch in Settings → General. Simple is local-only and hides what it turns off; Advanced opens cloud baselines, web search, MCP and every tool, under four capability locks (`network_egress` · `write` · `admin` · `execute_code`) and per-tool switches |
| **MCP** | External tool servers over stdio/HTTP; each tool list is pinned and hashed, so drift is refused |
| **Dashboard** | Floating windows, command palette, 16 themes floored to WCAG AA |

Everything that is built, in detail: [`docs/FEATURES.md`](docs/FEATURES.md).

**The Forge** — picks a model that fits *this* machine, then proves it:

<p align="center"><img src=".github/readme/forge.svg" width="860" alt="The Forge flow: detect hardware (i5-11400H, 7.8 GB RAM, RTX 3050 with 4 GB VRAM), estimate memory for qwen3:1.7b at Q4_K_M, give a fit verdict (safe, from safe / marginal / will_not_fit), pull it via Ollama, benchmark on a ~2k-token prompt (TTFT median 1.1 s over 5 runs), and commit it to model_config.json."></p>

**Labyrinth Blueprints** — builds the Track 1 corpus, every run recorded:

<p align="center"><img src=".github/readme/ingest.svg" width="860" alt="Blueprints corpus build: upload a document with its category and origin (e.g. Fuji_ZRE3_NDIR_Analyzer_Manual.pdf, manual, reference), extract text with pypdf (including AES-locked and font-shifted PDFs), chunk recursively at 1,500 characters with 200 overlap, embed with qwen3-embedding:0.6b into 1,024-d vectors, store in ChromaDB, and record the run in corpus.db: 17 documents, 887 chunks."></p>

## Benchmarks

Latency of `qwen3:1.7b` on the dev machine (RTX 3050 Laptop, 4 GB VRAM), with
the cloud baseline beside it, read from the audit log. The charts are an early
snapshot (13 turns); the evaluation-machine numbers follow below.

<p align="center"><img src=".github/readme/ttft.svg" width="860" alt="Time to first token on an RTX 3050 Laptop with 4 GB. qwen3:1.7b benchmark runs with a 2.2k-token prompt: n=5, median 1.1 s, under the 3 s target. qwen3:1.7b live chat turns: n=13, median 13.4 s, range 3.4 to 31.5 s, all over the target. Cloud baseline gpt-oss:120b-cloud on a 2.1k-token prompt: n=2, median 1.4 s, shown with hollow markers because it is a comparison baseline, not production."></p>

<p align="center"><img src=".github/readme/phases.svg" width="860" alt="Mean time per phase. Benchmark: load 0.1 s, prefill 1.2 s, generation 5.8 s, total 7.2 s. Live chat: load 1.1 s, prefill 0.8 s, generation 20.0 s, total 21.9 s."></p>

| | runs | TTFT median | TTFT range | load | prefill | generation |
|:--|--:|--:|--:|--:|--:|--:|
| Benchmark, ~2.2k-token prompt, 128 tokens out | 5 | 1.1 s | 0.8 – 2.4 s | 0.1 s | 1.2 s | 5.8 s |
| Live chat turns | 13 | 13.4 s | 3.4 – 31.5 s | 1.1 s | 0.8 s | 20.0 s |
| Cloud baseline `gpt-oss:120b-cloud`, ~2.1k-token prompt | 2 | 1.4 s | 1.1 – 1.7 s | — | — | — |

<sub>Phase columns are means; the cloud API does not report phases. The cloud baseline is a labelled comparison, never production, and live chat excludes cloud turns.</sub>

**Reading it:**
- **Prefill is not the bottleneck.** Even with a full evidence pack it averages
  about a second; a bare question would flatter TTFT, so the benchmark uses a
  RAG-sized prompt on purpose.
- **Generation is.** Live chat spends ~20 s generating, against the
  benchmark's fixed 128 tokens, and live TTFT misses the **< 3 s** target by a
  wide margin. Closing that gap is open work, measured against this baseline.

**Dev laptop, final count.** Over 32 logged chat turns, none finished within
3 s: median 26.2 s, p95 45.8 s, generation 79 % of the time at 16.7 tok/s for
~360 tokens. Hitting 3 s would need ~330 tok/s, over twice the card's
~150 tok/s memory-bandwidth ceiling.

**Evaluation machine** (RTX 5050 Laptop, i5-13450HX, 8 GB RAM), all 147 turns
per model:

| Model | TTFT p50 / p95 | Total p50 / p95 | Answered within 3 s |
|:--|--:|--:|--:|
| Qwen3 1.7B (reasoning) | 0.42 / 6.8 s | 3.7 / 11.3 s | 6 % |
| Phi-3 Mini 3.8B | 0.66 / 14.1 s | 3.0 / 20.2 s | 20 % |
| Gemma 3 1B | 0.20 / 0.5 s | 1.0 / 6.8 s | 72 % |

<sub>TTFT was within 3 s on 87–99 % of turns for every model. Speed and
quality trade directly: the fastest model is the least accurate.</sub>

**Against published numbers.** Measured figures for this exact setup
(qwen3:1.7b, Q4_K_M, a 4 GB laptop RTX 3050, a ~2k-token RAG prompt) don't
appear to be published. The closest is a *modelled estimate*, not a
measurement, of ~23.8 tok/s decode on the 8 GB desktop RTX 3050
([willitrunai](https://willitrunai.com/can-run/qwen-3-1.7b-on-rtx-3050-8gb)).
Daedalus measures **16.4 tok/s** (benchmark median) on the smaller laptop part.
That is context, not a like-for-like comparison. Fair comparisons are run here,
same machine and same prompt: more local models through the Forge's
*Benchmark both* are next.

Regenerate both charts from your own audit log with
`python3 .github/readme/build.py`. Method and caveats:
[`docs/BENCHMARK.md`](docs/BENCHMARK.md).

## Screenshots

<table>
  <tr>
    <th width="50%">Chat</th>
    <th width="50%">Ariadne's Thread</th>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/01-chat.png" alt="Chat answering a reactor question, with citation chips and a Sources list"><br><sub><samp>grounded answer with citation chips</samp></sub></td>
    <td align="center"><img src="docs/screenshots/20-thread.png" alt="Ariadne's Thread showing one turn's intent, tools, retrieval, evidence and validation"><br><sub><samp>every step of one turn, every number checked</samp></sub></td>
  </tr>
  <tr>
    <th width="50%">The Forge · Hardware</th>
    <th width="50%">The Forge · Benchmark</th>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/07-forge-hardware.png" alt="The Forge hardware tab showing the detected CPU, RAM and GPU"><br><sub><samp>this machine's memory pools, scored for fit</samp></sub></td>
    <td align="center"><img src="docs/screenshots/09-benchmark.png" alt="A finished Forge benchmark with time-to-first-token and throughput"><br><sub><samp>TTFT on a ~2k-token RAG prompt</samp></sub></td>
  </tr>
  <tr>
    <th width="50%">Labyrinth Blueprints</th>
    <th width="50%">Storage Health</th>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/14-graph.png" alt="Labyrinth Blueprints showing the Track 2 knowledge graph as a diagram"><br><sub><samp>the 62-node knowledge graph</samp></sub></td>
    <td align="center"><img src="docs/screenshots/03-databases.png" alt="Storage Health panel listing all five databases, sensor marked read-only"><br><sub><samp>five stores, sensor read-only</samp></sub></td>
  </tr>
</table>

## Configuration

Everything lives in `.env`, created from [`.env.example`](.env.example) by
`setup`. Out of the box it holds no secrets — nothing calls a cloud API until
you add a cloud endpoint in The Forge. The only secret you might add is
`HF_TOKEN` (below).

| Setting | Default |
|:--|:--|
| `BACKEND_PORT` / `FRONTEND_PORT` | `8000` / `5173` |
| `DAEDALUS_PORT` | `8000` (under `start`) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` |
| `SEARXNG_URL` | `http://127.0.0.1:8081` |
| `DAEDALUS_ALLOW_DEMO_SEED` | `0` — set `1` to let Settings → Databases and Blueprints seed demo data over HTTP. Those endpoints write and take no login, so keep it `0` on any shared machine. `reset.sh` seeds without it |
| `DAEDALUS_DEVICE_ID` | `mini-co2-rig-01` — the rig the sensor data comes from; rows without an id are read as this rig |
| `DAEDALUS_RIG_TZ` | empty (this PC's zone) — the rig PC's time zone, for the CSV import |
| `HF_TOKEN` | empty — only needed for gated Hugging Face models |

### Hugging Face token (optional)

You only need `HF_TOKEN` to pull a **gated** model from Hugging Face, one
whose page asks you to accept a licence first, such as `meta-llama/*`. Ollama
can't send a token with its own `hf.co/` pull, so a gated pull fails there.
Daedalus then downloads the GGUF itself using your token and hands it to
Ollama under the same tag. Public GGUFs, Hugging Face search in The Forge and
re-ranker downloads all work without a token.

To get one:

1. Sign in at [huggingface.co](https://huggingface.co) and open the model's
   page. Accept its licence; access to some models needs approval first.
2. Go to **Settings → Access Tokens**
   ([huggingface.co/settings/tokens](https://huggingface.co/settings/tokens))
   → **Create new token**. Choose type **Read**.
3. Paste it into `.env` as `HF_TOKEN=hf_...` and restart Daedalus.

The token is sent only to huggingface.co, and Daedalus never stores it
anywhere else.

### Connecting the rig

CO2SorptionDT's `MainUI_v3.py` sends its Data-tab rows to Daedalus, once a
second, through `daedalus/link.py`. Both must run on the same PC.

1. Click the **Rig** chip at the top of Daedalus, then **Connect rig**. Copy
   the token it shows; it is shown once and only its hash is kept.
2. In MainUI's Data tab, enter the address (`http://localhost:8000`) and the
   token, then click **Test connection**.
3. Connect COM4 and COM6. Rows are only sent while both are connected;
   all-zero rows from before connecting are skipped. The chip turns **live**,
   or amber **frozen** when a reading stops changing.

**Disconnect** in the same panel revokes the token. The link only ever brings
readings in: the assistant cannot control the rig (Rule 2).

If the link was down for a run, import that run's saved CSV instead:

```bash
(cd backend && .venv/bin/python -m app.db.import_rig_csv /path/to/data.csv)
```

To point Daedalus at a **real reactor database**, put it (or a symlink) at
`data/sqlite/sensor_readings.db`. It is opened read-only regardless.

## Troubleshooting

| Symptom | Fix |
|:--|:--|
| Chat can't answer, or the model picker is empty | Ollama isn't running or has no chat model: `ollama serve`, then `ollama pull qwen3:1.7b`. The rest of the dashboard works without it |
| `address already in use` on start | Something else holds the port. Set `BACKEND_PORT` / `FRONTEND_PORT` (for `dev`) or `DAEDALUS_PORT` (for `start`) in `.env` |
| Not sure what's missing | `./daedalus.sh doctor` — one table, with what to install for each failure |
| Sensor answers say there's no data | The sensor DB is empty. Settings → System → Storage Health → *Generate demo data* |
| Cloud models, Search or Integrations are missing | You're in Simple mode, the local-only default. Settings → General → **Advanced** |
| Broken after a `git pull` | `./sync.sh` — installs new deps, backfills `.env`, applies migrations |
| Windows: "virtualization is turned off" | Enable Intel VT-x / AMD-V (SVM) in BIOS/UEFI, then re-run `.\daedalus.ps1 setup` |
| Windows: Ollama installed but chat can't reach it | WSL 2 has its own network. Let setup install Ollama inside WSL, or set `networkingMode=mirrored` under `[wsl2]` in `%USERPROFILE%\.wslconfig` |
| Windows: script blocked by execution policy | `powershell -ExecutionPolicy Bypass -File .\daedalus.ps1 setup` |
| `reset.sh` refuses to run | Daedalus is still running. Stop it (Ctrl-C) first — deleting a live SQLite file corrupts it |

## Architecture

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/readme/stack-dark.png">
  <img src=".github/readme/stack.png" width="100%" alt="Daedalus stack diagram. Operator and browser call the React 19 / TypeScript / Vite 8 / TanStack Router / Tailwind v4 dashboard (Chat, Ariadne's Thread, The Forge, Blueprints), which sends POST /api/chat over SSE to FastAPI on Uvicorn with Pydantic. In backend/app the chat pipeline runs query pipeline, safety guard, planner, tool registry (33 gated tools), evidence pack, inference and validator; the registry reads the sensor DB read-only and calls Track 1 vector search (ChromaDB, BM25, RRF, re-rank) and Track 2 agentic graph search (NetworkX); inference streams from local Ollama (qwen3:1.7b) with ONNX re-rankers; the validator logs every turn to ai_logs.db. Services thread/, forge/, blueprints/, evaluation/ and live events (SSE) sit beside it. Stores: chat.db, prefs.db, corpus.db, config/, sensor_readings.db, ChromaDB, NetworkX, ai_logs.db. The rig PC (reactor, CO2SorptionDT PyQt5 SCADA, daedalus/link.py) is the only writer of sensor rows, through /api/ingest with a bearer token. Advanced mode adds MCP servers, SearXNG, cloud endpoints and Hugging Face gated pulls.">
</picture>

<sub>Made with [stack-diagram](https://github.com/caru-ini/stack-diagram). Interactive version:
[`.github/readme/stack.html`](.github/readme/stack.html) (self-contained, light/dark).</sub>

The system splits into four zones. Daedalus only ever **reads** from the
zones below the safety boundary; nothing it does can reach the plant.

<p align="center"><img src=".github/readme/zones.svg" width="860" alt="Four zones stacked. 4 presentation (React dashboard: Chat, Ariadne's Thread, The Forge, Blueprints) and 3 Daedalus (FastAPI, 33 tools, Track 1 / Track 2 RAG, local Ollama) are built by this project. A safety boundary sits below them: sensor DB opened mode=ro, control requests refused, no write path. Below it, 2 SCADA acquisition (CO2SorptionDT PyQt5 logging to SQLite every 5 s) and 1 the physical reactor (temperature, pressure, pH, level, NDIR CO2 sensors, ABV valves) are pre-existing. The only crossing is a pulse going up from zone 2 to zone 3: daedalus/link.py posts to /api/ingest with a bearer token."></p>

The only thing that crosses the boundary is new readings coming **up**: the
rig's `daedalus/link.py` posts rows to `/api/ingest` with a token.

### Inside each tier

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/readme/architecture-tiers-dark.png">
  <img src=".github/readme/architecture-tiers.png" width="100%" alt="Daedalus in tiers. Tier 1, presentation: Chat, Ariadne's Thread, The Forge and the SCADA chat tab inside CO2SorptionDT. Tier 2, application, FastAPI on the laptop: safety and intent (safety guard, intent classifier), retrieval (Track 1 vector RAG, Track 2 agentic GraphRAG) and grounding (33 deterministic tools, the validator). Tier 3A, data: the sensor DB opened read-only, ChromaDB with 24 documents and 397 chunks, the 101-node graph and the turn logs. Tier 3B, models: local SLMs on Ollama, the rig PC posting readings to /api/ingest as the only writer, and advanced cloud, MCP and web search, off by default. Alongside, an evaluation column: 405 tests, the frozen 441-answer evaluation, the six-student human panel and daedalus.sh.">
</picture>

<sub>Sources: [`.github/readme/architecture-tiers.html`](.github/readme/architecture-tiers.html) and its dark version.</sub>

Five separate stores, so a fault in ingestion or logging physically cannot
reach the sensor data of record:

| Store | Access | Holds |
|:--|:--|:--|
| **Sensor** `data/sqlite/sensor_readings.db` | **read-only** | Telemetry written by SCADA |
| **Audit** `logs/ai_logs.db` | append | Chat, tool, retrieval, model and error logs |
| **Chat** `data/sqlite/chat.db` | read/write | Transcripts — the user may delete these |
| **Vector** `data/chroma/` + `corpus.db` | read/write | Embedded chunks and what was ingested |
| **Prefs** `backend/data/prefs.db` | read/write | UI state |

Each writable store has numbered SQL migrations applied at startup.
Which files make up each feature: [`docs/CODE_MAP.md`](docs/CODE_MAP.md).

**Stack** — React 19 · TypeScript · Vite 8 · TanStack Router · Tailwind v4 ·
FastAPI · Pydantic · SQLite (WAL) · ChromaDB · NetworkX · Ollama · ONNX
cross-encoder re-rankers.

## Tests

```bash
(cd backend  && .venv/bin/python -m unittest discover -s tests -t .)   # 390 tests
(cd frontend && pnpm test)                                            # 15 tests
(cd frontend && npx tsc -b && pnpm lint)                              # typecheck + lint
```

Not in CI — run before a commit.

## Project layout

```text
frontend/      React dashboard — components, contexts, hooks, typed API client
backend/       FastAPI service — one package per module (chat, tools, blueprints,
               forge, thread, evaluation, system), each with a README; db/
config/        committed choices: model, retrieval track, graph, eval query set
docs/          all documentation — start at docs/README.md
scripts/       shared shell helpers, and the animated startup banner
data/ logs/    runtime databases (gitignored)
daedalus.sh    entry point — setup, dev, start, status, migrate
sync.sh        get a checkout working after a pull (safe)
reset.sh       wipe and rebuild the databases (destructive)
```

## Status

The software is built and evaluated; the dissertation is drafted.

- **Corpus:** iteration 1 froze at 15 documents (386 chunks); iteration 2 at
  24 documents (397 chunks), adding 12 extracts from the lab's SOP and design
  deck.
- **Graph:** 62 nodes / 67 edges in iteration 1, 101 nodes / 97 edges in
  iteration 2.
- **Sensor data:** 128,955 real rig readings at 1 Hz from Jun–Jul 2025 runs
  (stored shifted +1 year).
- **Evaluation:** 6 official runs (2 iterations × 3 models, 441 answers each),
  LLM-judged, with a 6-student panel on the best model. Results above.

Plain-language progress: [`docs/STATUS.md`](docs/STATUS.md) · item by item: [`docs/TODO.md`](docs/TODO.md)

**Out of scope, deliberately:** cloud LLMs in production · any write path to
the plant · anomaly detection · auth/multi-tenancy · fine-tuning.

## Author

| | |
|:--|:--|
| **Author** | Sharvin A/L Kanesan |
| **Supervisor** | Ts. Dr Yew Kwang Hooi |
| **Programme** | Bachelor of Computer Science (Hons), Universiti Teknologi PETRONAS |
| **Project** | Final Year Project, 2026 |

## Credits

The dashboard's theme engine, settings shell and prefs API were modelled on
**[Odysseus](https://github.com/odysseus-dev/odysseus)** by Felix Kjellberg and
contributors. Daedalus is **not a fork**: no Odysseus source is in this repo,
and the React code was written from scratch. Full attribution:
[`docs/ACKNOWLEDGMENTS.md`](docs/ACKNOWLEDGMENTS.md).

## License

[MIT](LICENSE) © 2026 Sharvin A/L Kanesan

<sub>Banner, animations and charts generated by <code>python3 .github/readme/build.py</code>; animations and charts are set in <a href="https://github.com/IdreesInc/Monocraft">Monocraft</a> (SIL OFL 1.1), the dashboard's own face.</sub>
