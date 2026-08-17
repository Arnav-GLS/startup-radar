"""
core/telegram.py - Telegram bot for StartupRadar reports.
Uses HTML parse_mode for reliability, splits long messages.
"""

import logging
import os
import re
import requests
from datetime import datetime
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

_API = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}" if TELEGRAM_TOKEN else ""

MAX_MSG_LEN = 4000


def _ensure_configured() -> bool:
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Telegram not configured - set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env")
        return False
    return True


def _escape_html(text: str) -> str:
    """Escape HTML special characters."""
    return (text
        .replace("&", "&")
        .replace("<", "<")
        .replace(">", ">")
        .replace('"', "&quot;")
        .replace("'", "&apos;"))


def _send_message(text: str, parse_mode: str = "HTML") -> bool:
    if not _ensure_configured():
        return False
    try:
        url = f"{_API}/sendMessage"
        messages = [text] if len(text) <= MAX_MSG_LEN else _split_message(text)
        success = True
        for msg in messages:
            data = {
                "chat_id": TELEGRAM_CHAT_ID,
                "text": msg,
                "parse_mode": parse_mode,
                "disable_web_page_preview": True,
            }
            resp = requests.post(url, data=data, timeout=60)
            if not (resp.status_code == 200 and resp.json().get("ok")):
                logger.warning(f"Telegram send failed: {resp.text[:200]}")
                success = False
        if success:
            logger.info(f"Telegram message sent ({len(messages)} part(s))")
        return success
    except Exception as e:
        logger.warning(f"Telegram send error: {e}")
        return False


def _split_message(text: str) -> List[str]:
    parts = []
    current = ""
    paragraphs = text.split("\n\n")
    for para in paragraphs:
        if len(current) + len(para) + 2 <= MAX_MSG_LEN:
            current = current + "\n\n" + para if current else para
        else:
            if current:
                parts.append(current)
            if len(para) > MAX_MSG_LEN:
                lines = para.split("\n")
                current = ""
                for line in lines:
                    if len(current) + len(line) + 1 <= MAX_MSG_LEN:
                        current = current + "\n" + line if current else line
                    else:
                        if current:
                            parts.append(current)
                        current = line
            else:
                current = para
    if current:
        parts.append(current)
    return parts


def _markdown_to_html(text: str) -> str:
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<b>\1</b>', text)
    text = re.sub(r'(?<!_)_(?!_)(.+?)(?<!_)_(?!_)', r'<i>\1</i>', text)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    return text


def send_report(report_text: str) -> bool:
    return _send_message(_markdown_to_html(report_text), "HTML")


def send_idea_detail(idea_title: str, problem: Dict, research: Dict, simulation: Any) -> bool:
    if not _ensure_configured():
        return False
    try:
        lines = [
            f"📋 <b>STARTUPRADAR REPORT — {_escape_html(idea_title)}</b>",
            f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M IST')}",
            "",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "<b>🎯 PROBLEM</b>",
            f"  {_escape_html(str(problem.get('description', 'N/A')))}",
            f"  Pain Level: {problem.get('pain_level', 'N/A')}/10",
            f"  Frequency: {_escape_html(str(problem.get('frequency', 'N/A')))}",
            f"  Willingness to Pay: {_escape_html(str(problem.get('willingness_to_pay', 'N/A')))}",
            f"  Evidence: {_escape_html(str(problem.get('evidence', 'N/A')))}",
            f"  Current Workarounds: {', '.join(_escape_html(str(w)) for w in problem.get('current_workarounds', ['N/A']))}",
            f"  Affected Roles: {', '.join(_escape_html(str(r)) for r in problem.get('affected_roles', ['N/A']))}",
            "",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "<b>💡 HOW TO SOLVE (SOLUTION)</b>",
            f"  {_escape_html(str(research.get('differentiation', 'N/A')))}",
            f"  Business Model: {_escape_html(str(research.get('business_model', {}).get('type', 'N/A')))}",
            f"  Pricing Strategy: {_escape_html(str(research.get('business_model', {}).get('pricing', 'N/A')))}",
            "",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "<b>🏆 COMPETITORS & PRICING</b>",
        ]
        for i, comp in enumerate(research.get('competitors', [])[:5], 1):
            lines.extend([
                f"  {i}. <b>{_escape_html(str(comp.get('name', 'N/A')))}</b> ({_escape_html(str(comp.get('type', 'N/A')))})",
                f"     Pricing: {_escape_html(str(comp.get('pricing', 'N/A')))}",
                f"     Strengths: {', '.join(_escape_html(str(s)) for s in comp.get('strengths', ['N/A']))}",
                f"     Weaknesses: {', '.join(_escape_html(str(w)) for w in comp.get('weaknesses', ['N/A']))}",
                f"     Moat: {_escape_html(str(comp.get('moat', 'N/A')))}",
                "",
            ])
        lines.extend([
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "<b>📊 MARKET SIZE</b>",
            f"  TAM: ${research.get('tam_usd_billions', 0)}B",
            f"  SAM: ${research.get('sam_usd_billions', 0)}B",
            f"  SOM: ${research.get('som_usd_billions', 0)}B",
            f"  Competition Score: {research.get('competition_score', 'N/A')}/10 (lower=better)",
            f"  Market Timing: {_escape_html(str(research.get('market_timing', 'N/A')))}",
            "",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "",
            "<b>🧪 SIMULATION REPORT</b>",
            f"  Overall Score: <b>{getattr(simulation, 'overall_score', 0):.1f}/10</b> — {getattr(simulation, 'recommendation', 'N/A')}",
            f"  🎯 Problem Validation: {getattr(simulation, 'problem_validation', {}).get('score', 0)}/10",
            f"     {_escape_html(str(getattr(simulation, 'problem_validation', {}).get('evidence', 'N/A')))}",
            f"  📈 Market Simulation: {getattr(simulation, 'market_simulation', {}).get('score', 0)}/10",
            f"     {_escape_html(str(getattr(simulation, 'market_simulation', {}).get('evidence', 'N/A')))}",
            f"  🔗 Solution Fit: {getattr(simulation, 'solution_fit', {}).get('score', 0)}/10",
            f"     {_escape_html(str(getattr(simulation, 'solution_fit', {}).get('evidence', 'N/A')))}",
            f"  ⚙️ Execution: {getattr(simulation, 'execution_simulation', {}).get('score', 0)}/10",
            f"     {_escape_html(str(getattr(simulation, 'execution_simulation', {}).get('evidence', 'N/A')))}",
            f"  🌱 Organic Growth: {getattr(simulation, 'organic_growth', {}).get('score', 0)}/10",
            f"     {_escape_html(str(getattr(simulation, 'organic_growth', {}).get('evidence', 'N/A')))}",
            "",
            "<b>⚠️ KEY RISKS:</b>",
        ])
        for risk in getattr(simulation, 'key_risks', [])[:3]:
            lines.append(f"  • {_escape_html(str(risk))}")
        lines.extend([
            "",
            "<b>✅ NEXT STEPS:</b>",
        ])
        for step in getattr(simulation, 'next_steps', [])[:5]:
            lines.append(f"  • {_escape_html(str(step))}")
        lines.extend([
            "",
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
            "<b>📝 EXECUTIVE SUMMARY</b>",
            f"  {_escape_html(str(getattr(simulation, 'report_summary', 'N/A')))}",
            "",
            f"<i>Generated by StartupRadar at {datetime.now().strftime('%Y-%m-%d %H:%M IST')}</i>"
        ])
        return _send_message("\n".join(lines), "HTML")
    except Exception as e:
        logger.warning(f"Telegram detail send error: {e}")
        return False


def send_problems_list(problems: List[Dict]) -> bool:
    if not _ensure_configured():
        return False
    try:
        lines = ["🔍 <b>PROBLEMS DISCOVERED THIS RUN</b>", ""]
        for i, p in enumerate(problems, 1):
            lines.extend([
                f"{i}. <b>{_escape_html(str(p.get('title', 'Unknown')))}</b>",
                f"   Pain: {p.get('pain_level', 'N/A')}/10 | {_escape_html(str(p.get('frequency', 'N/A')))}",
                f"   {_escape_html(str(p.get('evidence', 'N/A'))[:100])}...",
                "",
            ])
        return _send_message("\n".join(lines), "HTML")
    except Exception as e:
        logger.warning(f"Telegram problems list send error: {e}")
        return False