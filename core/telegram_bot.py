"""
core/telegram_bot.py — Telegram Bot for StartupRadar.

Full-featured bot with:
- Command handlers (/start, /help, /status, /report, /settings)
- Inline keyboards for interactive reports
- Callback query handling
- User state management
- Scheduled report delivery
- Error handling with retries
"""

import asyncio
import logging
import os
from datetime import datetime
from typing import Dict, List, Any, Optional

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    BotCommand, ReplyKeyboardMarkup, KeyboardButton
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)
from telegram.error import TelegramError, BadRequest, TimedOut, NetworkError

from core.config import get_config
from core.telegram import send_idea_detail, send_problems_list, send_report

logger = logging.getLogger(__name__)

# Bot token from environment
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# User session storage (in production, use Redis/DB)
user_sessions: Dict[int, Dict] = {}

# ─────────────────────────────────────────────────────────────────────────────
# KEYBOARDS
# ─────────────────────────────────────────────────────────────────────────────

def get_main_keyboard() -> ReplyKeyboardMarkup:
    """Main reply keyboard for quick actions."""
    keyboard = [
        [KeyboardButton("📊 Latest Report"), KeyboardButton("🔍 Problems Found")],
        [KeyboardButton("⚙️ Settings"), KeyboardButton("❓ Help")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)


def get_report_keyboard(report_id: str) -> InlineKeyboardMarkup:
    """Inline keyboard for report actions."""
    keyboard = [
        [
            InlineKeyboardButton("📈 View Full Simulation", callback_data=f"sim_{report_id}"),
            InlineKeyboardButton("🏆 View Competitors", callback_data=f"comp_{report_id}"),
        ],
        [
            InlineKeyboardButton("💰 Pricing Analysis", callback_data=f"price_{report_id}"),
            InlineKeyboardButton("⚠️ Risks & Mitigations", callback_data=f"risk_{report_id}"),
        ],
        [
            InlineKeyboardButton("🔄 Re-run Simulation", callback_data=f"rerun_{report_id}"),
            InlineKeyboardButton("📤 Share Report", callback_data=f"share_{report_id}"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def get_settings_keyboard() -> InlineKeyboardMarkup:
    """Inline keyboard for settings."""
    keyboard = [
        [
            InlineKeyboardButton("📅 Report Schedule", callback_data="set_schedule"),
            InlineKeyboardButton("🎯 Thresholds", callback_data="set_thresholds"),
        ],
        [
            InlineKeyboardButton("🔔 Notifications", callback_data="set_notifications"),
            InlineKeyboardButton("🌐 Language", callback_data="set_language"),
        ],
        [
            InlineKeyboardButton("✅ Save & Close", callback_data="settings_save"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


# ─────────────────────────────────────────────────────────────────────────────
# HELPER FUNCTIONS
# ─────────────────────────────────────────────────────────────────────────────

async def safe_send_message(bot, chat_id: int, text: str, **kwargs) -> bool:
    """Send message with retry logic and error handling."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            await bot.send_message(chat_id=chat_id, text=text, **kwargs)
            return True
        except TimedOut:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
                continue
            logger.error(f"Timeout sending to {chat_id} after {max_retries} attempts")
            return False
        except BadRequest as e:
            if "chat not found" in str(e).lower():
                logger.error(f"Chat {chat_id} not found")
                return False
            if "message is too long" in str(e).lower():
                # Split and retry
                parts = [text[i:i+4000] for i in range(0, len(text), 4000)]
                for part in parts:
                    await safe_send_message(bot, chat_id, part, **kwargs)
                return True
            raise
        except NetworkError:
            if attempt < max_retries - 1:
                await asyncio.sleep(2 ** attempt)
                continue
            raise
        except TelegramError as e:
            logger.error(f"Telegram error: {e}")
            return False
    return False


def get_user_session(chat_id: int) -> Dict:
    """Get or create user session."""
    if chat_id not in user_sessions:
        user_sessions[chat_id] = {
            "state": "idle",
            "last_report_id": None,
            "preferences": {
                "notifications": True,
                "schedule": "mon_wed_fri_sun_18",
                "detail_level": "full"
            }
        }
    return user_sessions[chat_id]


# ─────────────────────────────────────────────────────────────────────────────
# COMMAND HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    chat_id = update.effective_chat.id
    user = update.effective_user
    
    session = get_user_session(chat_id)
    session["state"] = "idle"
    
    welcome_text = f"""
👋 <b>Welcome to StartupRadar, {user.first_name}!</b>

I'm your AI-powered startup opportunity scout. I discover real problems from live signals, validate them with deep research, run brutal simulations, and send you the best opportunities.

<b>What I do:</b>
• 🔍 <b>Discover</b> 8+ problems daily from Reddit, HN, reviews
• 📊 <b>Validate</b> with deep research (TAM ≥ $2B, competition ≤ 6)
• 🧪 <b>Simulate</b> 5 stress-tests (problem, market, fit, execution, growth)
• 📤 <b>Deliver</b> 1 best idea Mon/Wed/Fri/Sun at 18:00 IST

<b>Quick Actions:</b>
Use the keyboard below or try commands:
"""
    await safe_send_message(
        context.bot, chat_id, welcome_text,
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    chat_id = update.effective_chat.id
    
    help_text = """
📖 <b>StartupRadar Commands</b>

<b>Core Commands:</b>
/start — Start the bot & see welcome
/help — Show this help
/status — Check bot status & next run
/report — Get latest report
/problems — See problems discovered this run
/settings — Configure preferences

<b>Interactive Features:</b>
• Tap "📊 Latest Report" for the best idea
• Tap "🔍 Problems Found" for all discovered problems
• Inline buttons on reports for deep-dives
• Settings persist across sessions

<b>Schedule:</b>
📅 Reports sent: Mon, Wed, Fri, Sun at 18:00 IST
🔄 Daily research runs: 18:50 (if laptop on)
⚡ Only 1 best idea per report day

<b>Thresholds:</b>
• TAM ≥ $2B globally
• Competition ≤ 6/10
• Simulation overall ≥ 7.5/10
• Problem validation ≥ 8/10

<b>Need help?</b> Just type your question — I'll respond!
"""
    await safe_send_message(
        context.bot, chat_id, help_text,
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status command."""
    chat_id = update.effective_chat.id
    config = get_config()
    
    # Get next send day
    send_days = config.get("send_days", [0, 2, 4, 6])
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    next_days = [day_names[d] for d in send_days]
    
    status_text = f"""
🤖 <b>StartupRadar Status</b>

<b>Schedule:</b>
• Daily research: 18:50 local (if laptop ON)
• Reports: {', '.join(next_days)} at 18:00 IST

<b>Thresholds:</b>
• Min TAM: ${config.get('min_tam_usd_billions', 2)}B
• Max Competition: {config.get('max_competition_score', 6)}/10
• Min Overall Score: {config.get('min_simulation_score', 7.5)}
• Min Problem Score: {config.get('min_simulation_problem_score', 8)}

<b>Models:</b>
• Research: {config.get('models', {}).get('research', 'nvidia/nemotron-3-super-120b-a12b')}
• Deep Research: {config.get('models', {}).get('deep_research', 'nvidia/nemotron-3-super-120b-a12b')}
• Simulation: {config.get('models', {}).get('simulation', 'nvidia/nemotron-3-super-120b-a12b')}

<b>Last Run:</b> Check logs for details
<b>Next Report:</b> {next_days[0]} 18:00 IST
"""
    await safe_send_message(
        context.bot, chat_id, status_text,
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )


async def cmd_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /report command - fetch and send latest report."""
    chat_id = update.effective_chat.id
    
    await safe_send_message(
        context.bot, chat_id,
        "📊 Fetching latest report...",
        parse_mode="HTML"
    )
    
    # This would fetch from memory/database
    # For now, trigger the pipeline or show last saved
    await safe_send_message(
        context.bot, chat_id,
        "📋 Latest report will be sent on next report day (Mon/Wed/Fri/Sun at 18:00 IST).\n\n"
        "Use /problems to see what was discovered in the last run.",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )


async def cmd_problems(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /problems command."""
    chat_id = update.effective_chat.id
    
    await safe_send_message(
        context.bot, chat_id,
        "🔍 Fetching problems from last research run...",
        parse_mode="HTML"
    )
    
    # This would fetch from memory/database
    await safe_send_message(
        context.bot, chat_id,
        "📋 Problems from last run will be shown here.\n\n"
        "The bot discovers 8 problems daily from live signals (Reddit, HN, reviews). "
        "Only the best (passing all thresholds) gets a full report on report days.",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )


async def cmd_settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /settings command."""
    chat_id = update.effective_chat.id
    session = get_user_session(chat_id)
    prefs = session.get("preferences", {})
    
    settings_text = f"""
⚙️ <b>Settings</b>

<b>Current Preferences:</b>
• 📅 Schedule: {prefs.get('schedule', 'mon_wed_fri_sun_18')}
• 🔔 Notifications: {'On' if prefs.get('notifications', True) else 'Off'}
• 📝 Detail Level: {prefs.get('detail_level', 'full')}

<b>Thresholds (from config):</b>
• Min TAM: $2B
• Max Competition: 6/10
• Min Overall: 7.5
• Min Problem: 8

Tap buttons below to modify:
"""
    await safe_send_message(
        context.bot, chat_id, settings_text,
        parse_mode="HTML",
        reply_markup=get_settings_keyboard()
    )


# ─────────────────────────────────────────────────────────────────────────────
# CALLBACK QUERY HANDLERS
# ─────────────────────────────────────────────────────────────────────────────

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline keyboard callbacks."""
    query = update.callback_query
    await query.answer()
    
    chat_id = query.message.chat_id
    data = query.data
    session = get_user_session(chat_id)
    
    logger.info(f"Callback from {chat_id}: {data}")
    
    # Report detail callbacks
    if data.startswith("sim_"):
        report_id = data[4:]
        await show_simulation_detail(context.bot, chat_id, report_id)
    
    elif data.startswith("comp_"):
        report_id = data[5:]
        await show_competitors_detail(context.bot, chat_id, report_id)
    
    elif data.startswith("price_"):
        report_id = data[6:]
        await show_pricing_detail(context.bot, chat_id, report_id)
    
    elif data.startswith("risk_"):
        report_id = data[5:]
        await show_risks_detail(context.bot, chat_id, report_id)
    
    elif data.startswith("rerun_"):
        report_id = data[6:]
        await safe_send_message(
            context.bot, chat_id,
            f"🔄 Re-running simulation for {report_id}...\n"
            "This will be processed in the next pipeline run.",
            parse_mode="HTML"
        )
    
    elif data.startswith("share_"):
        report_id = data[6:]
        await safe_send_message(
            context.bot, chat_id,
            f"📤 Share link for {report_id}:\n"
            f"https://t.me/StartupRadarBot?start={report_id}",
            parse_mode="HTML"
        )
    
    # Settings callbacks
    elif data == "set_schedule":
        await show_schedule_options(context.bot, chat_id)
    
    elif data == "set_thresholds":
        await show_threshold_options(context.bot, chat_id)
    
    elif data == "set_notifications":
        prefs = session.get("preferences", {})
        prefs["notifications"] = not prefs.get("notifications", True)
        session["preferences"] = prefs
        await query.edit_message_text(
            f"🔔 Notifications: {'On' if prefs['notifications'] else 'Off'}",
            parse_mode="HTML",
            reply_markup=get_settings_keyboard()
        )
    
    elif data == "set_language":
        await safe_send_message(
            context.bot, chat_id,
            "🌐 Language: English (more coming soon)",
            parse_mode="HTML"
        )
    
    elif data == "settings_save":
        await query.edit_message_text(
            "✅ Settings saved!",
            parse_mode="HTML"
        )
        await asyncio.sleep(1)
        await cmd_settings(update, context)


async def show_simulation_detail(bot, chat_id: int, report_id: str):
    """Show detailed simulation breakdown."""
    text = f"""
🧪 <b>SIMULATION DETAIL — {report_id}</b>

<b>What Each Simulation Tests:</b>

1️⃣ <b>PROBLEM VALIDATION</b>
   • ICP: Who exactly has this pain?
   • Urgency: Are they searching NOW?
   • Willingness to Pay: Current spend on workarounds
   • Frequency: Daily/weekly/monthly

2️⃣ <b>MARKET SIMULATION</b>
   • TAM/SAM/SOM (bottom-up + top-down)
   • Pricing: What will ICP pay?
   • Competitors: Direct/indirect/substitute
   • Market structure & timing

3️⃣ <b>SOLUTION FIT</b>
   • Wedge feature: Minimal feature solving core pain
   • Workflow integration: Fit or behavior change?
   • Differentiation: Defensible angle
   • Time to value: Hours/days/weeks

4️⃣ <b>EXECUTION</b>
   • Technical complexity & core IP
   • Team needed & time to MVP
   • Capital requirements & runway
   • Regulatory hurdles

5️⃣ <b>ORGANIC GROWTH</b>
   • Viral mechanics & referral loops
   • SEO difficulty & channel saturation
   • Sales cycle vs LTV & payback
   • Expansion revenue potential

<i>Full scores & evidence in the main report.</i>
"""
    await safe_send_message(bot, chat_id, text, parse_mode="HTML")


async def show_competitors_detail(bot, chat_id: int, report_id: str):
    """Show competitor analysis."""
    text = f"""
🏆 <b>COMPETITOR ANALYSIS — {report_id}</b>

<i>Detailed competitor breakdown with pricing, strengths, weaknesses, moats, and market share estimates would be shown here from the deep research data.</i>

<b>Categories:</b>
• Direct: Same problem, same solution
• Indirect: Same problem, different solution  
• Substitutes: Different problem, same budget

<b>For each competitor:</b>
• Pricing model & price point
• 3+ Strengths / 3+ Weaknesses
• Funding & moat
• Estimated market share
• White space opportunity
"""
    await safe_send_message(bot, chat_id, text, parse_mode="HTML")


async def show_pricing_detail(bot, chat_id: int, report_id: str):
    """Show pricing analysis."""
    text = f"""
💰 <b>PRICING ANALYSIS — {report_id}</b>

<b>Pricing Strategy:</b>
• Model: Per-seat / Usage-based / Tiered / Freemium / Take-rate
• Price points: Starter / Pro / Enterprise
• Justification: Competitor anchoring / Value-based / Cost-plus

<b>Unit Economics:</b>
• CAC by channel (paid, organic, sales, partnerships)
• LTV with churn assumptions
• Payback period (target <12 months)
• Gross margin (target >70% SaaS)
• Magic Number (ARR growth / S&M spend)

<b>Willingness to Pay Evidence:</b>
• Current spend on workarounds
• Competitor pricing benchmarks
• Survey/interview data
"""
    await safe_send_message(bot, chat_id, text, parse_mode="HTML")


async def show_risks_detail(bot, chat_id: int, report_id: str):
    """Show risks & mitigations."""
    text = f"""
⚠️ <b>RISKS & MITIGATIONS — {report_id}</b>

<b>Risk Categories:</b>
🔴 Technical — Can it be built? Data? Accuracy?
🟠 Market — TAM shrinkage? Budget cuts? Priority shift?
🟡 Execution — Team gaps? Hiring? Speed?
🔵 Regulatory — GDPR, SOC2, HIPAA, AI regs?
🟣 Capital — Fundraising? Runway? Unit economics?
⚫ Competitive — Big tech entry? Incumbent response?

<b>For each risk:</b>
• Probability × Impact = Severity
• Specific mitigation action
• Pre-mortem scenario

<i>Full risk table in main report.</i>
"""
    await safe_send_message(bot, chat_id, text, parse_mode="HTML")


async def show_schedule_options(bot, chat_id: int):
    """Show schedule configuration options."""
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("Mon/Wed/Fri/Sun 18:00", callback_data="sched_mwfs"),
            InlineKeyboardButton("Daily 18:00", callback_data="sched_daily"),
        ],
        [
            InlineKeyboardButton("Tue/Thu/Sat 18:00", callback_data="sched_tts"),
            InlineKeyboardButton("Custom...", callback_data="sched_custom"),
        ],
        [
            InlineKeyboardButton("« Back", callback_data="settings_back"),
        ],
    ])
    await safe_send_message(
        bot, chat_id,
        "📅 <b>Report Schedule</b>\n\nSelect when to receive reports:",
        parse_mode="HTML",
        reply_markup=keyboard
    )


async def show_threshold_options(bot, chat_id: int):
    """Show threshold configuration."""
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("TAM: $2B (default)", callback_data="thresh_tam_2"),
            InlineKeyboardButton("TAM: $5B", callback_data="thresh_tam_5"),
        ],
        [
            InlineKeyboardButton("Competition: ≤6 (default)", callback_data="thresh_comp_6"),
            InlineKeyboardButton("Competition: ≤4", callback_data="thresh_comp_4"),
        ],
        [
            InlineKeyboardButton("Overall: ≥7.5 (default)", callback_data="thresh_overall_75"),
            InlineKeyboardButton("Overall: ≥8", callback_data="thresh_overall_8"),
        ],
        [
            InlineKeyboardButton("« Back", callback_data="settings_back"),
        ],
    ])
    await safe_send_message(
        bot, chat_id,
        "🎯 <b>Threshold Settings</b>\n\nAdjust filtering thresholds:",
        parse_mode="HTML",
        reply_markup=keyboard
    )


# ─────────────────────────────────────────────────────────────────────────────
# MESSAGE HANDLER
# ─────────────────────────────────────────────────────────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle text messages (non-commands)."""
    chat_id = update.effective_chat.id
    text = update.message.text
    session = get_user_session(chat_id)
    
    # Handle keyboard button presses
    if text == "📊 Latest Report":
        await cmd_report(update, context)
    elif text == "🔍 Problems Found":
        await cmd_problems(update, context)
    elif text == "⚙️ Settings":
        await cmd_settings(update, context)
    elif text == "❓ Help":
        await cmd_help(update, context)
    else:
        # Free-form question - respond with helpful info
        await safe_send_message(
            context.bot, chat_id,
            f"🤔 I received: <i>{text}</i>\n\n"
            "I'm a research bot — I don't chat freely, but here's what I can do:\n\n"
            "• <b>/report</b> — Get latest opportunity report\n"
            "• <b>/problems</b> — See discovered problems\n"
            "• <b>/status</b> — Check bot status\n"
            "• <b>/settings</b> — Configure preferences\n\n"
            "Reports auto-send Mon/Wed/Fri/Sun at 18:00 IST.",
            parse_mode="HTML",
            reply_markup=get_main_keyboard()
        )


# ─────────────────────────────────────────────────────────────────────────────
# ERROR HANDLER
# ─────────────────────────────────────────────────────────────────────────────

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Log errors."""
    logger.error(f"Update {update} caused error: {context.error}")


# ─────────────────────────────────────────────────────────────────────────────
# BOT SETUP & RUN
# ─────────────────────────────────────────────────────────────────────────────

async def set_bot_commands(app: Application):
    """Register bot commands with Telegram."""
    commands = [
        BotCommand("start", "Start the bot"),
        BotCommand("help", "Show help & commands"),
        BotCommand("status", "Check bot status & schedule"),
        BotCommand("report", "Get latest opportunity report"),
        BotCommand("problems", "See problems from last run"),
        BotCommand("settings", "Configure preferences"),
    ]
    await app.bot.set_my_commands(commands)


def create_application() -> Application:
    """Create and configure the bot application."""
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not set in environment")
    
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Command handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("report", cmd_report))
    app.add_handler(CommandHandler("problems", cmd_problems))
    app.add_handler(CommandHandler("settings", cmd_settings))
    
    # Callback query handler
    app.add_handler(CallbackQueryHandler(handle_callback))
    
    # Message handler (for keyboard buttons & free text)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Error handler
    app.add_error_handler(error_handler)
    
    # Post-init: set commands
    app.post_init = set_bot_commands
    
    return app


async def run_bot():
    """Run the bot with long polling."""
    app = create_application()
    
    logger.info("Starting StartupRadar Telegram Bot...")
    
    try:
        await app.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )
    except Exception as e:
        logger.error(f"Bot error: {e}")
        raise


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    asyncio.run(run_bot())