# SS4 Studios — Aether-Forge Meta-Engine

> **Architect:** Saksham Singla  
> **Studio:** SS4 Studios  
> **Version:** 1.0.0  
> **Platform:** Windows 10/11 · Microsoft Store (MSIX)  
> **Local-first AI** — no cloud required, powered by [Ollama](https://ollama.ai)

---

## Overview

**Aether-Forge Meta-Engine** is a next-generation, AI-augmented creative and development platform built for Windows. It runs entirely on-device using a local Large Language Model (LLM) via Ollama, delivering privacy-first, latency-free intelligence with zero subscription fees.

The engine exposes five deeply integrated modules through a single native-window desktop application (Python + Eel + WebView2):

| # | Module | Purpose |
|---|--------|---------|
| 1 | **Master Swarm Orchestrator** | Decomposes high-level goals into sub-tasks, spawns AI clone agents, and coordinates their lifecycle. |
| 2 | **Automated Fitness & Evaluation Loop** | Continuously benchmarks agent outputs; scores 0–1 on syntax, logic, and format correctness. |
| 3 | **Prompt Evolution & Mutation Engine** | Rewrites failing agent prompts via LLM, evolving them across iterations until fitness passes threshold. |
| 4 | **Omniverse Knowledge & Lore Forge** | AI-powered worldbuilding and lore expansion — takes raw notes and returns rich, contextually consistent narrative text. |
| 5 | **Local Telemetry & Swarm Dashboard** | Real-time CPU / RAM monitoring plus live swarm statistics (agents spawned, mutations run, average fitness). |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                  SS4 Studios Aether-Forge Meta-Engine            │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                   Native Window (Eel + WebView2)          │    │
│  │  ┌───────────────────────────────────────────────────┐  │    │
│  │  │               web/  (HTML / CSS / JS)              │  │    │
│  │  │  ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │  │    │
│  │  │  │  Swarm   │ │ Fitness  │ │   Mutation Lab   │  │  │    │
│  │  │  │  Panel   │ │Dashboard │ │      Panel       │  │  │    │
│  │  │  └────┬─────┘ └────┬─────┘ └────────┬─────────┘  │  │    │
│  │  │       │             │                │             │  │    │
│  │  │  ┌────┴─────────────┴────────────────┴──────────┐ │  │    │
│  │  │  │          eel JS bridge  (eel.expose / eel.*)  │ │  │    │
│  │  │  └────────────────────┬──────────────────────────┘ │  │    │
│  │  └───────────────────────┼────────────────────────────┘  │    │
│  │                          │  WebSocket (Eel internal)      │    │
│  │  ┌───────────────────────┼────────────────────────────┐  │    │
│  │  │          aether_forge/ Python backend               │  │    │
│  │  │                       │                             │  │    │
│  │  │    ┌──────────────────▼────────────────────────┐   │  │    │
│  │  │    │             bridge.py  (@eel.expose)        │   │  │    │
│  │  │    └───┬──────────┬──────────┬──────────┬───────┘   │  │    │
│  │  │        │          │          │          │            │  │    │
│  │  │  ┌─────▼──┐  ┌────▼───┐ ┌───▼────┐ ┌──▼──────┐    │  │    │
│  │  │  │ swarm/ │  │ lore/  │ │teleme- │ │ utils/  │    │  │    │
│  │  │  │orchestr│  │ forge  │ │try/mon │ │llm.py   │    │  │    │
│  │  │  │fitness │  │        │ │itor    │ │storage  │    │  │    │
│  │  │  │mutatio │  │        │ │        │ │logger   │    │  │    │
│  │  │  └────┬───┘  └────────┘ └────────┘ └──┬──────┘    │  │    │
│  │  │       │                                │            │  │    │
│  │  └───────┼────────────────────────────────┼────────────┘  │    │
│  └──────────┼────────────────────────────────┼───────────────┘    │
│             │       Local LLM (Ollama)        │                    │
│             └────────────► HTTP ◄─────────────┘                   │
│                        localhost:11434                             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | ≥ 3.10 | 64-bit |
| Ollama | latest | [ollama.ai](https://ollama.ai) |
| Google Chrome *or* Microsoft Edge | any | For native `--app` window mode |
| Windows | 10 (1903+) or 11 | Required for MSIX packaging |

### 1 — Clone the repository

```bash
git clone https://github.com/ss4studios/aether-forge-meta-engine.git
cd aether-forge-meta-engine
```

### 2 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3 — Start Ollama and pull a model

```bash
ollama serve          # starts the local LLM server on port 11434
ollama pull mistral   # or llama3, phi3, gemma2, etc.
```

> Edit `aether_forge/config.py` → `LLM_MODEL` to match the model you pulled.

### 4 — Launch the app

```bash
python -m aether_forge.main
```

The app opens in a native borderless window (Chrome/Edge `--app` mode).  
If neither is installed, it falls back to pywebview (WebView2) or the system browser.

---

## Module Descriptions

### Module 1 — Master Swarm Orchestrator (`aether_forge/swarm/orchestrator.py`)

The nerve-centre of the engine. Given a high-level *goal* string, it:

1. Calls the local LLM to **decompose** the goal into atomic `SubTask` objects.
2. **Spawns** a `CloneAgent` per sub-task, each with its own system prompt.
3. Runs an **async evaluation-mutation loop** until all agents pass the fitness threshold or exhaust `max_mutations` iterations.
4. Reports final results and agent statuses back to the bridge layer.

### Module 2 — Automated Fitness & Evaluation Loop (`aether_forge/swarm/fitness.py`)

Pluggable evaluation engine. `FitnessEvaluator.evaluate(task, output)` returns a `FitnessResult` with:

- **score** (float 0–1): composite of syntax, logic, and format sub-scores.
- **passed** (bool): `True` when score ≥ `fitness_threshold`.
- **failure_reason** (str): human-readable explanation used by the Mutation Engine.

Also exposes `run_benchmark(agent)` for detailed performance profiling.

### Module 3 — Prompt Evolution & Mutation Engine (`aether_forge/swarm/mutation.py`)

Implements LLM-guided prompt evolution:

- `mutate_prompt(original, failure_reason, iteration)` — feeds the failure reason back to the LLM and receives an improved prompt.
- `evolve(task, agent, max_iterations=5)` — drives the full mutation loop, logging every generation to `EvolutionLog`.

Mutation events are streamed to the frontend in real-time via the bridge push thread.

### Module 4 — Omniverse Knowledge & Lore Forge (`aether_forge/lore/forge.py`)

Creative AI writing assistant. `LoreForge.expand(project, content)`:

1. Loads the project's accumulated lore as context.
2. Constructs a rich system prompt focused on narrative consistency.
3. Calls the local LLM and returns expanded, coherent text.

Projects are persisted as JSON files via `utils/storage.py`.

### Module 5 — Local Telemetry & Swarm Dashboard (`aether_forge/telemetry/monitor.py`)

Lightweight real-time monitoring:

- **System metrics** via `psutil`: CPU %, RAM used/total.
- **Swarm metrics**: active agents, total spawned, total mutations, average fitness.
- `snapshot()` returns a single dict consumed by both `get_telemetry()` and the push thread.

---

## Project Structure

```
aether-forge-meta-engine/
├── aether_forge/
│   ├── __init__.py
│   ├── main.py              # App entry point — native window launcher
│   ├── config.py            # Paths, constants, default settings
│   ├── bridge.py            # Eel @expose bridge (Python ↔ JS)
│   ├── eel_config.py        # Renderer detection & eel.start() kwargs
│   ├── swarm/
│   │   ├── __init__.py
│   │   ├── orchestrator.py  # MasterOrchestrator
│   │   ├── fitness.py       # FitnessEvaluator
│   │   ├── mutation.py      # MutationEngine
│   │   ├── agent.py         # CloneAgent dataclass
│   │   └── registry.py      # AgentRegistry singleton
│   ├── lore/
│   │   ├── __init__.py
│   │   └── forge.py         # LoreForge
│   ├── telemetry/
│   │   ├── __init__.py
│   │   └── monitor.py       # TelemetryMonitor
│   └── utils/
│       ├── __init__.py
│       ├── llm.py           # Ollama HTTP adapter
│       ├── storage.py       # JSON / SQLite persistence
│       └── logger.py        # Structured logging setup
├── web/
│   ├── index.html
│   ├── css/
│   │   └── styles.css
│   └── js/
│       ├── app.js
│       ├── swarm.js
│       ├── fitness.js
│       ├── mutation.js
│       ├── lore.js
│       └── telemetry.js
├── build/
│   ├── Package.appxmanifest
│   ├── build_pipeline.py
│   └── generate_assets.py
├── assets/
│   └── (PNG brand assets + icon.ico — generated by build pipeline)
├── requirements.txt
├── setup.py
├── .gitignore
└── README.md
```

---

## Build Instructions (MSIX Packaging)

### Prerequisites

- **Windows 10/11 SDK** — `MakeAppx.exe` and `SignTool.exe` must be on `PATH`  
  (Install via Visual Studio Installer → "Windows 10/11 SDK" workload)
- A **code-signing certificate** (self-signed for local/sideload, Store cert for submission)

### 1 — Generate brand assets

```bash
python build/generate_assets.py
```

This creates all required PNG logos and `assets/icon.ico` via Pillow.

### 2 — Run the full build pipeline

```bash
python build/build_pipeline.py
```

This will:
1. Generate assets (step 0)
2. Install PyInstaller and freeze the app to `build/dist/aether_forge_engine/`
3. Copy `web/` and `assets/` into the dist tree
4. Pack the MSIX using `MakeAppx.exe`
5. Sign the MSIX with `SignTool.exe` (prompts for certificate)

The final output is `dist/AetherForgeMetaEngine_1.0.0.0_x64.msix`.

### 3 — Sideload for testing

```powershell
# Install the self-signed cert to Trusted Root (admin required)
Import-Certificate -FilePath ss4studios_selfsigned.cer `
    -CertStoreLocation Cert:\LocalMachine\TrustedPeople

# Install the MSIX
Add-AppPackage -Path dist\AetherForgeMetaEngine_1.0.0.0_x64.msix
```

---

## Local LLM Setup (Ollama)

Aether-Forge talks to Ollama's REST API at `http://localhost:11434`.

### Install Ollama

Download from [ollama.ai](https://ollama.ai) and run the installer.

### Pull a recommended model

| Model | Size | Strength |
|-------|------|---------|
| `mistral` | 4 GB | Balanced speed + quality |
| `llama3` | 4.7 GB | Strong reasoning |
| `phi3` | 2.3 GB | Very fast, lower RAM |
| `gemma2` | 5.4 GB | Strong creative writing |

```bash
ollama pull mistral
```

### Configure the model

Edit `aether_forge/config.py`:

```python
LLM_MODEL = "mistral"       # Must match the pulled model name
LLM_BASE_URL = "http://localhost:11434"
LLM_TIMEOUT_SECONDS = 120
```

---

## Microsoft Store Submission Notes

1. **Package Identity** — Update `build/Package.appxmanifest`:
   - `Publisher` must match your Partner Center publisher distinguished name exactly.
   - `Version` must be `1.0.0.0` format (four dot-separated integers).

2. **Content Policy** — The app uses a local LLM.  Submissions must include a note in the Partner Center Store listing describing AI-generated content and that all processing is local/on-device.

3. **Restricted Capabilities** — No restricted capabilities are declared in the current manifest.  If network access to localhost-only is flagged, declare `privateNetworkClientServer` in the manifest.

4. **Age Rating** — Complete the IARC questionnaire in Partner Center.  Select "Everyone" if the LLM outputs are filtered; otherwise select the appropriate rating.

5. **Screenshots** — Provide at least 1 desktop screenshot (1366×768 minimum, 2560×1440 recommended) in `en-US` locale.

6. **Privacy Policy** — Required.  Since no data leaves the device, a simple "all data processed locally, nothing transmitted" policy page suffices.

---

## License

© 2024 SS4 Studios / Saksham Singla. All rights reserved.  
Commercial distribution via the Microsoft Store only.
