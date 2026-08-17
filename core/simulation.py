"""
core/simulation.py — Simulation Engine for StartupRadar.

Runs each validated problem through 5 BRUTAL simulations:
1. Problem Validation - Is the pain REAL and URGENT? (ICP, willingness to pay, urgency)
2. Market Simulation - TAM/SAM/SOM, competitive dynamics, pricing analysis
3. Solution Fit - Does the proposed solution ACTUALLY solve it? (workflow match, wedge)
4. Execution Simulation - Can we build/deliver with current resources? (tech, capital, team)
5. Organic Growth Potential - Will it spread naturally? (viral, SEO, sales cycle, channels)

Only ideas scoring ≥7.5 overall AND ≥8 on problem validation proceed.
"""

import json
import logging
from typing import Dict, List, Any
from datetime import datetime
from dataclasses import dataclass, asdict

from core.llm import llm_call
from core.config import get_model, get_research_settings

logger = logging.getLogger(__name__)

SIMULATION_SYSTEM_PROMPT = """You are a Brutal Startup Simulator. Your job is to stress-test every startup idea against reality — not to be encouraging, but to find the truth.

## 5 SIMULATIONS (run all, output scores 0-10 with DETAILED evidence)

### 1. PROBLEM VALIDATION SIMULATION
- **ICP Definition**: Who exactly has this problem? (role, company size, industry, geography)
- **Urgency Proof**: Evidence they're actively searching for solutions NOW (search volume, forum posts, job reqs)
- **Willingness to Pay**: Current spend on workarounds/consultants/tools (specific $ amounts)
- **Frequency**: Daily/weekly/monthly/per-project — quantify time/money lost per occurrence
- **Hair-on-Fire Test**: Would they pay TODAY if solution existed? Evidence?
- Score 0-10: 0 = nobody cares, 10 = desperate pain with proven budget & urgency

### 2. MARKET SIMULATION
- **TAM/SAM/SOM**: Bottom-up (customer count × price) + Top-down (industry reports) — cite sources
- **Pricing Analysis**: What will ICP pay? Compare to competitors, justify price point
- **Competitive Landscape**: Direct/indirect/substitute competitors with pricing, strengths, weaknesses, moats
- **Market Structure**: Fragmented vs consolidated, switching costs, barriers to entry
- **Timing**: Why now? (tech shift, regulation, behavior change, AI enablement)
- Score 0-10: 0 = saturated/declining, 10 = massive emerging market with tailwinds

### 3. SOLUTION FIT SIMULATION
- **Wedge Strategy**: What's the minimal viable feature that solves the CORE pain first?
- **Workflow Integration**: Does it fit existing tools/workflows or require behavior change?
- **Differentiation**: Specific, defensible angle (not "better UI" or "AI-powered")
- **Time to Value**: How fast does user see ROI? (hours/days/weeks)
- **Build vs Buy**: Why wouldn't they build internally or use existing tool?
- Score 0-10: 0 = irrelevant, 10 = perfect wedge alignment

### 4. EXECUTION SIMULATION
- **Technical Complexity**: Core IP difficulty, data requirements, integrations needed
- **Team Requirements**: What roles needed? (ML, backend, frontend, sales, domain experts)
- **Time to MVP**: Realistic weeks to first paying customer
- **Capital Requirements**: Pre-seed/seed/Series A needs, runway calculations
- **Regulatory/Legal**: Compliance, data privacy, industry-specific regulations
- **Go-to-Market Readiness**: Channel access, partnerships, distribution
- Score 0-10: 0 = impossible, 10 = ship in 4 weeks with current resources

### 5. ORGANIC GROWTH SIMULATION
- **Viral Coefficient**: Referral mechanics, sharing triggers, network effects
- **SEO/Content Difficulty**: Keyword competition, content depth needed, domain authority
- **Sales Cycle vs LTV**: Self-serve vs sales-assisted, payback period
- **Channel Saturation**: How crowded are primary channels? Alternative channels?
- **Expansion Revenue**: Upsell/cross-sell potential, seat expansion, usage growth
- Score 0-10: 0 = paid-only growth, 10 = strong organic loops

## HARD THRESHOLDS (must pass)
- Overall score ≥ 7.5
- Problem validation ≥ 8
- Market simulation ≥ 7
- Solution fit ≥ 7

## OUTPUT FORMAT (STRICT JSON)
{
  "idea_id": "unique_id",
  "problem_validation": {
    "score": 0-10,
    "evidence": "...",
    "icp": {"role": "", "company_size": "", "industry": "", "geography": ""},
    "urgency_signals": ["signal1", "signal2"],
    "current_spend": "$X/month on workarounds",
    "frequency": "daily|weekly|monthly"
  },
  "market_simulation": {
    "score": 0-10,
    "evidence": "...",
    "tam_usd_billions": 0.0,
    "sam_usd_billions": 0.0,
    "som_usd_billions": 0.0,
    "pricing": {"model": "per_seat|usage|tiered", "price_point": "$X/mo", "justification": ""},
    "competitors": [
      {"name": "", "type": "direct|indirect|substitute", "pricing": "", "strengths": [], "weaknesses": [], "funding": "", "moat": "", "market_share_estimate": ""}
    ],
    "market_structure": "fragmented|consolidated|emerging",
    "switching_costs": "high|medium|low",
    "timing_drivers": ["driver1", "driver2"]
  },
  "solution_fit": {
    "score": 0-10,
    "evidence": "...",
    "wedge_feature": "The ONE feature that solves core pain",
    "workflow_integration": "fits|requires_change|replaces",
    "differentiation": "Specific defensible angle",
    "time_to_value": "hours|days|weeks",
    "build_vs_buy_argument": "Why not build internally?"
  },
  "execution_simulation": {
    "score": 0-10,
    "evidence": "...",
    "technical_complexity": "low|medium|high|extreme",
    "core_ip": "What's hard to replicate?",
    "team_needed": ["role1", "role2"],
    "time_to_mvp_weeks": 0,
    "time_to_first_paying_customer_weeks": 0,
    "capital_needed": {"pre_seed": 0, "seed": 0, "series_a": 0},
    "runway_months": 0,
    "regulatory_hurdles": "none|low|medium|high",
    "gtm_readiness": "ready|needs_partnerships|needs_hiring"
  },
  "organic_growth": {
    "score": 0-10,
    "evidence": "...",
    "viral_mechanics": ["mechanic1", "mechanic2"],
    "seo_difficulty": "low|medium|high",
    "sales_cycle": "self_serve|assisted|enterprise",
    "payback_period_months": 0,
    "channel_saturation": "low|medium|high",
    "expansion_revenue_potential": "high|medium|low"
  },
  "overall_score": 0-10,
  "recommendation": "PROCEED | KILL | PIVOT",
  "key_risks": [{"risk": "", "severity": "high|medium|low", "mitigation": ""}],
  "next_steps": ["step1", "step2", "step3"],
  "report_summary": "2-3 sentence executive summary for Telegram report"
}"""


@dataclass
class SimulationResult:
    idea_id: str
    problem_validation: Dict[str, Any]
    market_simulation: Dict[str, Any]
    solution_fit: Dict[str, Any]
    execution_simulation: Dict[str, Any]
    organic_growth: Dict[str, Any]
    overall_score: float
    recommendation: str
    key_risks: List[Dict[str, Any]]
    next_steps: List[str]
    report_summary: str
    simulated_at: str


def run_simulation(problem: Dict, research: Dict, brief: str = "") -> SimulationResult:
    """
    Run a single problem through the full simulation suite.
    """
    idea_id = f"{problem.get('title', 'unknown')[:30]}_{datetime.now().strftime('%H%M%S')}"

    system = SIMULATION_SYSTEM_PROMPT

    user = f"""PROBLEM:
Title: {problem.get('title', 'N/A')}
Description: {problem.get('description', 'N/A')}
Pain Level: {problem.get('pain_level', 'N/A')}/10
Evidence: {problem.get('evidence', 'N/A')}
Frequency: {problem.get('frequency', 'N/A')}
Willingness to Pay: {problem.get('willingness_to_pay', 'N/A')}
Current Workarounds: {problem.get('current_workarounds', [])}
Affected Roles: {problem.get('affected_roles', [])}
Sector Tags: {problem.get('sector_tags', [])}

DEEP RESEARCH:
TAM: ${research.get('tam_usd_billions', 0)}B
SAM: ${research.get('sam_usd_billions', 0)}B
SOM: ${research.get('som_usd_billions', 0)}B
Competition Score: {research.get('competition_score', 'N/A')}/10
Differentiation: {research.get('differentiation', 'N/A')}
Business Model: {research.get('business_model', {}).get('type', 'N/A')}
Pricing Strategy: {research.get('business_model', {}).get('pricing', 'N/A')}
Unit Economics: {research.get('business_model', {}).get('unit_economics', {})}
GTM: {research.get('go_to_market', {}).get('channels', [])}
ICP: {research.get('go_to_market', {}).get('icp', 'N/A')}
Sales Cycle: {research.get('go_to_market', {}).get('sales_cycle', 'N/A')}
Key Risks: {research.get('key_risks', [])}
Competitors: {research.get('competitors', [])}

Run the full 5-simulation suite. Output STRICT JSON as specified.
Be BRUTAL. Be SPECIFIC. Cite evidence for every score.
"""

    try:
        result = llm_call(
            model=get_model("simulation"),
            system=system,
            user=user,
            json=True,
            temperature=0.2
        )

        parsed = json.loads(result)

        if isinstance(parsed, dict):
            sim_result = SimulationResult(
                idea_id=idea_id,
                problem_validation=parsed.get("problem_validation", {"score": 0, "evidence": "parse failed"}),
                market_simulation=parsed.get("market_simulation", {"score": 0, "evidence": "parse failed"}),
                solution_fit=parsed.get("solution_fit", {"score": 0, "evidence": "parse failed"}),
                execution_simulation=parsed.get("execution_simulation", {"score": 0, "evidence": "parse failed"}),
                organic_growth=parsed.get("organic_growth", {"score": 0, "evidence": "parse failed"}),
                overall_score=float(parsed.get("overall_score", 0)),
                recommendation=parsed.get("recommendation", "KILL"),
                key_risks=parsed.get("key_risks", []),
                next_steps=parsed.get("next_steps", []),
                report_summary=parsed.get("report_summary", "No summary generated"),
                simulated_at=datetime.now().isoformat()
            )

            logger.info(f"Simulation: '{problem.get('title', 'unknown')}' → {sim_result.overall_score}/10 ({sim_result.recommendation})")
            return sim_result

    except Exception as e:
        logger.warning(f"Simulation failed for '{problem.get('title', 'unknown')}': {e}")

    # Fallback
    return SimulationResult(
        idea_id=idea_id,
        problem_validation={"score": 5, "evidence": "simulation error", "icp": {}},
        market_simulation={"score": 5, "evidence": "simulation error", "competitors": []},
        solution_fit={"score": 5, "evidence": "simulation error"},
        execution_simulation={"score": 5, "evidence": "simulation error"},
        organic_growth={"score": 5, "evidence": "simulation error"},
        overall_score=5.0,
        recommendation="KILL",
        key_risks=[{"risk": "Simulation failed", "severity": "high", "mitigation": "Fix simulation pipeline"}],
        next_steps=["Fix simulation pipeline"],
        report_summary="Simulation error - manual review needed",
        simulated_at=datetime.now().isoformat()
    )


def run_batch_simulation(problems: List[Dict], research_results: List[Dict], brief: str = "") -> List[SimulationResult]:
    """Run simulation on multiple problem+research pairs."""
    results = []
    for i, (problem, research) in enumerate(zip(problems, research_results)):
        logger.info(f"Simulation {i+1}/{len(problems)}: {problem.get('title', 'unknown')[:50]}")
        result = run_simulation(problem, research, brief)
        results.append(result)
    return results


def rank_by_simulation(results: List[SimulationResult]) -> List[SimulationResult]:
    """Rank by overall score descending."""
    return sorted(results, key=lambda r: r.overall_score, reverse=True)


def filter_proceeding(results: List[SimulationResult]) -> List[SimulationResult]:
    """Filter to only PROCEED recommendations meeting thresholds."""
    settings = get_research_settings()
    min_overall = settings.get("min_simulation_score", 7.5)
    min_problem = settings.get("min_simulation_problem_score", 8)

    proceeding = []
    for r in results:
        if (r.recommendation == "PROCEED" and
            r.overall_score >= min_overall and
            r.problem_validation.get("score", 0) >= min_problem):
            proceeding.append(r)
    return proceeding


def generate_simulation_report(results: List[SimulationResult], window_label: str) -> str:
    """Generate detailed Telegram-ready report."""
    if not results:
        return "No simulations run."
    
    ranked = rank_by_simulation(results)
    best = ranked[0]
    
    lines = [
        f"🧪 *SIMULATION REPORT — {window_label}*",
        f"📊 Tested {len(results)} ideas | Winner: {best.recommendation} ({best.overall_score:.1f}/10)",
        "",
        f"🏆 *TOP PICK*: {best.idea_id}",
        f"   Overall: {best.overall_score:.1f}/10 | {best.recommendation}",
        f"   📝 {best.report_summary}",
        "",
        "*SCORES:*",
        f"  🎯 Problem Validation: {best.problem_validation.get('score', 0)}/10",
        f"  📈 Market Simulation: {best.market_simulation.get('score', 0)}/10",
        f"  🔗 Solution Fit: {best.solution_fit.get('score', 0)}/10",
        f"  ⚙️ Execution: {best.execution_simulation.get('score', 0)}/10",
        f"  🌱 Organic Growth: {best.organic_growth.get('score', 0)}/10",
        "",
        f"⚠️ *Key Risks:*",
    ]
    
    for risk in best.key_risks[:3]:
        if isinstance(risk, dict):
            lines.append(f"  • {risk.get('risk', '')} ({risk.get('severity', '')})")
        else:
            lines.append(f"  • {risk}")
    
    lines.extend([
        "",
        f"✅ *Next Steps:*",
    ])
    
    for step in best.next_steps[:3]:
        lines.append(f"  • {step}")
    
    lines.extend([
        "",
        "—",
        "*RUNNER-UPS:*",
    ])
    
    for i, r in enumerate(ranked[1:4], 2):
        lines.append(f"  {i}. {r.idea_id} — {r.overall_score:.1f}/10 ({r.recommendation})")
    
    return "\n".join(lines)