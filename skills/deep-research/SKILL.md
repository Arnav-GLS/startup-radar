# Deep Research Skill for StartupRadar
# Installs and configures academic-research-skills for problem discovery

---
name: deep-research
description: Autonomous multi-step research for startup problem discovery, market validation, and competitive analysis
trigger: "Use when discovering startup problems, validating market opportunities, or researching competitive landscapes"
---

## Deep Research Pipeline

### Phase 1: Problem Discovery (Academic-Research-Skills)
- Use systematic literature review across startup/tech/business domains
- Mine Reddit, Hacker News, IndieHackers, Twitter for pain points
- Extract problem themes with evidence citations
- Output: 8-10 problems with pain scores, frequency, willingness to pay

### Phase 2: Market Sizing & Validation
- TAM/SAM/SOM with bottom-up + top-down
- Competition mapping (direct/indirect/substitutes)
- Unit economics modeling (CAC, LTV, payback, margins)
- Go-to-market channel analysis

### Phase 3: Simulation & Stress Testing
- 5-simulation suite: Problem Validation, Market, Solution Fit, Execution, Organic Growth
- Thresholds: Overall ≥7.5, Problem Validation ≥8
- Risk assessment with pre-mortems

### Phase 4: Synthesis & Report
- Executive summary with clear recommendation
- Detailed Telegram report with all sections
- Next-step experiments (cheap tests, MVPs)

## Required Skills (Auto-Install)
1. academic-research-skills (Imbad0202) - deep research pipeline
2. gpt-researcher (assafelovic) - parallel web research
3. Orchestra-Research/AI-Research-SKILLs - AI/ML specific research
4. ResearcherSkill (krzysztofdudek) - autonomous experimentation

## Installation
```bash
# These will be installed via skills system
npx skills add Imbad0202/academic-research-skills
npx skills add assafelovic/gpt-researcher
npx skills add Orchestra-Research/AI-Research-SKILLs
npx skills add krzysztofdudek/ResearcherSkill
```

## Usage in StartupRadar
The main.py pipeline automatically:
1. Runs daily at 18:50 (if laptop ON)
2. Discovers problems → deep research → simulation
3. On send days (Mon/Wed/Fri/Sun) sends comprehensive Telegram report
4. Report includes: Problem, Solution, Competitors+Pricing, Market Size, Simulation, Risks, Next Steps