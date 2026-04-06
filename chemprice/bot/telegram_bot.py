import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

logger = logging.getLogger(__name__)

ALLOWED_USERS = [int(x) for x in os.environ.get("CHEMPRICE_ALLOWED_USERS", "").split(",") if x]
TOKEN = os.environ.get("CHEMPRICE_TELEGRAM_TOKEN", "")

async def check_access(update: Update) -> bool:
    if not ALLOWED_USERS:
        return True
    return update.effective_user.id in ALLOWED_USERS

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update):
        await update.message.reply_text("Access denied.")
        return
    await update.message.reply_text(
        "ChemPrice AI Bot\n"
        "Commands:\n"
        "/price <product> [quantity] [terms] - Search prices\n"
        "/status <id> - Check request status\n"
        "/rate <id> - Rate results\n"
        "/history <product> - Price history\n"
        "/stats - Statistics"
    )

async def cmd_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update):
        return
    query = " ".join(context.args) if context.args else ""
    if not query:
        await update.message.reply_text("Usage: /price <product> [quantity] [terms]")
        return
    await update.message.reply_text(f"🔍 Searching: {query}\nPlease wait...")
    # TODO: запуск pipeline через orchestrator

async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update):
        return
    # TODO: показать статус запроса
    await update.message.reply_text("Status check not implemented yet.")

async def cmd_rate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update):
        return
    # TODO: inline кнопки для оценки
    await update.message.reply_text("Rating not implemented yet.")

async def cmd_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update):
        return
    await update.message.reply_text("History not implemented yet.")

async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_access(update):
        return
    await update.message.reply_text("Stats not implemented yet.")

def create_bot() -> Application:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("price", cmd_price))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("rate", cmd_rate))
    app.add_handler(CommandHandler("history", cmd_history))
    app.add_handler(CommandHandler("stats", cmd_stats))
    return app

def main():
    logging.basicConfig(level=logging.INFO)
    if not TOKEN:
        logger.error("CHEMPRICE_TELEGRAM_TOKEN not set")
        return
    app = create_bot()
    logger.info("Bot starting...")
    app.run_polling()

if __name__ == "__main__":
    main()
