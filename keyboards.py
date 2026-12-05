from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🛒 Биржа услуг"), KeyboardButton(text="➕ Создать объявление")],
            [KeyboardButton(text="📋 Мои объявления"), KeyboardButton(text="👤 Мой профиль")],
            [KeyboardButton(text="👑 VIP-статус / Stars"), KeyboardButton(text="🚨 Жалоба / Откат")],
            [KeyboardButton(text="🤝 Реферальная программа"), KeyboardButton(text="📜 Правила и Откаты")]
        ],
        resize_keyboard=True
    )

def categories_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🛠 Донат-команды (/fix, /enchant)", callback_data="cat_commands")],
            [InlineKeyboardButton(text="🎒 Продажа вещей и ресурсов", callback_data="cat_kits")],
            [InlineKeyboardButton(text="⚔️ Рейды и помощь в PvP", callback_data="cat_raids")],
            [InlineKeyboardButton(text="🏗 Стройка баз и ферм", callback_data="cat_build")],
            [InlineKeyboardButton(text="🧭 Координаты", callback_data="cat_res")],
            [InlineKeyboardButton(text="👥 Поиск тиммейтов и кланов", callback_data="cat_team")],
            [InlineKeyboardButton(text="✨ Другое / Уникальное", callback_data="cat_other")]
        ]
    )

def buyer_chat_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ Услуга выполнена")],
            [KeyboardButton(text="❌ Закрыть диалог")]
        ],
        resize_keyboard=True
    )

def seller_chat_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Закрыть диалог")]
        ],
        resize_keyboard=True
    )
