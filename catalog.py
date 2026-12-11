from telegram import Update
from telegram.ext import ContextTypes
from keyboards.user import categories_keyboard, product_keyboard
from services.products import get_categories, get_products, get_product

async def catalog_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cats = await get_categories()
    if not cats:
        await update.message.reply_text("Категории пока не настроены.")
        return
    await update.message.reply_text("🛍 Выберите категорию:", reply_markup=categories_keyboard(cats))

async def category_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    category_id = int(q.data.split(":")[1])
    products = await get_products(category_id)
    if not products:
        await q.message.reply_text("В этой категории пока нет товаров.")
        return
    for p in products:
        text = (f"📦 *{p['title']}*  ·  #{p['id']}\n"
                f"Категория: {p['category_name']}\n\n{p['description']}\n\n"
                f"💰 Цена: *{p['price']:.2f} ₽*\n"
                f"Статус: {'🟢 В наличии' if p['available'] else '🔴 Нет в наличии'}")
        markup = product_keyboard(p["id"]) if p["available"] else None
        if p["photo_file_id"]:
            await q.message.reply_photo(p["photo_file_id"], caption=text, parse_mode="Markdown", reply_markup=markup)
        else:
            await q.message.reply_text(text, parse_mode="Markdown", reply_markup=markup)

async def product_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    pid = int(q.data.split(":")[1])
    p = await get_product(pid)
    if not p:
        await q.message.reply_text("Товар не найден.")
        return
    if not p["available"]:
        await q.answer("Товар сейчас недоступен.", show_alert=True)
        return
    context.user_data["selected_product"] = pid
    await q.message.reply_text(f"Вы выбрали «{p['title']}». Нажмите «Купить» под карточкой товара.")
