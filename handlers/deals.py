from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from database import (
    add_user, get_user, get_ad_by_id, get_active_deal,
    create_deal, close_deal, complete_deal_with_rating
)
from keyboards import main_menu, buyer_chat_kb, seller_chat_kb

router = Router()

def get_chat_inline_kb(is_buyer: bool) -> InlineKeyboardMarkup:
    if is_buyer:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ Услуга выполнена", callback_data="deal_finish_inline")],
            [InlineKeyboardButton(text="❌ Закрыть диалог", callback_data="deal_cancel_inline")]
        ])
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Закрыть диалог", callback_data="deal_cancel_inline")]
    ])

@router.callback_query(F.data.startswith("chat_ad_"))
async def start_deal_chat(callback: CallbackQuery, bot: Bot):
    ad_id = int(callback.data.split("_")[2])
    buyer_id = callback.from_user.id

    buyer = await get_user(buyer_id)
    if not buyer:
        await add_user(buyer_id, callback.from_user.username or "Без юзернейма")
        buyer = await get_user(buyer_id)

    if buyer["is_banned"]:
        await callback.answer("⛔ Ты забанен на бирже.", show_alert=True)
        return

    ad = await get_ad_by_id(ad_id)
    if not ad or not ad["is_active"]:
        await callback.answer("😔 Это объявление уже снято с биржи.", show_alert=True)
        return

    seller_id = ad["user_id"]
    if buyer_id == seller_id:
        await callback.answer("😅 Нельзя написать самому себе!", show_alert=True)
        return

    if await get_active_deal(buyer_id):
        await callback.answer("⚠️ У тебя уже открыт диалог! Сначала заверши или закрой его.", show_alert=True)
        return

    if await get_active_deal(seller_id):
        await callback.answer("⏳ Продавец сейчас общается с другим покупателем. Попробуй через пару минут!", show_alert=True)
        return

    await create_deal(ad_id, buyer_id, seller_id)

    await callback.message.answer(
        f"💬 <b>Диалог с продавцом открыт!</b>\n"
        f"Лот: <b>{ad['title']}</b> ({ad['price']})\n\n"
        f"Пиши сообщения прямо сюда — бот передаст их продавцу. Договоритесь об анархии и никах в игре.\n"
        f"<i>⚠️ Не забудь включить запись экрана (откат) перед передачей вещей!</i>",
        reply_markup=buyer_chat_kb(),
        parse_mode="HTML"
    )

    try:
        await bot.send_message(
            seller_id,
            f"🔔 <b>Новый покупатель по твоему объявлению!</b>\n"
            f"Лот: <b>{ad['title']}</b> ({ad['price']})\n\n"
            f"Отвечай прямо в этот чат — бот перешлёт сообщения покупателю.",
            reply_markup=seller_chat_kb(),
            parse_mode="HTML"
        )
    except Exception:
        pass

    await callback.answer()

# --- ЗАКРЫТИЕ ДИАЛОГА (ЧЕРЕЗ НИЖНЮЮ КНОПКУ ИЛИ ИНЛАЙН) ---
async def do_cancel_chat(user_id: int, message_obj: Message, bot: Bot):
    deal = await get_active_deal(user_id)
    if not deal:
        await message_obj.answer("У тебя нет открытых диалогов.", reply_markup=main_menu())
        return

    await close_deal(deal["id"])
    other_id = deal["seller_id"] if user_id == deal["buyer_id"] else deal["buyer_id"]

    await message_obj.answer("❌ Диалог закрыт.", reply_markup=main_menu())
    try:
        await bot.send_message(other_id, "ℹ️ Собеседник закрыл диалог.", reply_markup=main_menu())
    except Exception:
        pass

@router.message(F.text == "❌ Закрыть диалог")
async def cancel_chat_msg(message: Message, bot: Bot):
    await do_cancel_chat(message.from_user.id, message, bot)

@router.callback_query(F.data == "deal_cancel_inline")
async def cancel_chat_inline(callback: CallbackQuery, bot: Bot):
    await do_cancel_chat(callback.from_user.id, callback.message, bot)
    await callback.answer()

# --- ЗАВЕРШЕНИЕ УСЛУГИ (ЧЕРЕЗ НИЖНЮЮ КНОПКУ ИЛИ ИНЛАЙН) ---
async def do_finish_deal(user_id: int, message_obj: Message):
    deal = await get_active_deal(user_id)
    if not deal or user_id != deal["buyer_id"]:
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="1 ⭐", callback_data=f"rate_{deal['id']}_{deal['seller_id']}_1"),
            InlineKeyboardButton(text="2 ⭐", callback_data=f"rate_{deal['id']}_{deal['seller_id']}_2"),
            InlineKeyboardButton(text="3 ⭐", callback_data=f"rate_{deal['id']}_{deal['seller_id']}_3"),
            InlineKeyboardButton(text="4 ⭐", callback_data=f"rate_{deal['id']}_{deal['seller_id']}_4"),
            InlineKeyboardButton(text="5 ⭐", callback_data=f"rate_{deal['id']}_{deal['seller_id']}_5"),
        ]
    ])
    await message_obj.answer(
        "🎉 Отлично! Оцени работу продавца от 1 до 5 звёзд, чтобы завершить:",
        reply_markup=kb
    )

@router.message(F.text == "✅ Услуга выполнена")
async def finish_deal_msg(message: Message):
    await do_finish_deal(message.from_user.id, message)

@router.callback_query(F.data == "deal_finish_inline")
async def finish_deal_inline(callback: CallbackQuery):
    await do_finish_deal(callback.from_user.id, callback.message)
    await callback.answer()

@router.callback_query(F.data.startswith("rate_"))
async def process_rating(callback: CallbackQuery, bot: Bot):
    _, deal_id_str, seller_id_str, stars_str = callback.data.split("_")
    deal_id = int(deal_id_str)
    seller_id = int(seller_id_str)
    stars = int(stars_str)

    await complete_deal_with_rating(deal_id, seller_id, stars)
    await callback.message.edit_text(f"✅ Спасибо! Ты поставил оценку <b>{stars} ⭐</b>.", parse_mode="HTML")
    await callback.message.answer("Возвращаемся в главное меню:", reply_markup=main_menu())

    try:
        await bot.send_message(
            seller_id,
            f"🎉 <b>Покупатель подтвердил выполнение услуги!</b>\n"
            f"Тебе начислено <b>+1 к сделкам</b> и оценка <b>{stars} ⭐</b>.",
            reply_markup=main_menu(),
            parse_mode="HTML"
        )
    except Exception:
        pass
    await callback.answer()

# --- ПЕРЕСЫЛКА СООБЩЕНИЙ ВНУТРИ ДИАЛОГА ---
@router.message(F.text, ~F.text.in_({"🛒 Биржа услуг", "➕ Создать объявление", "📋 Мои объявления", "👤 Мой профиль", "👑 VIP-статус / Stars", "🚨 Жалоба / Откат", "📜 Правила и Откаты", "✅ Услуга выполнена", "❌ Закрыть диалог"}))
async def relay_chat_message(message: Message, bot: Bot):
    deal = await get_active_deal(message.from_user.id)
    if not deal:
        return

    is_buyer = (message.from_user.id == deal["buyer_id"])
    target_id = deal["seller_id"] if is_buyer else deal["buyer_id"]
    sender_label = "💬 <b>Покупатель:</b>" if is_buyer else "💬 <b>Продавец:</b>"
    
    # Отправляем собеседнику сообщение сразу с инлайн-кнопками управления для НЕГО
    target_is_buyer = not is_buyer

    try:
        await bot.send_message(
            target_id,
            f"{sender_label}\n{message.text}",
            reply_markup=get_chat_inline_kb(target_is_buyer),
            parse_mode="HTML"
        )
    except Exception:
        await message.answer("⚠️ Не удалось доставить сообщение (возможно, собеседник заблокировал бота).")

# --- ПЕРЕСЫЛКА СКРИНШОТОВ / ФОТО ВНУТРИ ДИАЛОГА ---
@router.message(F.photo)
async def relay_chat_photo(message: Message, bot: Bot):
    deal = await get_active_deal(message.from_user.id)
    if not deal:
        return

    is_buyer = (message.from_user.id == deal["buyer_id"])
    target_id = deal["seller_id"] if is_buyer else deal["buyer_id"]
    sender_label = "📸 <b>Покупатель:</b>" if is_buyer else "📸 <b>Продавец:</b>"
    target_is_buyer = not is_buyer

    caption_text = f"{sender_label}\n{message.caption}" if message.caption else sender_label
    photo_id = message.photo[-1].file_id

    try:
        await bot.send_photo(
            target_id,
            photo=photo_id,
            caption=caption_text,
            reply_markup=get_chat_inline_kb(target_is_buyer),
            parse_mode="HTML"
        )
    except Exception:
        await message.answer("⚠️ Не удалось доставить фото (возможно, собеседник заблокировал бота).")
