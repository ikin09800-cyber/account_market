
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    CommandHandler,
    filters,
)

from config import ADMIN_ID
from database import fetchall, fetchone, execute
from keyboards.admin import admin_menu, product_actions, order_actions


CATEGORY, TITLE, DESCRIPTION, PHOTO, PRICE = range(5)


def is_admin(user_id):
    return user_id == ADMIN_ID


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    await update.message.reply_text(
        "🔐 Панель администратора ACCNEX",
        reply_markup=admin_menu()
    )


async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query

    if not is_admin(q.from_user.id):
        await q.answer("Нет доступа", show_alert=True)
        return ConversationHandler.END

    await q.answer()
    data = q.data

    if data == "adm:add":
        categories = await fetchall(
            "SELECT id,name FROM categories WHERE active=1 ORDER BY id"
        )

        if not categories:
            await q.message.reply_text("Нет доступных категорий.")
            return ConversationHandler.END

        keyboard = [
            [InlineKeyboardButton(c["name"], callback_data=f"newcat:{c['id']}")]
            for c in categories
        ]

        await q.message.reply_text(
            "Выбери категорию нового товара:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return CATEGORY

    if data.startswith("newcat:"):
        context.user_data["new_product_category"] = int(data.split(":")[1])
        await q.message.reply_text("Напиши название товара:")
        return TITLE

    if data == "adm:products":
        products = await fetchall(
            """SELECT p.*, c.name AS category_name
            FROM products p JOIN categories c ON c.id=p.category_id
            ORDER BY p.id DESC LIMIT 30"""
        )

        if not products:
            await q.message.reply_text("Товаров пока нет.")
        else:
            for p in products:
                await q.message.reply_text(
                    f"📦 {p['title']}\n"
                    f"ID: {p['id']}\n"
                    f"Категория: {p['category_name']}\n"
                    f"Цена: {p['price']} ₽\n"
                    f"Фото: {'Есть' if p['photo_file_id'] else 'Нет'}\n"
                    f"Статус: {'В продаже' if p['available'] else 'Снят с продажи'}",
                    reply_markup=product_actions(p["id"], p["available"])
                )

        return ConversationHandler.END

    if data == "adm:orders":
        orders = await fetchall(
            "SELECT * FROM orders ORDER BY id DESC LIMIT 30"
        )

        if not orders:
            await q.message.reply_text("Заявок пока нет.")
        else:
            for o in orders:
                await q.message.reply_text(
                    f"📦 Заявка #{o['id']}\n"
                    f"Покупатель ID: {o['user_id']}\n"
                    f"Товар: {o['product_title']}\n"
                    f"Цена: {o['price']} ₽\n"
                    f"Статус: {o['status']}",
                    reply_markup=order_actions(o["id"])
                )

        return ConversationHandler.END

    if data == "adm:search":
        context.user_data["admin_mode"] = "search"
        await q.message.reply_text(
            "Введи номер заявки или Telegram ID покупателя:"
        )
        return ConversationHandler.END

    if data == "adm:stats":
        users = await fetchone("SELECT COUNT(*) AS n FROM users")
        products = await fetchone("SELECT COUNT(*) AS n FROM products")
        orders = await fetchone("SELECT COUNT(*) AS n FROM orders")
        paid = await fetchone(
            "SELECT COUNT(*) AS n FROM orders WHERE status IN ('paid','completed')"
        )

        await q.message.reply_text(
            "📊 Статистика магазина\n\n"
            f"Пользователей: {users['n']}\n"
            f"Товаров: {products['n']}\n"
            f"Всего заявок: {orders['n']}\n"
            f"Оплачено / завершено: {paid['n']}"
        )
        return ConversationHandler.END

    if data == "adm:settings":
        await q.message.reply_text(
            "⚙️ Настройки магазина пока задаются через переменные окружения."
        )
        return ConversationHandler.END

    if data.startswith("toggle:"):
        pid = int(data.split(":")[1])
        product = await fetchone(
            "SELECT available FROM products WHERE id=?", (pid,)
        )

        if product:
            new_value = 0 if product["available"] else 1
            await execute(
                "UPDATE products SET available=? WHERE id=?",
                (new_value, pid)
            )
            await q.message.reply_text("Статус товара изменён.")

        return ConversationHandler.END

    if data.startswith("delete:"):
        pid = int(data.split(":")[1])
        await execute("DELETE FROM products WHERE id=?", (pid,))
        await q.message.reply_text("Товар удалён.")
        return ConversationHandler.END

    if data.startswith("price:"):
        pid = int(data.split(":")[1])
        context.user_data["admin_mode"] = "price"
        context.user_data["edit_product_id"] = pid
        await q.message.reply_text("Введи новую цену товара:")
        return ConversationHandler.END

    if data.startswith("edit:"):
        pid = int(data.split(":")[1])
        context.user_data["admin_mode"] = "edit"
        context.user_data["edit_product_id"] = pid
        await q.message.reply_text("Введи новое название товара:")
        return ConversationHandler.END

    if data.startswith("status:"):
        _, oid, status = data.split(":")
        order = await fetchone(
            "SELECT user_id FROM orders WHERE id=?", (int(oid),)
        )

        if order:
            await execute(
                "UPDATE orders SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (status, int(oid))
            )

            try:
                await context.bot.send_message(
                    chat_id=order["user_id"],
                    text=f"Обновление по вашей заявке #{oid}.\nНовый статус: {status}"
                )
            except Exception:
                pass

            await q.message.reply_text(f"Статус заявки #{oid} изменён.")

        return ConversationHandler.END

    if data.startswith("ordmsg:"):
        oid = int(data.split(":")[1])
        order = await fetchone("SELECT * FROM orders WHERE id=?", (oid,))

        if not order:
            await q.message.reply_text("Заявка не найдена.")
            return ConversationHandler.END

        context.user_data["admin_mode"] = "order_message"
        context.user_data["edit_order_id"] = oid
        await q.message.reply_text(
            "Введи сообщение или инструкции для покупателя:"
        )
        return ConversationHandler.END

    return ConversationHandler.END


async def add_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["new_product_title"] = update.message.text.strip()
    await update.message.reply_text("Напиши описание товара:")
    return DESCRIPTION


async def add_description(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["new_product_description"] = update.message.text.strip()

    await update.message.reply_text(
        "📸 Теперь отправь фотографию товара.\n\n"
        "Если фотографии нет, напиши /skip"
    )
    return PHOTO


async def add_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text(
            "Отправь именно фотографию или напиши /skip."
        )
        return PHOTO

    context.user_data["new_product_photo"] = update.message.photo[-1].file_id

    await update.message.reply_text(
        "✅ Фото получено!\nТеперь напиши цену товара числом, например: 500"
    )
    return PRICE


async def skip_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["new_product_photo"] = None

    await update.message.reply_text(
        "Фото пропущено.\nТеперь напиши цену товара числом, например: 500"
    )
    return PRICE


async def add_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        price = float(update.message.text.replace(",", "."))

        if price < 0:
            raise ValueError

    except ValueError:
        await update.message.reply_text(
            "Укажи корректную цену числом."
        )
        return PRICE

    await execute(
        """INSERT INTO products
        (category_id, title, photo_file_id, description, price)
        VALUES (?, ?, ?, ?, ?)""",
        (
            context.user_data["new_product_category"],
            context.user_data["new_product_title"],
            context.user_data.get("new_product_photo"),
            context.user_data["new_product_description"],
            price
        )
    )

    for key in (
        "new_product_category",
        "new_product_title",
        "new_product_description",
        "new_product_photo"
    ):
        context.user_data.pop(key, None)

    await update.message.reply_text(
        "✅ Товар успешно добавлен в ACCNEX!"
    )

    return ConversationHandler.END


async def cancel_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for key in (
        "new_product_category",
        "new_product_title",
        "new_product_description",
        "new_product_photo"
    ):
        context.user_data.pop(key, None)

    await update.message.reply_text("Добавление товара отменено.")
    return ConversationHandler.END


async def search_or_admin_text(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_admin(update.effective_user.id):
        return

    if not update.message or not update.message.text:
        return

    mode = context.user_data.get("admin_mode")

    if not mode:
        return

    value = update.message.text.strip()

    if mode == "search":
        context.user_data.pop("admin_mode", None)

        if value.isdigit():
            result = await fetchall(
                """SELECT * FROM orders
                WHERE id=? OR user_id=? ORDER BY id DESC LIMIT 20""",
                (int(value), int(value))
            )
        else:
            result = []

        if not result:
            await update.message.reply_text("Ничего не найдено.")
        else:
            for o in result:
                await update.message.reply_text(
                    f"Заявка #{o['id']}\n"
                    f"Покупатель: {o['user_id']}\n"
                    f"Товар: {o['product_title']}\n"
                    f"Статус: {o['status']}",
                    reply_markup=order_actions(o["id"])
                )
        return

    if mode == "price":
        try:
            price = float(value.replace(",", "."))
            if price < 0:
                raise ValueError
        except ValueError:
            await update.message.reply_text("Введи корректную цену.")
            return

        await execute(
            "UPDATE products SET price=? WHERE id=?",
            (price, context.user_data["edit_product_id"])
        )

        context.user_data.pop("admin_mode", None)
        await update.message.reply_text("✅ Цена изменена.")
        return

    if mode == "edit":
        await execute(
            "UPDATE products SET title=? WHERE id=?",
            (value, context.user_data["edit_product_id"])
        )

        context.user_data.pop("admin_mode", None)
        await update.message.reply_text("✅ Название изменено.")
        return

    if mode == "order_message":
        oid = context.user_data["edit_order_id"]
        order = await fetchone(
            "SELECT user_id FROM orders WHERE id=?", (oid,)
        )

        context.user_data.pop("admin_mode", None)
        context.user_data.pop("edit_order_id", None)

        if order:
            await context.bot.send_message(
                chat_id=order["user_id"],
                text=value
            )
            await update.message.reply_text(
                "✅ Сообщение отправлено покупателю."
            )
        else:
            await update.message.reply_text("Заявка не найдена.")


def conversation_handler():
    return ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                admin_callback,
                pattern=r"^(adm:|newcat:|edit:|price:|toggle:|delete:|status:|ordmsg:)"
            )
        ],
        states={
            CATEGORY: [
                CallbackQueryHandler(admin_callback, pattern=r"^newcat:")
            ],
            TITLE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    add_title
                )
            ],
            DESCRIPTION: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    add_description
                )
            ],
            PHOTO: [
                MessageHandler(filters.PHOTO, add_photo),
                CommandHandler("skip", skip_photo)
            ],
            PRICE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    add_price
                )
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel_admin)
        ],
        allow_reentry=True,
    )
