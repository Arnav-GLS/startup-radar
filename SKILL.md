# StartupRadar Main Skill
# Pure research bot for startup problem discovery and validation

---
name: startupradar
description: Autonomous daily research agent for startup problem discovery, deep market validation, and simulation-based idea selection
trigger: "Runs daily at 18:50 via Task Scheduler. Sends Telegram reports Mon/Wed/Fri/Sun at 18:00 IST. Pure research - no reels, no videos, no marketing."
---

## StartupRadar Architecture

```
Daily 18:50 (if laptop ON)
    │
    ├─→ Pass 1: Problem Discovery (8 problems)
    │       Uses: academic-research-skills, gpt-researcher
    │       Output: problems.json (pain, evidence, frequency, WTP)
    │
    ├─→ Pass 2: Deep Research (top 3)
    │       Uses: academic-research-skills, AI-Research-SKILLs
    │       Output: research.json (TAM/SAM/SOM, competitors, unit econ, GTM)
    │
    ├─→ Pass 3: Simulation (top 5)
    │       Uses: ResearcherSkill, AI-Research-SKILLs
    │       5 simulations: Problem Validation, Market, Solution Fit, Execution, Organic Growth
    │       Threshold: Overall ≥7.5, Problem Validation ≥8
    │       Output: simulation.json (scores, recommendation, risks, next steps)
    │
    └─→ Accumulator
            Buffers ideas until send day
            On send day: picks best PROCEED idea
            Sends comprehensive Telegram report
```

## Telegram Report Format (per user spec)

1. **🎯 PROBLEM** — Description, pain level, frequency, WTP, evidence, workarounds, affected roles
2. **💡 HOW TO SOLVE** — Differentiation, business model, pricing, unit economics (CAC/LTV/payback/margin), GTM channels, first 100 customers
3. **🏆 COMPETITORS & PRICING** — Name, type, pricing, strengths, weaknesses, moat
4. **📊 MARKET SIZE** — TAM/SAM/SOM, competition score, timing
5. **🧪 SIMULATION REPORT** — All 5 scores + overall, evidence, recommendation
6. **⚠️ KEY RISKS** & **✅ NEXT STEPS**
7. **📝 EXECUTIVE SUMMARY**

## LLM System Prompt (Embedded in Research Modules)

The full research system prompt you provided is embedded in:
- `core/problem_discovery.py` → PROBLEM_DISCOVERY_SYSTEM_PROMPT
- `core/deep_research.py` → DEEP_RESEARCH_SYSTEM_PROMPT  
- `core/simulation.py` → SIMULATION_SYSTEM_PROMPT

These enforce:
- First-principles thinking
- Evidence-based (no hallucination)
- Disconfirming evidence seeking
- Distribution thinking (TAM/SAM/SOM, power laws)
- Pragmatic execution focus

## Market Filters (config.yaml)
- min_tam_usd_billions: 2.0
- max_competition_score: 6
- min_problem_score: 7
- sectors: SaaS, AI/ML, Fintech, Healthtech, Edtech, Climate, Creator Economy, B2B Marketplaces, Developer Tools, Vertical SaaS

## Schedule (config.yaml)
- daily_run_time: "18:50" (runs ONLY if laptop ON - no wake-from-sleep)
- send_days: [0, 2, 4, 6] (Mon/Wed/Fri/Sun)
- send_time: "18:00" IST

## Research Skills Installed
1. Imbad0202/academic-research-skills (deep research pipeline)
2. assafelovic/gpt-researcher (parallel web research)
3. Orchestra-Research/AI-Research-SKILLs (AI/ML specific)
4. krzysztofdudek/ResearcherSkill (autonomous experimentation)

## Required .env
```
TELEGRAM_BOT_TOKEN=8846097927:AAHyvxG2kx_j-dbzuTWS6ziyLDvQU-yps4k
TELEGRAM_CHAT_ID=<your_chat_id>
NVIDIA_API_KEY=<your_nvidia_key>
```

## Run
```bash
cd C:\Users\ASUS\startupradar
.venv\Scripts\python.exe main.py
```

## Task Scheduler (Run as Admin)
```powershell
.\setup_task.ps1
```

This creates "StartupRadarDaily" task at 18:50 daily, runs ONLY if laptop is ON (no wake-from-sleep).