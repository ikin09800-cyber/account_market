from telegram import Update
from telegram.ext import ContextTypes
from database import create_order, fetchall, fetchone
from services.schedule import is_open, closed_message
from services.notifications import notify_admin
from keyboards.admin import order_actions
from keyboards.user import order_list_keyboard
from config import ADMIN_ID

CONFIRM_TEXT = ("✅ Ваша заявка принята!\n\nОжидайте подтверждения администратора.\n\n"
                "Среднее время обработки — 10–30 минут.\n\nСпасибо за ожидание!")

async def buy_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not is_open():
        await q.message.reply_text(closed_message())
        return
    pid = int(q.data.split(":")[1])
    user = update.effective_user
    oid, result = await create_order(user.id, pid)
    if result == "unavailable":
        await q.message.reply_text("К сожалению, товар уже недоступен.")
        return
    if result == "duplicate":
        await q.message.reply_text(f"Заявка #{oid} уже создана. Повторно отправлять её не нужно.")
        return
    order = await fetchone(
        """SELECT o.*,u.full_name,u.username FROM orders o JOIN users u
        ON u.telegram_id=o.user_id WHERE o.id=?""", (oid,)
    )
    username = f"@{order['username']}" if order["username"] else "не указан"
    admin_text = (
        f"🆕 *Новая заявка #{oid}*\n\nПокупатель: {order['full_name']} ({username})\n"
        f"Telegram ID: `{order['user_id']}`\nТовар: {order['product_title']}\n"
        f"Стоимость: {order['price']:.2f} ₽\nДата: {order['created_at']}"
    )
    await notify_admin(context.bot, admin_text, order_actions(oid))
    await q.message.reply_text(CONFIRM_TEXT)

async def my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = await fetchall(
        "SELECT id,product_title,status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 20",
        (update.effective_user.id,)
    )
    if not rows:
        await update.message.reply_text("У вас пока нет заявок.")
    else:
        await update.message.reply_text("📦 Ваши заявки:", reply_markup=order_list_keyboard(rows))

async def my_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    oid = int(q.data.split(":")[1])
    row = await fetchone("SELECT * FROM orders WHERE id=? AND user_id=?", (oid, update.effective_user.id))
    if not row:
        await q.message.reply_text("Заявка не найдена.")
        return
    await q.message.reply_text(
        f"Заявка #{oid}\nТовар: {row['product_title']}\nЦена: {row['price']:.2f} ₽\nСтатус: {row['status']}"
    )
