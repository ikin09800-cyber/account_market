from telegram import InlineKeyboardMarkup, InlineKeyboardButton

def admin_menu():
    rows = [
        [("➕ Добавить товар","adm:add"),("📋 Все товары","adm:products")],
        [("📦 Все заявки","adm:orders"),("🔎 Поиск заявки","adm:search")],
        [("📊 Статистика","adm:stats"),("⚙️ Настройки магазина","adm:settings")],
    ]
    return InlineKeyboardMarkup([[InlineKeyboardButton(t, callback_data=d) for t,d in row] for row in rows])

def product_actions(pid, available):
    toggle = ("🚫 Снять с продажи" if available else "✅ Вернуть в продажу")
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✏️ Изменить", callback_data=f"edit:{pid}"),
         InlineKeyboardButton("💰 Цена", callback_data=f"price:{pid}")],
        [InlineKeyboardButton(toggle, callback_data=f"toggle:{pid}"),
         InlineKeyboardButton("🗑 Удалить", callback_data=f"delete:{pid}")]
    ])

def order_actions(oid):
    buttons = [
        [("💳 Отправить реквизиты / инструкции", f"ordmsg:{oid}")],
        [("🟡 Ожидает оплаты", f"status:{oid}:awaiting_payment")],
        [("🔵 Оплата проверяется", f"status:{oid}:checking")],
        [("✅ Оплата подтверждена", f"status:{oid}:paid")],
        [("🟢 Завершить заказ", f"status:{oid}:completed")],
        [("❌ Отменить заявку", f"status:{oid}:cancelled")],
    ]
    return InlineKeyboardMarkup([[InlineKeyboardButton(t, callback_data=d)] for row in buttons for t,d in row])
