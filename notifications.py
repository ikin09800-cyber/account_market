from telegram import Bot
from config import ADMIN_ID

async def notify_admin(bot: Bot, text, reply_markup=None):
    await bot.send_message(chat_id=ADMIN_ID, text=text, reply_markup=reply_markup)
