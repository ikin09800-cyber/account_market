from telegram import Update
from telegram.ext import ContextTypes
from config import SUPPORT_USERNAME

async def support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if SUPPORT_USERNAME:
        await update.message.reply_text(f"💬 Поддержка: @{SUPPORT_USERNAME}")
    else:
        await update.message.reply_text("💬 Напишите администратору бота, указав номер вашей заявки.")

async def how_to_buy(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "ℹ️ Как купить:\n1. Откройте каталог.\n2. Выберите категорию и товар.\n"
        "3. Нажмите «Купить» в рабочее время.\n4. Дождитесь сообщения администратора.\n"
        "5. Оплата проверяется вручную. После подтверждения администратор отправит инструкции.\n\n"
        "Бот не принимает и не подтверждает банковские переводы автоматически."
    )
