"""
core/llm.py — LLM wrapper for StartupRadar.
Supports NVIDIA API (primary) and OpenRouter (fallback).
"""

import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# NVIDIA API configuration (primary)
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

# OpenRouter configuration (fallback)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# Provider selection
PROVIDER = os.getenv("LLM_PROVIDER", "nvidia")  # "nvidia" or "openrouter"

# Fallback for local testing
USE_DETERMINISTIC = not (NVIDIA_API_KEY if PROVIDER == "nvidia" else OPENROUTER_API_KEY)


def llm_call(
    model: str,
    system: str,
    user: str,
    json: bool = True,
    temperature: float = 0.7,
    max_tokens: int = 4000
) -> str:
    """
    Call LLM via NVIDIA API (primary) or OpenRouter (fallback).
    Returns JSON string if json=True, else raw text.
    """
    if USE_DETERMINISTIC:
        return _deterministic_response(model, system, user, json)
    
    import requests
    
    if PROVIDER == "nvidia":
        api_key = NVIDIA_API_KEY
        base_url = NVIDIA_BASE_URL
    else:
        api_key = OPENROUTER_API_KEY
        base_url = OPENROUTER_BASE_URL
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    
    if PROVIDER == "openrouter":
        headers["HTTP-Referer"] = "https://startupradar.local"
        headers["X-Title"] = "StartupRadar"
    
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user}
    ]
    
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    
    if json:
        payload["response_format"] = {"type": "json_object"}
    
    try:
        resp = requests.post(
            f"{base_url}/chat/completions",
            headers=headers,
            json=payload,
            timeout=120
        )
        
        if resp.status_code != 200:
            logger.error(f"LLM API error {resp.status_code}: {resp.text[:500]}")
            return f"ERROR: API {resp.status_code}"
        
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        
        if json:
            # Validate it's parseable JSON
            import json as json_lib
            try:
                json_lib.loads(content)
            except Exception as e:
                logger.warning(f"LLM returned invalid JSON: {e}")
                return f"ERROR: Invalid JSON - {e}"
        
        return content
        
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        return f"ERROR: {e}"


def _deterministic_response(model: str, system: str, user: str, json: bool) -> str:
    """Deterministic fallback when no API key."""
    import json as json_lib
    
    if "problem" in system.lower() or "discover" in system.lower():
        if json:
            return json_lib.dumps({
                "problems": [
                    {
                        "title": "SMBs can't find reliable freelance developers",
                        "description": "Small businesses waste weeks vetting devs; no trusted platform for short-term, verified technical help.",
                        "pain_level": 9,
                        "frequency": "weekly",
                        "willingness_to_pay": "high",
                        "evidence": "Upwork/Fiverr reviews show consistent complaints about quality variance"
                    },
                    {
                        "title": "Engineers can't monetize side-projects",
                        "description": "Developers build tools but lack distribution; marketplaces take 15-30% or require revenue history.",
                        "pain_level": 8,
                        "frequency": "monthly",
                        "willingness_to_pay": "medium",
                        "evidence": "IndieHacker forums: 500+ posts about 'how to sell my side project'"
                    },
                    {
                        "title": "Non-technical founders can't validate ideas cheaply",
                        "description": "MVP development costs $10k+; no low-code way to test demand before building.",
                        "pain_level": 9,
                        "frequency": "per idea",
                        "willingness_to_pay": "high",
                        "evidence": "YC Startup School data: 70% of founders cite validation as #1 challenge"
                    }
                ]
            })
        return "Problem discovery complete - 3 problems found"
    
    elif "deep research" in system.lower() or "tam" in system.lower():
        if json:
            return json_lib.dumps({
                "tam_usd_billions": 12.5,
                "sam_usd_billions": 3.2,
                "som_usd_billions": 0.8,
                "competition_score": 4,
                "market_timing": "Strong - AI coding tools maturing, freelance economy growing 15% YoY",
                "key_players": ["Upwork", "Fiverr", "Toptal", "Gun.io", "Lemon.io"],
                "differentiation": "Verified technical vetting + zero-commission + direct chat",
                "recommendation": "PROCEED"
            })
        return "Deep research complete"
    
    elif "simulation" in system.lower():
        if json:
            return json_lib.dumps({
                "problem_validation": {"score": 9, "evidence": "Consistent pain signals across forums, job boards, founder interviews"},
                "market_simulation": {"score": 8, "evidence": "TAM $12.5B, growing 15% YoY, fragmented incumbents"},
                "solution_fit": {"score": 9, "evidence": "Zero-commission + verified devs directly solves both sides"},
                "execution_simulation": {"score": 7, "evidence": "Marketplace bootstrap hard but doable with manual vetting first"},
                "viral_potential": {"score": 8, "evidence": "Founders love sharing 'how I sold my side project' stories"},
                "overall_score": 8.2,
                "recommendation": "PROCEED",
                "key_risks": ["Chicken-egg marketplace", "Quality control at scale"],
                "next_steps": ["Manual vetting pilot with 20 devs", "Founder waitlist landing page"],
                "report_summary": "Strong problem-solution fit in $12.5B market. Verified dev marketplace solves real pain for both sides. Proceed with manual pilot."
            })
        return "Simulation complete"
    
    return "DETERMINISTIC: " + user[:200] + ("..." if len(user) > 200 else "")