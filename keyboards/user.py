from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu():
    return ReplyKeyboardMarkup(
        [["🛍 Смотреть каталог"], ["📦 Мои заявки"], ["💬 Поддержка", "ℹ️ Как купить"]],
        resize_keyboard=True
    )

def categories_keyboard(categories):
    rows = [[InlineKeyboardButton(row["name"], callback_data=f"cat:{row['id']}")]
            for row in categories]
    return InlineKeyboardMarkup(rows)

def product_keyboard(product_id):
    return InlineKeyboardMarkup([[InlineKeyboardButton("🛒 Купить", callback_data=f"buy:{product_id}")]])

def order_list_keyboard(orders):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"Заявка #{o['id']} · {o['product_title'][:24]} · {o['status']}",
                              callback_data=f"myorder:{o['id']}")]
        for o in orders
    ])
