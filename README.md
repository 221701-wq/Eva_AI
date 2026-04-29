# Eva AI - Your Personal JARVIS-like AI Assistant

Eva is a voice-controlled, self-improving AI assistant for Windows. She listens for a wake word, understands natural language, executes tasks, browses the web, manages files, and speaks responses back to you — all running locally on your machine.

## Features

### Voice & Communication
- **Wake Word Detection** — Say "Eva" to activate (always listening in background via Vosk)
- **Speech-to-Text** — Whisper-tiny for accurate offline transcription
- **Text-to-Speech** — Windows SAPI5 via pyttsx3 (offline)
- **Text Input** — Full terminal interface for typing commands
- **3-second confirmation window** — Review transcribed voice commands before execution

### Smart AI Routing (API-Efficient)
- **Local-first design** — Rule-based intent matching handles most commands with zero API calls
- **Local LLM** — TinyLlama 1.1B (GGUF) for offline intent recognition
- **Cloud APIs** — Groq, HuggingFace, NVIDIA NIM, OpenRouter, Camb.ai (used only when needed)
- **Rate limit tracking** — Daily usage tracking per provider, auto-switches when limits approach
- **Priority routing** — Local → Groq → HuggingFace → NVIDIA NIM → OpenRouter

### System Control
- Open/close applications
- Execute terminal commands
- System monitoring (CPU, RAM, disk, network, processes)
- File management (create, delete, rename, move, copy, list)

### Productivity
- Task manager with reminders and deadlines
- Document generation via AI APIs
- Code generation and debugging
- Translation (via Camb.ai or LLM)

### Browser Automation
- Web search with result extraction
- URL navigation
- Page content reading
- Screenshot capture

### Self-Improvement
- **Failure detection** — Automatically logs failed tasks with detailed reports
- **Auto-upgrade** — Generates new plugin code via APIs when a task fails
- **Plugin system** — Dynamically loads new capabilities at runtime
- **Learning** — New skills persist across sessions

### Media Control
- Play/pause/skip tracks
- Volume control
- Works with any Windows media player

## One-Click Setup

### Prerequisites
- **Windows 10/11**
- **Python 3.10+** — [Download here](https://www.python.org/downloads/) (check "Add Python to PATH")
- **Microphone** — For voice input (optional, text input always available)

### Install

1. Clone or download this repository
2. Double-click **`setup.bat`**
3. Wait for installation to complete
4. Double-click **`run.bat`** to start Eva

```batch
:: Or from command line:
git clone https://github.com/221701-wq/Eva_AI.git
cd Eva_AI
setup.bat
```

The setup script will:
- Create a Python virtual environment
- Install all dependencies (with retry logic for each package)
- Download the Vosk speech model (~40MB)
- Download TinyLlama GGUF model (~670MB, optional)
- Create all necessary directories
- Generate run scripts

### Model Download Issues?

If models fail to download automatically:

1. **Vosk model** — Download from [alphacephei.com](https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip), extract to `models/`
2. **TinyLlama** — Download from [HuggingFace](https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf), place in `models/`
3. **Whisper-tiny** — Downloads automatically on first voice use (~150MB)

Eva will tell you exactly what to download if automatic downloads fail.

## Usage

### Voice Mode
1. Start Eva with `run.bat`
2. Say **"Eva"** — she'll respond with "Yes?"
3. Speak your command
4. Review the transcription (3-second window to cancel)
5. Eva executes and speaks the result

### Text Mode
Type commands directly in the terminal:

```
You > open chrome
[OK] Opened chrome

You > system info
[Eva] CPU: 15.2%
      RAM: 62.3% (10.0/16.0 GB)
      Disk: 45.1% (214.3/475.0 GB)

You > remind me to check email in 30 minutes
[Eva] Task added: check email (due: 2025-01-15T14:30:00)

You > search latest AI news
[Eva] Search results for 'latest AI news':
      - OpenAI announces GPT-5...
      ...

You > help
[Eva] Shows all available commands
```

### API Key Setup

After starting Eva, add your API keys:

```
You > set huggingface key hf_xxxxxxxxxxxxxxxx
[Eva] API key for huggingface has been saved.

You > set groq key gsk_xxxxxxxxxxxxxxxx
[Eva] API key for groq has been saved.

You > api status
[Eva] Shows usage for all configured APIs
```

Get free API keys:
| Provider | Free Tier | Sign Up |
|----------|-----------|---------|
| HuggingFace | 1000 req/day | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) |
| Groq | 1000 req/day | [console.groq.com/keys](https://console.groq.com/keys) |
| NVIDIA NIM | 500 req/day | [build.nvidia.com](https://build.nvidia.com/) |
| OpenRouter | Free models | [openrouter.ai/keys](https://openrouter.ai/keys) |
| Camb.ai | Translation | [camb.ai](https://www.camb.ai/) |

## Project Structure

```
Eva_AI/
├── eva.py                  # Main entry point
├── config.py               # Configuration & API key management
├── setup.bat               # One-click Windows setup
├── run.bat                 # Start Eva (normal mode)
├── run_background.bat      # Start Eva (minimized)
├── requirements.txt        # Python dependencies
├── core/                   # Core modules
│   ├── wake_word.py        # Wake word detection (Vosk)
│   ├── listener.py         # Voice input (Whisper)
│   ├── speaker.py          # Text-to-speech (pyttsx3)
│   ├── brain.py            # Intent recognition & routing
│   ├── executor.py         # System command execution
│   ├── conversation.py     # Conversation memory
│   └── display.py          # Terminal UI
├── api/                    # Cloud API providers
│   ├── api_manager.py      # Smart routing & rate limiting
│   ├── groq_api.py         # Groq (fast inference)
│   ├── huggingface.py      # HuggingFace Inference
│   ├── nvidia_nim.py       # NVIDIA NIM
│   ├── openrouter.py       # OpenRouter
│   └── camb_ai.py          # Camb.ai (translation)
├── plugins/                # Feature plugins
│   ├── browser.py          # Web browsing (Selenium)
│   ├── file_ops.py         # File management
│   ├── system_info.py      # System monitoring
│   ├── task_manager.py     # Reminders & tasks
│   └── media.py            # Media control
├── upgrade/                # Self-improvement system
│   ├── self_upgrade.py     # Auto-generate new plugins
│   └── failure_report.py   # Failure tracking & reporting
├── utils/                  # Utilities
│   ├── model_downloader.py # Robust model downloads
│   └── helpers.py          # Helper functions
├── models/                 # AI models (auto-downloaded)
├── logs/                   # Log files
└── data/                   # Persistent data
    ├── memory/             # Conversation history
    ├── tasks/              # Reminders & tasks
    ├── plugins/            # Auto-generated plugins
    └── reports/            # Failure reports
```

## How It Works

### Command Flow
```
Voice/Text Input
       │
       ▼
  Wake Word Detection (Vosk, offline)
       │
       ▼
  Speech-to-Text (Whisper-tiny, offline)
       │
       ▼
  Intent Recognition
  ├── Rule-based matching (no API, handles ~70% of commands)
  └── LLM classification (local TinyLlama or cloud API)
       │
       ▼
  Task Routing
  ├── System commands → Executor
  ├── File operations → File Plugin
  ├── Web search → Browser Plugin
  ├── Media control → Media Plugin
  ├── Reminders → Task Manager
  ├── Code/docs → Cloud API
  ├── Translation → Camb.ai / LLM
  └── Conversation → LLM
       │
       ▼
  Response → TTS (pyttsx3, offline) + Terminal Display
```

### Self-Improvement Loop
```
Task Fails → Failure Report Generated
      │
      ▼
  API generates fix code
      │
      ▼
  Code tested in sandbox
      │
      ▼
  Plugin installed → Task retried
      │
      ▼
  New capability persists for future use
```

## Configuration

Eva stores settings in `config.json` (auto-created on first run):

```json
{
  "wake_word": "eva",
  "voice_speed": 175,
  "voice_volume": 0.9,
  "command_wait_seconds": 3,
  "whisper_model": "tiny",
  "use_local_llm": true,
  "api_priority": ["local", "groq", "huggingface", "nvidia_nim", "openrouter"],
  "auto_upgrade": true
}
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Python not found" | Install Python 3.10+ and check "Add to PATH" |
| Voice not working | Check microphone in Windows Settings → Sound |
| Model download fails | Download manually (see links above) or retry |
| "No API keys" | Eva works without APIs for basic commands. Add keys for AI features |
| llama-cpp-python fails | Optional — Eva uses cloud APIs as fallback |
| Browser automation fails | Install Google Chrome |

## License

MIT License
