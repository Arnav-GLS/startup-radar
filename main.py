"""
main.py — StartupRadar Pure Research Bot

Two modes:
1. DAILY PIPELINE (Task Scheduler) - runs at 18:50 if laptop ON
   - Problem Discovery → Deep Research → Simulation → Accumulate
   - On Send Days (Mon/Wed/Fri/Sun): Send best report at 18:00 IST

2. TELEGRAM BOT (Interactive) - runs continuously
   - Handles /start, /help, /status, /report, /problems, /settings
   - Inline keyboards, callbacks for report deep-dives
   - Sends scheduled reports automatically

Usage:
  python main.py           # Run daily pipeline (for Task Scheduler)
  python main.py --bot     # Run Telegram bot (interactive)
  python main.py --test    # Test pipeline once
"""

import os
import sys
import argparse
import logging
import json
import asyncio
from datetime import datetime
from pathlib import Path

# Load env first
from dotenv import load_dotenv
load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config import load_config, get_schedule, get_research_settings
from core.problem_discovery import discover_problems
from core.deep_research import run_batch_deep_research
from core.simulation import run_batch_simulation, rank_by_simulation, generate_simulation_report, filter_proceeding
from core.telegram import send_report, send_idea_detail, send_problems_list

# Setup logging
def setup_logging():
    log_dir = Path("output/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_dir / "startupradar.log", encoding="utf-8")
        ]
    )

logger = logging.getLogger(__name__)


def is_send_day() -> bool:
    """Check if today is a send day (Mon/Wed/Fri/Sun)."""
    schedule = get_schedule()
    send_days = schedule.get("send_days", [0, 2, 4, 6])
    return datetime.now().weekday() in send_days


def get_window_label() -> str:
    """Get the window label for the report."""
    today = datetime.now().weekday()
    day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    
    if today == 0:  # Monday
        return "Sunday → Monday"
    elif today == 2:  # Wednesday
        return "Monday → Wednesday"
    elif today == 4:  # Friday
        return "Wednesday → Friday"
    elif today == 6:  # Sunday
        return "Weekly Best-of (Mon-Sun)"
    return day_names[today]


def run_daily_pipeline() -> bool:
    """Run the daily research pipeline."""
    config = load_config()
    settings = get_research_settings()
    
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("="*60)
    logger.info("STARTUPRADAR — DAILY RESEARCH PIPELINE")
    logger.info("="*60)
    
    today = datetime.now().strftime("%Y-%m-%d")
    send_day = is_send_day()
    
    try:
        # ============================================================
        # PASS 1: PROBLEM DISCOVERY (runs daily)
        # ============================================================
        logger.info("="*60)
        logger.info("PASS 1/3: PROBLEM DISCOVERY")
        logger.info("="*60)
        
        problems = discover_problems()
        logger.info(f"Discovered {len(problems)} problems")
        
        if not problems:
            logger.warning("No problems discovered - exiting")
            return False
        
        # Send problems list to Telegram (daily)
        send_problems_list(problems)
        
        # ============================================================
        # PASS 2: DEEP RESEARCH (runs daily on top candidates)
        # ============================================================
        logger.info("="*60)
        logger.info("PASS 2/3: DEEP RESEARCH")
        logger.info("="*60)
        
        n_deep = settings.get("deep_research_candidates", 3)
        top_problems = problems[:n_deep]
        
        research_results = run_batch_deep_research(top_problems)
        logger.info(f"Deep research complete for {len(research_results)} problems")
        
        # ============================================================
        # PASS 3: SIMULATION (runs daily on researched problems)
        # ============================================================
        logger.info("="*60)
        logger.info("PASS 3/3: SIMULATION")
        logger.info("="*60)
        
        sim_results = run_batch_simulation(top_problems, research_results)
        logger.info(f"Simulation complete for {len(sim_results)} ideas")
        
        # Rank and filter
        ranked = rank_by_simulation(sim_results)
        proceeding = filter_proceeding(ranked)
        
        logger.info(f"Ranked: {len(ranked)} total, {len(proceeding)} PROCEED")
        
        # ============================================================
        # SEND DAY LOGIC
        # ============================================================
        if send_day:
            logger.info(f"SEND DAY ({get_window_label()}) - Generating report")
            
            if proceeding:
                best = proceeding[0]
                logger.info(f"Best idea: {best.idea_id} ({best.overall_score:.1f}/10)")
                
                # Generate and send simulation report
                sim_report = generate_simulation_report(ranked, get_window_label())
                send_report(sim_report)
                
                # Send detailed breakdown
                best_problem = next((p for p in top_problems if p.get('title', '')[:30] in best.idea_id), top_problems[0])
                best_research = next((r for r in research_results if r.get('problem_title', '')[:30] in best.idea_id), research_results[0])
                
                send_idea_detail(best.idea_id, best_problem, best_research, best)
                
                logger.info("✓ Report sent successfully")
            else:
                logger.warning("No ideas met PROCEED threshold - sending 'no viable ideas' report")
                no_idea_report = f"📭 *NO VIABLE IDEAS — {get_window_label()}*\n\nTested {len(ranked)} ideas. None met thresholds (overall ≥ 7.5, problem ≥ 8).\n\nTop scores:\n" + "\n".join([f"  {r.idea_id} — {r.overall_score:.1f}/10 ({r.recommendation})" for r in ranked[:3]])
                send_report(no_idea_report)
        else:
            logger.info(f"Not a send day ({datetime.now().strftime('%A')}) - research accumulated for next send")
        
        logger.info("="*60)
        logger.info("DAILY PIPELINE COMPLETE")
        logger.info("="*60)
        
        return True
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        return False


def run_telegram_bot():
    """Run the Telegram bot interactively."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    try:
        from core.telegram_bot import run_bot
        logger.info("Starting Telegram bot...")
        asyncio.run(run_bot())
    except ImportError as e:
        logger.error(f"Telegram bot dependencies not installed: {e}")
        logger.error("Run: pip install python-telegram-bot")
        return False
    except Exception as e:
        logger.error(f"Telegram bot failed: {e}", exc_info=True)
        return False
    
    return True


def run_test():
    """Run a quick test of the pipeline."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("="*60)
    logger.info("STARTUPRADAR — TEST RUN")
    logger.info("="*60)
    
    # Test imports
    try:
        problems = discover_problems()
        logger.info(f"Problem discovery: {len(problems)} problems")
        
        if problems:
            research = run_batch_deep_research(problems[:2])
            logger.info(f"Deep research: {len(research)} results")
            
            if research:
                sims = run_batch_simulation(problems[:2], research)
                logger.info(f"Simulation: {len(sims)} results")
                
                ranked = rank_by_simulation(sims)
                logger.info(f"Top: {ranked[0].idea_id} - {ranked[0].overall_score:.1f}/10")
        
        logger.info("✓ All imports and basic flow work")
        return True
        
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="StartupRadar - Pure Research Bot")
    parser.add_argument("--bot", action="store_true", help="Run Telegram bot (interactive)")
    parser.add_argument("--test", action="store_true", help="Run quick test")
    parser.add_argument("--pipeline", action="store_true", help="Run daily pipeline (default)")
    
    args = parser.parse_args()
    
    if args.bot:
        success = run_telegram_bot()
    elif args.test:
        success = run_test()
    else:
        success = run_daily_pipeline()
    
    sys.exit(0 if success else 1)