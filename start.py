from telegram import Update
from telegram.ext import ContextTypes
from database import register_user
from keyboards.user import main_menu
from config import SHOP_NAME

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await register_user(update.effective_user)
    await update.message.reply_text(
        f"👋 Добро пожаловать в *{SHOP_NAME}*!\n\n"
        "Здесь вы можете посмотреть каталог и оставить заявку на разрешённые цифровые товары и услуги.",
        parse_mode="Markdown", reply_markup=main_menu()
    )
