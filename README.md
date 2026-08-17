# StartupRadar 🔍

> **Pure Research Bot** — Discovers real startup problems from live signals, validates them with deep research, runs brutal simulations, and delivers the best opportunities via Telegram.

## What It Does

StartupRadar is an autonomous research agent that finds **real, painful problems** people are actively complaining about — not hypothetical ideas. It validates each problem with rigorous deep research, stress-tests through 5 brutal simulations, and sends you **one best opportunity** on Mon/Wed/Fri/Sun at 18:00 IST.

### The Pipeline

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│  PROBLEM        │     │  DEEP RESEARCH   │     │  5 SIMULATIONS   │
│  DISCOVERY      │────▶│  (TAM, Comp,     │────▶│  1. Problem      │
│  8/day from     │     │   Unit Econ,     │     │  2. Market       │
│  Reddit, HN,    │     │   GTM, Risks)    │     │  3. Solution Fit │
│  Reviews)       │     │                  │     │  4. Execution    │
└─────────────────┘     └──────────────────┘     │  5. Organic      │
                                                  │  Growth          │
                                                  └────────┬─────────┘
                                                           │
                                                  ┌────────▼─────────┐
                                                  │  TELEGRAM REPORT │
                                                  │  Mon/Wed/Fri/Sun │
                                                  │  18:00 IST       │
                                                  └──────────────────┘
```

### Daily Schedule (Windows Task Scheduler)

| Time | Action |
|------|--------|
| **18:50** | Daily pipeline runs (if laptop is ON — no wake-from-sleep) |
| **18:00 IST** | Reports sent on **Mon, Wed, Fri, Sun** only |

### Hard Thresholds

| Metric | Threshold |
|--------|-----------|
| **TAM** | ≥ $2B USD globally |
| **Competition** | ≤ 6/10 |
| **Overall Simulation** | ≥ 7.5/10 |
| **Problem Validation** | ≥ 8/10 |

Only ideas passing **ALL** thresholds get delivered.

---

## Features

### 🔍 Live Problem Discovery
- Reddit API (r/startups, r/saas, r/indiehackers, r/entrepreneur, r/smallbusiness)
- Hacker News (Ask HN, Show HN, discussions)
- G2/Capterra review mining (placeholder for API)
- Search intent signals

### 📊 Deep Research (LLM + Live Data Ready)
- **TAM/SAM/SOM** — Bottom-up + Top-down with cited sources
- **Competitive Landscape** — Direct, indirect, substitutes with pricing, moats, market share
- **Unit Economics** — CAC by channel, LTV, payback, gross margin, magic number
- **GTM Strategy** — ICP with jobs/pains/gains, channel prioritization, first 100 customers
- **Risk Analysis** — Pre-mortem with probability × impact scoring

### 🧪 5 Brutal Simulations
1. **Problem Validation** — ICP, urgency signals, current spend, frequency
2. **Market Simulation** — TAM realism, pricing analysis, competitive dynamics, timing
3. **Solution Fit** — Wedge feature, workflow integration, differentiation, time-to-value
4. **Execution** — Technical complexity, team needs, capital, regulatory, GTM readiness
5. **Organic Growth** — Viral mechanics, SEO difficulty, sales cycle vs LTV, expansion revenue

### 🤖 Telegram Bot (Interactive)
- **Commands**: `/start`, `/help`, `/status`, `/report`, `/problems`, `/settings`
- **Inline Keyboards** — Deep-dive into simulations, competitors, pricing, risks
- **Callbacks** — Real-time report exploration
- **Scheduled Delivery** — Automatic reports on send days

---

## Quick Start

### Prerequisites
- Python 3.11+
- Windows (for Task Scheduler) or Linux/macOS (cron)
- NVIDIA API Key (Nemotron 3 Super)
- Telegram Bot Token (from @BotFather)

### Installation

```bash
# Clone
git clone https://github.com/Arnav-GLS/startup-radar.git
cd startup-radar

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt
```

### Configuration

```bash
# Copy example and fill in your keys
cp .env.example .env
```

Edit `.env`:
```env
# Telegram Bot (from @BotFather)
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# NVIDIA API (from build.nvidia.com)
NVIDIA_API_KEY=your_nvidia_api_key_here

# Optional: OpenRouter fallback
OPENROUTER_API_KEY=your_openrouter_key_here

# Optional: Live data APIs
CRUNCHBASE_API_KEY=your_crunchbase_key_here
G2_API_KEY=your_g2_key_here
```

### Test Run

```bash
# Quick test of the pipeline
python main.py --test

# Run daily pipeline manually
python main.py --pipeline

# Run Telegram bot interactively
python main.py --bot
```

### Automate (Windows Task Scheduler)

```powershell
# Run setup script (as Administrator)
.\setup_task.ps1
```

This creates a daily task at 18:50 that runs `run_daily.bat` — only executes if laptop is ON.

---

## Project Structure

```
startup-radar/
├── main.py                 # Entry point: --pipeline | --bot | --test
├── config.yaml             # All settings (models, thresholds, schedule)
├── .env.example            # Environment template (no secrets!)
├── requirements.txt        # Python dependencies
├── run_daily.bat           # Windows batch for Task Scheduler
├── setup_task.ps1          # PowerShell to create scheduled task
├── SKILL.md                # Agent skill definition
├── core/
│   ├── __init__.py
│   ├── config.py           # Config loader
│   ├── llm.py              # LLM wrapper (NVIDIA/OpenRouter)
│   ├── problem_discovery.py  # Live signal fetching + LLM synthesis
│   ├── deep_research.py      # Deep research with live data hooks
│   ├── simulation.py         # 5-simulation engine
│   ├── telegram.py           # Report formatting & sending
│   ├── telegram_bot.py       # Full-featured Telegram bot
│   └── accumulator.py        # Rolling buffer for send-day windows
├── skills/                   # Agent skills (if any)
├── output/
│   ├── logs/                 # Pipeline logs
│   └── drafts/               # Research artifacts
└── memory/                   # Persistent memory (if used)
```

---

## Telegram Bot Usage

### Commands
| Command | Description |
|---------|-------------|
| `/start` | Welcome & quick actions |
| `/help` | Full command reference |
| `/status` | Bot status, schedule, thresholds |
| `/report` | Latest opportunity report |
| `/problems` | Problems from last discovery run |
| `/settings` | Configure preferences (inline keyboard) |

### Interactive Features
- **Main Keyboard** — Quick access to Report, Problems, Settings, Help
- **Report Inline Buttons** — View Simulation, Competitors, Pricing, Risks, Re-run, Share
- **Settings Menu** — Schedule, Thresholds, Notifications, Language

---

## Customization

### Models (`config.yaml`)
```yaml
models:
  research: "nvidia/nemotron-3-super-120b-a12b"
  deep_research: "nvidia/nemotron-3-super-120b-a12b"
  simulation: "nvidia/nemotron-3-super-120b-a12b"
  provider: "nvidia"  # or "openrouter"
```

### Thresholds (`config.yaml`)
```yaml
market_filters:
  min_tam_usd_billions: 2.0
  max_competition_score: 6

research:
  min_simulation_score: 7.5
  min_simulation_problem_score: 8
```

### Schedule (`config.yaml`)
```yaml
schedule:
  daily_run_time: "18:50"
  send_days: [0, 2, 4, 6]  # Mon, Wed, Fri, Sun
  send_time: "18:00"
```

### Sectors (`config.yaml`)
```yaml
market_filters:
  sectors: 
    - "SaaS"
    - "AI/ML"
    - "Fintech"
    - "Healthtech"
    # ... add/remove as needed
```

---

## Adding Live Data Sources

The code has placeholders for live data APIs. Add your API keys to `.env`:

```env
CRUNCHBASE_API_KEY=xxx  # Competitor funding, headcount
G2_API_KEY=xxx          # Pricing, reviews, feature gaps
```

Then the research/simulation will automatically fetch and use live data.

---

## Logs & Debugging

```bash
# View pipeline logs
cat output/logs/startupradar.log

# Run with debug
python -m pdb main.py --test
```

---

## Philosophy

> **"Ideas are cheap. Problems are expensive."**

StartupRadar doesn't generate ideas — it discovers **problems with evidence**. Every report is backed by:
- Live signals from real people complaining
- Deep research with cited sources
- 5 brutal simulations with specific scores
- Clear go/no-go recommendation

---

## License

MIT License — Free for personal and commercial use.

---

## Contributing

1. Fork the repo
2. Create a feature branch
3. Make your changes
4. Run tests: `python main.py --test`
5. Submit a PR

---

## Support

- **Issues**: GitHub Issues
- **Telegram**: @StartupRadarBot (if running)
- **Email**: arnavaroragls@gmail.com

---

**Built with** 🐍 Python, 🤖 NVIDIA Nemotron, 📱 Telegram Bot API, 💪 Grit