from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from config import ADMIN_ID
from database import fetchall, fetchone, execute
from keyboards.admin import admin_menu, product_actions, order_actions
from services.products import get_categories, add_product

CAT, TITLE, PHOTO, DESC, PRICE, CONFIRM = range(6)
EDIT_TITLE, EDIT_DESC, EDIT_PRICE = range(10,13)
SEARCH = 20

def is_admin(update):
    return bool(update.effective_user and update.effective_user.id == ADMIN_ID)

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    await update.message.reply_text("⚙️ Панель администратора", reply_markup=admin_menu())

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not is_admin(update):
        await q.answer("Доступ запрещён", show_alert=True)
        return ConversationHandler.END
    await q.answer()
    action = q.data.split(":")
    if action[0] == "adm":
        key = action[1]
        if key == "add":
            cats = await get_categories()
            kb = InlineKeyboardMarkup([[InlineKeyboardButton(c["name"], callback_data=f"newcat:{c['id']}")] for c in cats])
            await q.message.reply_text("Шаг 1/6. Выберите категорию:", reply_markup=kb)
        elif key == "products":
            rows = await fetchall("SELECT p.*,c.name category_name FROM products p JOIN categories c ON c.id=p.category_id ORDER BY p.id DESC LIMIT 50")
            if not rows:
                await q.message.reply_text("Товаров пока нет.")
            for p in rows:
                await q.message.reply_text(
                    f"#{p['id']} · {p['title']} · {p['price']:.2f} ₽ · {'в продаже' if p['available'] else 'снят'}",
                    reply_markup=product_actions(p["id"], p["available"])
                )
        elif key == "orders":
            rows = await fetchall("SELECT * FROM orders ORDER BY id DESC LIMIT 30")
            if not rows:
                await q.message.reply_text("Заявок пока нет.")
            for o in rows:
                await q.message.reply_text(
                    f"Заявка #{o['id']} · {o['product_title']} · {o['price']:.2f} ₽\n"
                    f"Покупатель ID: {o['user_id']}\nСтатус: {o['status']}\nДата: {o['created_at']}",
                    reply_markup=order_actions(o["id"])
                )
        elif key == "search":
            context.user_data["admin_state"] = "search"
            await q.message.reply_text("Введите номер заявки:")
        elif key == "stats":
            u = await fetchone("SELECT COUNT(*) n FROM users")
            p = await fetchone("SELECT COUNT(*) n FROM products")
            o = await fetchone("SELECT COUNT(*) n FROM orders")
            paid = await fetchone("SELECT COALESCE(SUM(price),0) n FROM orders WHERE status IN ('paid','completed')")
            await q.message.reply_text(f"📊 Статистика\nПользователей: {u['n']}\nТоваров: {p['n']}\nЗаявок: {o['n']}\nПодтверждено оплат/завершено: {paid['n']:.2f} ₽")
        elif key == "settings":
            await q.message.reply_text("⚙️ Часовой пояс: Europe/Moscow\nПриём заявок: ежедневно 08:00–23:00.\nНастройки окружения: ADMIN_ID, SUPPORT_USERNAME, SHOP_NAME.")
    elif action[0] == "newcat":
        context.user_data["new_product"] = {"category_id": int(action[1])}
        await q.message.reply_text("Шаг 2/6. Введите название товара:")
        return TITLE
    elif action[0] == "toggle":
        pid = int(action[1])
        await execute("UPDATE products SET available=1-available WHERE id=?", (pid,))
        await q.message.reply_text("Статус товара изменён.")
    elif action[0] == "delete":
        pid = int(action[1])
        linked = await fetchone("SELECT COUNT(*) n FROM orders WHERE product_id=?", (pid,))
        if linked["n"]:
            await execute("UPDATE products SET available=0 WHERE id=?", (pid,))
            await q.message.reply_text("У товара есть заявки: он снят с продажи вместо удаления.")
        else:
            await execute("DELETE FROM products WHERE id=?", (pid,))
            await q.message.reply_text("Товар удалён.")
    elif action[0] == "price":
        context.user_data["edit_product_id"] = int(action[1])
        await q.message.reply_text("Введите новую цену в рублях:")
        return EDIT_PRICE
    elif action[0] == "edit":
        context.user_data["edit_product_id"] = int(action[1])
        await q.message.reply_text("Введите новое название товара:")
        return EDIT_TITLE
    elif action[0] == "status":
        oid, status = int(action[1]), action[2]
        row = await fetchone("SELECT user_id FROM orders WHERE id=?", (oid,))
        if row:
            await execute("UPDATE orders SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (status,oid))
            await context.bot.send_message(row["user_id"], f"Статус вашей заявки #{oid}: {status}")
            await q.message.reply_text(f"Статус заявки #{oid} обновлён.")
    elif action[0] == "ordmsg":
        context.user_data["message_order_id"] = int(action[1])
        await q.message.reply_text("Введите текст реквизитов или инструкций для покупателя:")
        return SEARCH
    return ConversationHandler.END

async def title_step(update, context):
    context.user_data["new_product"]["title"] = update.message.text.strip()
    await update.message.reply_text("Шаг 3/6. Отправьте фотографию товара или напишите «пропустить».")
    return PHOTO

async def photo_step(update, context):
    photo = update.message.photo[-1].file_id if update.message.photo else None
    if not photo and update.message.text and update.message.text.lower() != "пропустить":
        await update.message.reply_text("Отправьте фото или напишите «пропустить».")
        return PHOTO
    context.user_data["new_product"]["photo"] = photo
    await update.message.reply_text("Шаг 4/6. Введите подробное описание:")
    return DESC

async def desc_step(update, context):
    context.user_data["new_product"]["description"] = update.message.text.strip()
    await update.message.reply_text("Шаг 5/6. Укажите цену в рублях (число):")
    return PRICE

async def price_step(update, context):
    try:
        price = float(update.message.text.replace(",", "."))
        if price < 0: raise ValueError()
    except ValueError:
        await update.message.reply_text("Введите корректную неотрицательную цену.")
        return PRICE
    context.user_data["new_product"]["price"] = price
    d = context.user_data["new_product"]
    await update.message.reply_text(
        f"Шаг 6/6. Подтвердить публикацию?\n\n{d['title']}\n{d['description']}\nЦена: {price:.2f} ₽",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Опубликовать", callback_data="publish:yes"),
                                           InlineKeyboardButton("❌ Отмена", callback_data="publish:no")]])
    )
    return CONFIRM

async def publish_step(update, context):
    q = update.callback_query
    await q.answer()
    if not is_admin(update): return ConversationHandler.END
    if q.data.endswith("yes"):
        d = context.user_data.pop("new_product")
        pid = await add_product(d["category_id"],d["title"],d["photo"],d["description"],d["price"])
        await q.message.reply_text(f"✅ Товар опубликован. Номер: #{pid}")
    else:
        context.user_data.pop("new_product", None)
        await q.message.reply_text("Добавление отменено.")
    return ConversationHandler.END

async def edit_title_step(update, context):
    await execute("UPDATE products SET title=? WHERE id=?", (update.message.text.strip(),context.user_data["edit_product_id"]))
    await update.message.reply_text("Название обновлено.")
    return ConversationHandler.END

async def edit_price_step(update, context):
    try:
        val=float(update.message.text.replace(",","."))
        if val < 0: raise ValueError()
    except ValueError:
        await update.message.reply_text("Введите корректную цену.")
        return EDIT_PRICE
    await execute("UPDATE products SET price=? WHERE id=?", (val,context.user_data["edit_product_id"]))
    await update.message.reply_text("Цена обновлена.")
    return ConversationHandler.END

async def search_or_admin_text(update, context):
    if not is_admin(update): return
    if context.user_data.get("admin_state") == "search":
        context.user_data.pop("admin_state",None)
        if not update.message.text.isdigit():
            await update.message.reply_text("Нужен числовой номер заявки.")
            return
        oid=int(update.message.text)
        o=await fetchone("SELECT * FROM orders WHERE id=?", (oid,))
        if not o:
            await update.message.reply_text("Заявка не найдена.")
        else:
            await update.message.reply_text(
                f"Заявка #{oid}\nПокупатель: {o['user_id']}\nТовар: {o['product_title']}\n"
                f"Цена: {o['price']:.2f} ₽\nСтатус: {o['status']}",
                reply_markup=order_actions(oid))
    elif "message_order_id" in context.user_data:
        oid=context.user_data.pop("message_order_id")
        o=await fetchone("SELECT user_id FROM orders WHERE id=?", (oid,))
        if o:
            await context.bot.send_message(o["user_id"], f"Сообщение по заявке #{oid}:\n\n{update.message.text}")
            await update.message.reply_text("Сообщение отправлено покупателю.")

def conversation_handler():
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(admin_callback, pattern=r"^(adm:|newcat:|price:|edit:|toggle:|delete:|status:|ordmsg:)")],
        states={
            TITLE:[MessageHandler(filters.TEXT & ~filters.COMMAND,title_step)],
            PHOTO:[MessageHandler(filters.PHOTO | (filters.TEXT & ~filters.COMMAND),photo_step)],
            DESC:[MessageHandler(filters.TEXT & ~filters.COMMAND,desc_step)],
            PRICE:[MessageHandler(filters.TEXT & ~filters.COMMAND,price_step)],
            CONFIRM:[CallbackQueryHandler(publish_step,pattern=r"^publish:")],
            EDIT_TITLE:[MessageHandler(filters.TEXT & ~filters.COMMAND,edit_title_step)],
            EDIT_PRICE:[MessageHandler(filters.TEXT & ~filters.COMMAND,edit_price_step)],
            SEARCH:[MessageHandler(filters.TEXT & ~filters.COMMAND,search_or_admin_text)]
        },
        fallbacks=[],
        allow_reentry=True
    )
