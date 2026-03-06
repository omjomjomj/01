# CLAUDE.md

## Project Overview

**01** is the world's first open-source Language Model Computer (LMC) by [Open Interpreter](https://github.com/OpenInterpreter). It provides an operating system (01OS) that powers conversational AI devices through a speech-to-speech interface. The project exposes a websocket at `localhost:10001` that accepts and returns audio/text in LMC message format.

The project is under **AGPL** license, targets Python **>=3.9,<3.12**, and is in early experimental development (v0.0.13).

## Repository Structure

```
01/
├── 01OS/                        # Main application (Python package)
│   ├── 01OS/
│   │   ├── server/              # FastAPI server (websocket + REST)
│   │   │   ├── server.py        # Main server: websocket endpoint, message routing, TTS/STT pipeline
│   │   │   ├── i.py             # Interpreter configuration (system message, LLM settings, skills)
│   │   │   ├── llm.py           # LLM integration
│   │   │   ├── tunnel.py        # ngrok/bore tunnel for remote access
│   │   │   ├── skills/          # Built-in skills (e.g., schedule.py)
│   │   │   ├── services/        # Pluggable service backends
│   │   │   │   ├── stt/         # Speech-to-text (openai, local-whisper with Rust)
│   │   │   │   ├── tts/         # Text-to-speech (openai, piper)
│   │   │   │   └── llm/         # LLM backends (litellm, llamafile, llamaedge)
│   │   │   ├── system_messages/ # System message templates
│   │   │   ├── conversations/   # Conversation history storage
│   │   │   └── utils/           # Server utilities (kernel, logging, audio conversion)
│   │   ├── clients/             # Device clients
│   │   │   ├── base_device.py   # Base Device class (audio recording, websocket, keyboard/GPIO)
│   │   │   ├── mac/             # macOS client
│   │   │   ├── linux/           # Linux client
│   │   │   ├── rpi/             # Raspberry Pi client
│   │   │   └── esp32/           # ESP32 Arduino client (.ino)
│   │   └── utils/               # Shared utilities (accumulator, markdown printing)
│   ├── start.py                 # CLI entry point (Typer app)
│   ├── tests/                   # Test suite
│   ├── pyproject.toml           # Poetry config, dependencies, tool settings
│   └── poetry.lock
├── hardware/                    # Hardware build instructions (01 Light - ESP32)
├── docs/                        # Documentation site (Mintlify)
├── project_management/          # Internal project management docs
├── archive/                     # Archived/deprecated content
├── .github/
│   ├── workflows/
│   │   ├── lint.yml             # Pre-commit checks on PRs to main
│   │   └── test.yml             # Pytest on PRs (ubuntu, windows, macos × Python 3.11)
│   └── ISSUE_TEMPLATE/          # Bug report and feature request templates
├── CONTRIBUTING.md              # Contribution guidelines
├── CONTEXT.md                   # Historical context on similar projects
├── ROADMAP.md                   # Project roadmap
├── TASKS.md                     # Current task tracking
└── GOALS.md                     # Project goals and philosophy
```

## Development Setup

### Prerequisites

- Python 3.9–3.11
- [Poetry](https://python-poetry.org/) for dependency management
- System dependencies:
  - **macOS**: `brew install portaudio ffmpeg cmake`
  - **Ubuntu**: `sudo apt-get install portaudio19-dev ffmpeg cmake`
- For local STT (Whisper): [Rust toolchain](https://www.rust-lang.org/tools/install)

### Getting Started

```bash
cd 01OS
poetry install                    # Install dependencies
export OPENAI_API_KEY=sk-...      # Set API key (or use --local flag)
poetry run 01                     # Run with spacebar-activated voice interface
```

### Key CLI Flags

```bash
poetry run 01 --server            # Run server only
poetry run 01 --client            # Run client only
poetry run 01 --local             # Use local services (piper TTS, local-whisper STT)
poetry run 01 --server --expose   # Expose server via ngrok
poetry run 01 --model gpt-4      # Specify LLM model
poetry run 01 --llm-service litellm --tts-service openai --stt-service openai
```

### Environment Variables

- `OPENAI_API_KEY` — Required for OpenAI-based services
- `STT_RUNNER` — `"server"` or `"client"` (where speech-to-text runs)
- `TTS_RUNNER` — `"server"` or `"client"` (where text-to-speech runs)
- `CODE_RUNNER` — `"device"` or `"server"` (where code execution happens)
- `CAMERA_ENABLED` — Enable camera capture (`"true"/"false"`)
- `CAMERA_DEVICE_INDEX` — Camera device index (default: `0`)
- `SERVER_LOCAL_PORT` — Server port (default: `10001`)

## Code Style and Linting

### Formatting Tools

- **Ruff** (v0.2.2) — Linting with auto-fix and formatting (configured via pre-commit)
- **Black** — Code formatting (target: Python 3.11, configured in pyproject.toml)
- **isort** — Import sorting (profile: black, configured in pyproject.toml)

### Pre-commit Hooks

The `.pre-commit-config.yaml` runs:
1. `ruff` — Lint with auto-fix
2. `ruff-format` — Format code
3. `trailing-whitespace` — Remove trailing whitespace
4. `end-of-file-fixer` — Ensure files end with newline
5. `fix-encoding-pragma` — Remove encoding pragmas
6. `check-yaml` — Validate YAML files
7. `debug-statements` — Flag leftover debug statements
8. `pytest` — Run test suite (`01OS/tests`)

### Setup Pre-commit

```bash
pip install pre-commit
pre-commit install
```

### Manual Formatting

```bash
black .
isort .
```

## Testing

```bash
cd 01OS
poetry run pytest tests           # Run tests
```

Tests run in CI on **ubuntu-latest, windows-latest, macos-latest** with **Python 3.11**.

## Architecture Notes

### Communication Protocol

The system uses **LMC (Language Model Computer) Messages**, extending OpenAI's message format with a `"computer"` role. Messages flow through queues:
- `from_user` — User audio/text input (async queue)
- `from_computer` — Computer/kernel messages (sync queue)
- `to_device` — Outbound messages to client (async queue)

### Service Plugin System

Services (STT, TTS, LLM) are pluggable modules loaded dynamically:
- Each service lives in `01OS/server/services/{type}/{name}/`
- Services expose a class with a method matching the service type (e.g., `Stt.stt()`)
- Available backends: `litellm`, `llamafile`, `llamaedge` (LLM); `openai`, `piper` (TTS); `openai`, `local-whisper` (STT)

### Client-Server Model

- **Server**: FastAPI app with WebSocket at `/` and REST POST at `/` for text input; `/ping` health check
- **Clients**: Platform-specific (mac, linux, rpi, esp32) extending `base_device.py`
- Clients detect platform automatically, use spacebar for push-to-talk (or GPIO on Raspberry Pi)

### Dynamic System Messages

The interpreter supports executing Python within system message templates using `{{ expression }}` syntax, evaluated at runtime.

## Key Conventions

- All source code lives under `01OS/01OS/` — the package name is `01OS`
- The CLI entry point is `01OS/start.py` via `poetry run 01`
- Poetry is the sole dependency manager — use `poetry add <pkg>` for new deps, `poetry add <pkg> --group dev` for dev deps
- The project uses [Open Interpreter](https://github.com/OpenInterpreter/open-interpreter) as its core LLM runtime
- Keep changes minimal and aligned with the project's philosophy of simplicity
- Discuss significant changes on [Discord](https://discord.gg/Hvz9Axh84z) before implementing
- PRs target the `main` branch
