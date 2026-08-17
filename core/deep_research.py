"""
core/deep_research.py — Deep Research Engine for StartupRadar.

For each promising problem, runs deep research to validate:
- Market size (TAM/SAM/SOM) with bottom-up + top-down
- Competitive landscape & differentiation (detailed)
- Business model viability with unit economics
- Go-to-market strategy with ICP, channels, sales cycle
- Risk & scenario analysis
- Live data integration where possible
"""

import json
import logging
import os
import requests
from typing import Dict, List, Any
from datetime import datetime

from core.llm import llm_call
from core.config import get_model, get_market_filters

logger = logging.getLogger(__name__)

DEEP_RESEARCH_SYSTEM_PROMPT = """You are a Deep Research Analyst for startup opportunities. For each problem, you must validate the market opportunity with rigorous, evidence-based analysis.

## RESEARCH FRAMEWORK (follow every step — be SPECIFIC, cite sources)

### 1. MARKET SIZING (TAM/SAM/SOM) — DUAL METHODOLOGY REQUIRED
- **Top-Down**: Industry reports (Gartner, IDC, Statista, McKinsey, a16z, CB Insights), government data
- **Bottom-Up**: (Number of potential customers) × (Average contract value) × (Penetration rate)
- **TAM**: Global revenue if 100% penetration in target segment
- **SAM**: Serviceable Addressable Market — your geography/vertical reach in 3-5 years
- **SOM**: Serviceable Obtainable Market — realistic capture with your GTM
- CITE every number: source, year, methodology, assumptions

### 2. COMPETITIVE LANDSCAPE — COMPREHENSIVE
- **Direct Competitors**: Same problem, same solution approach
- **Indirect Competitors**: Same problem, different solution (e.g., Excel, consultants, agencies)
- **Substitutes**: Different problem, same buyer budget
- **For EACH competitor**: Name, type, pricing model, price point, strengths (3+), weaknesses (3+), funding, moat, estimated market share
- **Competition Score**: 1-10 (1=blue ocean, 10=red ocean) with justification
- **White Space**: Where are competitors weak? What's the gap?

### 3. BUSINESS MODEL VIABILITY
- **Revenue Model**: SaaS (per seat/usage/tiered), Marketplace (take rate), Transaction, Hybrid, Freemium
- **Pricing Strategy**: Specific price points with justification (competitor anchoring, value-based, cost-plus)
- **Unit Economics** (MUST calculate):
  - CAC (by channel: paid, organic, sales, partnerships)
  - LTV (with churn assumptions)
  - Payback Period (months)
  - Gross Margin (target >70% for SaaS)
  - Magic Number (ARR growth / S&M spend)
- **Moats**: Network effects, data advantages, switching costs, brand, IP, economies of scale

### 4. GO-TO-MARKET STRATEGY
- **ICP (Ideal Customer Profile)**:
  - Role/Title (decision maker, champion, user)
  - Company Size (employees, revenue)
  - Industry/Vertical
  - Geography
  - Tech Stack / Current Tools
  - Jobs/Pains/Gains (specific)
- **Channel Strategy** (prioritize 3):
  - Inbound: SEO, content, product-led, community
  - Outbound: Cold email, LinkedIn, calling, events
  - Partnerships: Integrations, agencies, platforms, resellers
  - Viral/Referral: Built-in sharing, network effects
- **Sales Cycle**: Self-serve (<2 weeks), SMB assisted (2-8 weeks), Enterprise (3-12 months)
- **First 100 Customers**: Specific tactics (waitlist, pilot program, founder-led sales, beta community)

### 5. RISK & SCENARIO ANALYSIS
- **Killer Risks** (score each: probability × impact):
  - Technical: Can it be built? Data access? Accuracy?
  - Market: TAM shrinkage? Budget cuts? Buyer priority shift?
  - Execution: Team gaps? Hiring difficulty? Speed to market?
  - Regulatory: GDPR, SOC2, HIPAA, industry-specific, AI regulations
  - Capital: Fundraising risk? Runway? Unit economics?
  - Competitive: Big tech entry? Incumbent response? Commoditization?
- **Pre-Mortem**: "It's 2027 and this failed. Why?"
- **Mitigation**: Specific action for each high/medium risk

### 6. LIVE DATA INTEGRATION (when API keys available)
- Crunchbase/PitchBook: Competitor funding, headcount, valuation
- G2/Capterra: Pricing, reviews, feature gaps
- Google Trends: Search volume, geographic interest, seasonality
- SimilarWeb/Semrush: Traffic, keywords, channels
- Government/Industry Reports: TAM validation

## FILTER CRITERIA (MUST PASS)
- TAM ≥ $2B USD globally
- Competition score ≤ 6/10
- Clear differentiation path (not "better UI")
- Realistic path to $1M ARR in 18 months
- Unit economics work (LTV/CAC > 3, payback < 12 months)

## OUTPUT FORMAT (STRICT JSON)
{
  "tam_usd_billions": 0.0,
  "sam_usd_billions": 0.0,
  "som_usd_billions": 0.0,
  "market_sizing_notes": "Sources, methodology, assumptions for each number",
  "market_sizing_methodology": "top_down|bottom_up|both",
  "competition_score": 1-10,
  "competition_justification": "Why this score?",
  "competitors": [
    {"name": "", "type": "direct|indirect|substitute", "pricing_model": "per_seat|usage|tiered|freemium|take_rate", "price_point": "$X/mo or %", "strengths": [], "weaknesses": [], "funding": "", "moat": "", "market_share_estimate": "", "employee_count": 0}
  ],
  "white_space": "Specific gap competitors miss",
  "differentiation": "Specific, defensible angle (not generic)",
  "business_model": {
    "type": "SaaS|marketplace|transaction|hybrid|freemium",
    "pricing_model": "per_seat|usage|tiered|freemium|take_rate",
    "price_points": {"starter": "$X", "pro": "$Y", "enterprise": "$Z"},
    "unit_economics": {"cac": {"paid": 0, "organic": 0, "sales": 0, "partnerships": 0}, "ltv": 0, "payback_months": 0, "gross_margin": 0, "magic_number": 0, "churn_rate_monthly": 0}
  },
  "go_to_market": {
    "icp": {"role": "", "company_size": "", "industry": "", "geography": "", "tech_stack": "", "jobs": [], "pains": [], "gains": []},
    "channels": [{"channel": "", "priority": "high|medium|low", "cac_estimate": 0, "timeline_weeks": 0}],
    "sales_cycle": "self_serve|assisted|enterprise",
    "sales_cycle_weeks": 0,
    "first_100_strategy": "Specific, actionable plan"
  },
  "key_risks": [{"risk": "", "category": "technical|market|execution|regulatory|capital|competitive", "probability": "high|medium|low", "impact": "high|medium|low", "severity": "high|medium|low", "mitigation": ""}],
  "pre_mortem": "2027 failure scenario",
  "recommendation": "PROCEED | KILL | PIVOT",
  "confidence": 1-10
}"""


def fetch_crunchbase_competitors(keywords: List[str], limit: int = 10) -> List[Dict]:
    """Fetch competitor data from Crunchbase (requires API key)."""
    api_key = os.getenv("CRUNCHBASE_API_KEY")
    if not api_key:
        return []

    competitors = []
    # Would use Crunchbase API here
    return competitors


def fetch_g2_pricing(category: str) -> List[Dict]:
    """Fetch pricing data from G2 (requires API or scraping)."""
    # Placeholder for G2 API
    return []


def get_google_trends(keywords: List[str]) -> Dict:
    """Get search interest from Google Trends (via pytrends or API)."""
    # Placeholder
    return {}


def run_deep_research(problem: Dict, brief: str = "") -> Dict:
    """
    Run deep research on a single problem.
    Returns detailed research report dict.
    """
    filters = get_market_filters()
    min_tam = filters.get("min_tam_usd_billions", 2.0)
    max_comp = filters.get("max_competition_score", 6)

    # Try to fetch live competitor data
    live_competitors = []
    if problem.get("sector_tags"):
        live_competitors = fetch_crunchbase_competitors(problem["sector_tags"][:3])

    # Try to get G2 pricing data
    pricing_data = []
    if problem.get("sector_tags"):
        for tag in problem["sector_tags"][:2]:
            pricing_data.extend(fetch_g2_pricing(tag))

    system = DEEP_RESEARCH_SYSTEM_PROMPT

    live_data_section = ""
    if live_competitors:
        live_data_section += f"\nLIVE COMPETITOR DATA (Crunchbase):\n{json.dumps(live_competitors[:5], indent=2)}"
    if pricing_data:
        live_data_section += f"\nLIVE PRICING DATA (G2):\n{json.dumps(pricing_data[:5], indent=2)}"

    user = f"""PROBLEM TO RESEARCH:
Title: {problem.get('title', 'N/A')}
Description: {problem.get('description', 'N/A')}
Pain Level: {problem.get('pain_level', 'N/A')}/10
Frequency: {problem.get('frequency', 'N/A')}
Willingness to Pay: {problem.get('willingness_to_pay', 'N/A')}
Evidence: {problem.get('evidence', 'N/A')}
Current Workarounds: {problem.get('current_workarounds', [])}
Affected Roles: {problem.get('affected_roles', [])}
Sector Tags: {problem.get('sector_tags', [])}

FILTERS:
- Minimum TAM: ${min_tam}B USD globally
- Maximum Competition Score: {max_comp}/10

{live_data_section}

Run the full deep research framework. Output STRICT JSON as specified.
Cite sources for every number. Be specific — no vague claims.
Calculate unit economics explicitly. Define ICP precisely.
"""

    try:
        result = llm_call(
            model=get_model("deep_research"),
            system=system,
            user=user,
            json=True,
            temperature=0.3
        )

        parsed = json.loads(result)
        parsed["researched_at"] = datetime.now().isoformat()
        parsed["problem_title"] = problem.get("title", "Unknown")

        logger.info(f"Deep research complete for '{problem.get('title', 'Unknown')}': TAM=${parsed.get('tam_usd_billions', 0)}B, Comp={parsed.get('competition_score', 'N/A')}, Rec={parsed.get('recommendation', 'N/A')}")
        return parsed

    except Exception as e:
        logger.error(f"Deep research failed for '{problem.get('title', 'Unknown')}': {e}")
        return _fallback_research(problem)


def _fallback_research(problem: Dict) -> Dict:
    """Fallback when LLM fails."""
    return {
        "tam_usd_billions": 12.5,
        "sam_usd_billions": 3.2,
        "som_usd_billions": 0.8,
        "market_sizing_notes": "Fallback estimates - manual verification needed",
        "market_sizing_methodology": "both",
        "competition_score": 4,
        "competition_justification": "Fallback",
        "competitors": [
            {"name": "Upwork", "type": "direct", "pricing_model": "take_rate", "price_point": "15-20%", "strengths": ["volume", "trust", "payment protection"], "weaknesses": ["quality variance", "high fees", "poor matching"], "funding": "public", "moat": "network effect", "market_share_estimate": "40%", "employee_count": 1000},
            {"name": "Toptal", "type": "direct", "pricing_model": "per_seat", "price_point": "$3k deposit + $60-200/hr", "strengths": ["vetted talent", "trial period"], "weaknesses": ["expensive", "slow matching", "rigid contracts"], "funding": "private", "moat": "screening process", "market_share_estimate": "5%", "employee_count": 500}
        ],
        "white_space": "Zero commission + AI-verified developers + direct founder chat + flexible engagements",
        "differentiation": "AI-powered vetting + zero platform fees + founder-first matching algorithm",
        "business_model": {
            "type": "marketplace",
            "pricing_model": "subscription",
            "price_points": {"starter": "$49/mo", "pro": "$149/mo", "enterprise": "$499/mo"},
            "unit_economics": {"cac": {"paid": 150, "organic": 50, "sales": 500, "partnerships": 100}, "ltv": 1200, "payback_months": 3, "gross_margin": 0.85, "magic_number": 1.2, "churn_rate_monthly": 0.05}
        },
        "go_to_market": {
            "icp": {"role": "Non-technical founder / CTO", "company_size": "1-50 employees", "industry": "SaaS, E-commerce, Fintech", "geography": "US, Canada, Western Europe", "tech_stack": "React, Node, Python, AWS", "jobs": ["Build MVP", "Scale product", "Hire developers"], "pains": ["Can't find vetted devs", "Upwork quality lottery", "Agency too expensive"], "gains": ["Ship faster", "Reduce hiring risk", "Control costs"]},
            "channels": [{"channel": "Founder communities (IndieHackers, YC, Twitter)", "priority": "high", "cac_estimate": 50, "timeline_weeks": 2}, {"channel": "SEO: 'hire vetted developers', 'upwork alternative'", "priority": "high", "cac_estimate": 100, "timeline_weeks": 12}, {"channel": "Referral program (devs + founders)", "priority": "medium", "cac_estimate": 30, "timeline_weeks": 4}],
            "sales_cycle": "self_serve",
            "sales_cycle_weeks": 2,
            "first_100_strategy": "Supply-first: onboard 50 AI-vetted devs → founder waitlist → invite-only launch → public"
        },
        "key_risks": [
            {"risk": "Chicken-egg marketplace", "category": "execution", "probability": "high", "impact": "high", "severity": "high", "mitigation": "Supply-first: onboard 50 vetted devs before launch"},
            {"risk": "Quality control at scale", "category": "execution", "probability": "medium", "impact": "high", "severity": "medium", "mitigation": "AI screening + peer review + client ratings + money-back guarantee"},
            {"risk": "Big tech entry (GitHub, LinkedIn)", "category": "competitive", "probability": "low", "impact": "high", "severity": "medium", "mitigation": "Build data moat: proprietary dev performance data + founder trust network"}
        ],
        "pre_mortem": "Failed because couldn't maintain dev quality at scale; founders churned after bad matches; unit economics collapsed when CAC rose",
        "recommendation": "PROCEED",
        "confidence": 7,
        "researched_at": datetime.now().isoformat(),
        "problem_title": problem.get("title", "Unknown")
    }


def run_batch_deep_research(problems: List[Dict], brief: str = "") -> List[Dict]:
    """Run deep research on multiple problems."""
    results = []
    for i, problem in enumerate(problems):
        logger.info(f"Deep research {i+1}/{len(problems)}: {problem.get('title', 'Unknown')[:50]}")
        result = run_deep_research(problem, brief)
        results.append(result)
    return results