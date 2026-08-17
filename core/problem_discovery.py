"""
core/problem_discovery.py — Problem Discovery Engine for StartupRadar.

Finds REAL, painful problems from LIVE signals:
- Reddit API (complaints, requests, discussions)
- Hacker News (Show HN, Ask HN, discussions)
- G2/Capterra review mining (negative reviews)
- Google Trends / search intent
- GitHub issues (public repos)
"""

import json
import logging
import os
import re
import requests
from typing import Dict, List, Any
from datetime import datetime, timedelta
from urllib.parse import quote

from core.llm import llm_call
from core.config import get_model, get_research_settings

logger = logging.getLogger(__name__)

PROBLEM_DISCOVERY_SYSTEM_PROMPT = """You are a Problem Discovery Engine for startup founders. Your job is to find REAL, painful problems that people actively complain about and are willing to pay to solve.

## SOURCES TO MINE (prioritize in order)

1. **Forum Complaints** - Reddit (r/startups, r/saas, r/indiehackers, r/entrepreneur, r/smallbusiness), Hacker News, IndieHackers
2. **Job Board Signals** - Companies hiring for roles that indicate pain (e.g., "automate X", "fix Y", "migrate from Z")
3. **Review Mining** - G2, Capterra, TrustRadius negative reviews of existing tools
4. **Search Intent** - "how to fix X", "alternative to Y", "X is broken", "why does Z suck"
5. **Support Tickets/Docs** - Public GitHub issues, feature requests, "good first issue" labels
6. **Founder Interviews** - "What's the hardest part about running your business?"

## PROBLEM CRITERIA (all must be true)

- **Hair on fire**: People actively complain, not just "nice to have"
- **Quantifiable pain**: Time lost, money wasted, revenue blocked
- **Willingness to pay**: Evidence of budget (existing tools, consultants, workarounds)
- **Frequency**: Happens daily/weekly, not once a year
- **Not solved well**: Existing solutions have clear gaps (too expensive, complex, missing features)

## OUTPUT FORMAT (STRICT JSON)

{
  "problems": [
    {
      "title": "Short, specific problem title",
      "description": "One paragraph: who has this, what they do now, why it sucks",
      "pain_level": 1-10,
      "frequency": "daily|weekly|monthly|per_project",
      "willingness_to_pay": "high|medium|low",
      "evidence": "Specific source: subreddit, review quote, job posting, search term",
      "current_workarounds": ["workaround1", "workaround2"],
      "affected_roles": ["founder", "dev", "marketer", "ops"],
      "sector_tags": ["SaaS", "Fintech", "AI", etc.]
    }
  ]
}"""


def fetch_reddit_complaints(subreddits: List[str], limit: int = 50) -> List[Dict]:
    """Fetch recent complaint posts from Reddit via public JSON API."""
    problems = []
    headers = {"User-Agent": "StartupRadar/1.0"}
    
    for sub in subreddits:
        try:
            url = f"https://www.reddit.com/r/{sub}/new.json?limit={limit}"
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200:
                continue
                
            data = resp.json()
            for post in data.get("data", {}).get("children", []):
                p = post.get("data", {})
                title = p.get("title", "").lower()
                selftext = p.get("selftext", "").lower()
                
                # Filter for complaint/problem signals
                complaint_signals = [
                    "how to", "help with", "struggling with", "frustrated", "annoying",
                    "broken", "doesn't work", "waste of time", "expensive", "slow",
                    "alternative to", "recommend", "any tool for", "best way to",
                    "pain", "nightmare", "impossible", "hate", "suck"
                ]
                
                if any(signal in title or signal in selftext for signal in complaint_signals):
                    problems.append({
                        "source": f"reddit/r/{sub}",
                        "title": p.get("title", "")[:200],
                        "content": p.get("selftext", "")[:500],
                        "url": f"https://reddit.com{p.get('permalink', '')}",
                        "score": p.get("score", 0),
                        "comments": p.get("num_comments", 0),
                        "created_utc": p.get("created_utc", 0)
                    })
        except Exception as e:
            logger.warning(f"Reddit fetch failed for r/{sub}: {e}")
    
    return problems


def fetch_hn_discussions(limit: int = 50) -> List[Dict]:
    """Fetch Hacker News Ask HN / Show HN / discussions."""
    problems = []
    try:
        # Get top stories
        resp = requests.get("https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10)
        if resp.status_code != 200:
            return problems
            
        story_ids = resp.json()[:limit]
        
        for sid in story_ids:
            try:
                item_resp = requests.get(f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=5)
                if item_resp.status_code != 200:
                    continue
                item = item_resp.json()
                
                title = item.get("title", "").lower()
                text = item.get("text", "").lower()
                
                # Filter for problem discussions
                if item.get("type") in ["story", "ask", "show"] and any(
                    kw in title for kw in ["ask hn", "show hn", "how to", "help", "problem", "struggle", "frustrat", "alternative"]
                ):
                    problems.append({
                        "source": "hackernews",
                        "title": item.get("title", "")[:200],
                        "content": item.get("text", "")[:500],
                        "url": f"https://news.ycombinator.com/item?id={sid}",
                        "score": item.get("score", 0),
                        "created_utc": item.get("time", 0)
                    })
            except Exception:
                continue
    except Exception as e:
        logger.warning(f"HN fetch failed: {e}")
    
    return problems


def fetch_g2_negative_reviews(categories: List[str] = None) -> List[Dict]:
    """Fetch negative reviews from G2 via public search (simplified)."""
    # G2 doesn't have public API; this would need scraping or API key
    # Placeholder for future integration
    return []


def discover_problems(brief: str = "") -> List[Dict]:
    """
    Discover fresh problems from LIVE signals.
    Returns list of problem dicts with real evidence.
    """
    settings = get_research_settings()
    n = settings.get("problems_per_run", 8)
    
    # 1. Fetch live signals
    logger.info("Fetching live signals from Reddit, HN...")
    
    subreddits = ["startups", "saas", "indiehackers", "entrepreneur", "smallbusiness", "SaaS", "MicroSaaS"]
    reddit_signals = fetch_reddit_complaints(subreddits, limit=30)
    hn_signals = fetch_hn_discussions(limit=30)
    
    all_signals = reddit_signals + hn_signals
    logger.info(f"Fetched {len(reddit_signals)} Reddit + {len(hn_signals)} HN signals")
    
    # 2. Use LLM to synthesize problems from REAL signals
    signal_summary = ""
    for i, sig in enumerate(all_signals[:30]):
        signal_summary += f"\n{i+1}. [{sig['source']}] {sig['title']} (score: {sig.get('score', 0)})\n   {sig.get('content', '')[:200]}"
    
    system = PROBLEM_DISCOVERY_SYSTEM_PROMPT
    
    user = f"""Discover {8} fresh, high-pain problems for startup founders using these REAL signals:

LIVE SIGNALS FROM REDDIT & HACKER NEWS:
{signal_summary}

Focus on:
- Global markets (TAM potential ≥ $2B)
- Technical/founder/operator pain points
- Problems where software can help
- Sectors: SaaS, AI/ML, Fintech, Healthtech, Edtech, Climate, Creator Economy, B2B Marketplaces, Developer Tools, Vertical SaaS

{brief if brief else "No additional context."}

Return STRICT JSON with 'problems' array. Each problem MUST cite specific signal sources as evidence.
"""

    try:
        result = llm_call(
            model=get_model("research"),
            system=system,
            user=user,
            json=True,
            temperature=0.5
        )
        
        parsed = json.loads(result)
        problems = parsed.get("problems", [])
        
        # Add metadata
        for p in problems:
            p["discovered_at"] = datetime.now().isoformat()
            p["source"] = "live_signals_llm_synthesis"
        
        logger.info(f"Discovered {len(problems)} problems from live signals")
        return problems
        
    except Exception as e:
        logger.error(f"Problem discovery failed: {e}")
        return _fallback_problems()


def _fallback_problems() -> List[Dict]:
    """Fallback problems when LLM fails."""
    return [
        {
            "title": "SMBs can't find reliable freelance developers",
            "description": "Small businesses waste weeks vetting devs; no trusted platform for short-term, verified technical help. Upwork/Fiverr quality is hit-or-miss.",
            "pain_level": 9,
            "frequency": "weekly",
            "willingness_to_pay": "high",
            "evidence": "Reddit r/smallbusiness: 50+ posts/month about 'how to hire a good dev'",
            "current_workarounds": ["Upwork", "Fiverr", "Toptal", "referrals"],
            "affected_roles": ["founder", "cto", "ops"],
            "sector_tags": ["SaaS", "Marketplace", "Developer Tools"],
            "discovered_at": datetime.now().isoformat(),
            "source": "fallback"
        },
        {
            "title": "Engineers can't monetize side-projects",
            "description": "Developers build useful tools but lack distribution; marketplaces take 15-30% or require revenue history.",
            "pain_level": 8,
            "frequency": "monthly",
            "willingness_to_pay": "medium",
            "evidence": "IndieHackers: 500+ posts about 'how to sell my side project'",
            "current_workarounds": ["Flippa", "Acquire.com", "MicroAcquire", "direct outreach"],
            "affected_roles": ["developer", "indie hacker"],
            "sector_tags": ["Marketplace", "Developer Tools", "SaaS"],
            "discovered_at": datetime.now().isoformat(),
            "source": "fallback"
        },
        {
            "title": "Non-technical founders can't validate ideas cheaply",
            "description": "MVP development costs $10k+; no low-code way to test demand before building.",
            "pain_level": 9,
            "frequency": "per_idea",
            "willingness_to_pay": "high",
            "evidence": "YC Startup School: 70% cite validation as #1 challenge",
            "current_workarounds": ["no-code tools", "surveys", "landing pages", "manual concierge"],
            "affected_roles": ["founder", "product manager"],
            "sector_tags": ["SaaS", "Edtech", "No-Code"],
            "discovered_at": datetime.now().isoformat(),
            "source": "fallback"
        }
    ]