import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from config import BOT_TOKEN
from database import init_db, register_user
from handlers.start import start
from handlers.catalog import catalog_entry, category_callback, product_callback
from handlers.orders import buy_callback, my_orders, my_order_callback
from handlers.support import support, how_to_buy
from handlers.admin import admin_command, conversation_handler, search_or_admin_text

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def post_init(application):
    await init_db()
    logger.info("ACCOUNT MARKET database initialized")

async def error_handler(update: object, context):
    logger.exception("Unhandled exception while processing update", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text("Произошла ошибка. Попробуйте ещё раз или обратитесь в поддержку.")
        except Exception:
            pass

def main():
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(conversation_handler())
    app.add_handler(CallbackQueryHandler(category_callback, pattern=r"^cat:"))
    app.add_handler(CallbackQueryHandler(buy_callback, pattern=r"^buy:"))
    app.add_handler(CallbackQueryHandler(product_callback, pattern=r"^product:"))
    app.add_handler(CallbackQueryHandler(my_order_callback, pattern=r"^myorder:"))
    app.add_handler(MessageHandler(filters.Regex("^🛍 Смотреть каталог$"), catalog_entry))
    app.add_handler(MessageHandler(filters.Regex("^📦 Мои заявки$"), my_orders))
    app.add_handler(MessageHandler(filters.Regex("^💬 Поддержка$"), support))
    app.add_handler(MessageHandler(filters.Regex("^ℹ️ Как купить$"), how_to_buy))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_or_admin_text))
    app.add_error_handler(error_handler)
    logger.info("Starting ACCOUNT MARKET polling")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
