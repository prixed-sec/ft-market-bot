from datetime import datetime
from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command, CommandObject
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    LabeledPrice, PreCheckoutQuery
)
from keyboards import main_menu, categories_kb
from database import (
    add_user, get_user, set_vip, set_ban,
    count_user_ads, get_user_ads, delete_ad, boost_ad
)
from config import ADMIN_ID

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, bot: Bot):
    referrer_id = 0
    if command.args and command.args.isdigit():
        referrer_id = int(command.args)

    is_new, ref_count, reward_given = await add_user(
        message.from_user.id,
        message.from_user.username or "Без юзернейма",
        referrer_id
    )

    if is_new and referrer_id and referrer_id != message.from_user.id:
        try:
            if reward_given:
                await set_vip(referrer_id, 7)
                await bot.send_message(
                    referrer_id,
                    f"🎉 <b>По твоей ссылке зашёл 5-й друг ({ref_count} реф.)!</b>\n"
                    f"В награду тебе выдан <b>👑 VIP-статус на 7 дней</b>!",
                    parse_mode="HTML"
                )
            else:
                await bot.send_message(
                    referrer_id,
                    f"👤 <b>Новый реферал!</b> По твоей ссылке зарегистрировался игрок.\n"
                    f"Всего приглашено: <b>{ref_count}</b> (до награды осталось: <b>{5 - (ref_count % 5)}</b>).",
                    parse_mode="HTML"
                )
        except Exception:
            pass

    text = (
        f"👋 Дароу, <b>{message.from_user.first_name}</b>!\n\n"
        "Добро пожаловать на <b>FT Market</b> — биржу услуг по FunTime.\n"
        "Здесь можно заказать /fix, рейд, стройку или найти тиммейтов за игровую валюту.\n\n"
        "⚠️ <b>Важно:</b> Перед любой передачей вещей в игре включай запись экрана (откат). "
        "Скам и RMT (продажа за реал) = <b>перманентный бан</b>."
    )
    await message.answer(text, reply_markup=main_menu(), parse_mode="HTML")

@router.message(F.text == "🤝 Реферальная программа")
async def referral_handler(message: Message, bot: Bot):
    user = await get_user(message.from_user.id)
    if not user:
        await add_user(message.from_user.id, message.from_user.username or "Без юзернейма")
        user = await get_user(message.from_user.id)

    bot_info = await bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start={message.from_user.id}"
    ref_count = user["referrals_count"] or 0
    left = 5 - (ref_count % 5)

    text = (
        f"🤝 <b>Реферальная программа FT Market</b>\n\n"
        f"Приглашай друзей по своей ссылке и получай <b>👑 VIP-статус на 7 дней</b> за каждых <b>5 приглашённых игроков</b>!\n\n"
        f"👥 Приглашено друзей: <b>{ref_count}</b>\n"
        f"🎁 До следующей награды: <b>{left} чел.</b>\n\n"
        f"🔗 <b>Твоя ссылка (нажми, чтобы скопировать):</b>\n"
        f"<code>{ref_link}</code>"
    )
    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "🛒 Биржа услуг")
async def open_market(message: Message):
    await message.answer("Выбери нужный отдел биржи:", reply_markup=categories_kb())

@router.message(F.text == "👤 Мой профиль")
async def profile_handler(message: Message):
    user = await get_user(message.from_user.id)
    if not user:
        await add_user(message.from_user.id, message.from_user.username or "Без юзернейма")
        user = await get_user(message.from_user.id)

    active_ads = await count_user_ads(message.from_user.id)
    max_ads = 10 if user["is_vip"] else 3

    if user["is_vip"] and user["vip_until"] > 0:
        end_date = datetime.fromtimestamp(user["vip_until"]).strftime("%d.%m.%Y в %H:%M")
        vip_status = f"✅ Активен (до {end_date})"
    elif user["is_vip"]:
        vip_status = "✅ Активен (навсегда)"
    else:
        vip_status = "❌ Нет (до 3 лотов)"

    text = (
        f"👤 <b>Твой профиль на FT Market</b>\n\n"
        f"🆔 ID: <code>{user['user_id']}</code>\n"
        f"👑 VIP-статус: <b>{vip_status}</b>\n"
        f"📢 Активных объявлений: <b>{active_ads} / {max_ads}</b>\n"
        f"🤝 Успешных сделок: <b>{user['deals_count']}</b>\n"
        f"⭐ Рейтинг: <b>{user['rating']}</b>\n"
        f"👥 Приглашено друзей: <b>{user['referrals_count'] or 0}</b>"
    )
    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "📋 Мои объявления")
async def my_ads_handler(message: Message):
    ads = await get_user_ads(message.from_user.id)
    if not ads:
        await message.answer("У тебя пока нет активных объявлений. Нажми <b>«➕ Создать объявление»</b>!", parse_mode="HTML")
        return

    await message.answer("📋 <b>Твои активные объявления:</b>", parse_mode="HTML")
    for ad in ads:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="🚀 В топ (15 ⭐)", callback_data=f"boost_{ad['id']}"),
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"delad_{ad['id']}")
        ]])
        text = f"🔹 <b>{ad['title']}</b>\n📄 {ad['description']}\n💰 Цена: <b>{ad['price']}</b>"
        await message.answer(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data.startswith("delad_"))
async def delete_my_ad(callback: CallbackQuery):
    ad_id = int(callback.data.split("_")[1])
    await delete_ad(ad_id, callback.from_user.id)
    await callback.message.edit_text("🗑 Объявление удалено с биржи.")
    await callback.answer()

@router.callback_query(F.data.startswith("boost_"))
async def buy_boost_stars(callback: CallbackQuery):
    ad_id = int(callback.data.split("_")[1])
    await callback.message.answer_invoice(
        title="Поднятие объявления в топ",
        description="Твой лот взлетит на 1-е место в своем разделе биржи!",
        payload=f"boost_ad_{ad_id}",
        currency="XTR",
        prices=[LabeledPrice(label="Поднятие в топ", amount=15)]
    )
    await callback.answer()

@router.message(F.text == "👑 VIP-статус / Stars")
async def vip_info_handler(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Купить / продлить VIP (50 Stars)", callback_data="buy_vip_stars")]
    ])
    text = (
        "👑 <b>VIP-статус на FT Market</b>\n\n"
        "• Твои объявления <b>всегда выше обычных игроков</b>\n"
        "• Галочка <b>✅ VIP</b> (доверие покупателей)\n"
        "• Лимит увеличен с 3 до <b>10 объявлений одновременно</b>\n\n"
        "💳 Цена: <b>50 Telegram Stars / 30 дней</b>"
    )
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data == "buy_vip_stars")
async def send_stars_invoice(callback: CallbackQuery):
    await callback.message.answer_invoice(
        title="VIP-статус на FT Market",
        description="Топ в поиске, галочка проверенного продавца и до 10 объявлений на 30 дней.",
        payload="vip_30_days",
        currency="XTR",
        prices=[LabeledPrice(label="VIP-статус (30 дней)", amount=50)]
    )
    await callback.answer()

@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    await query.answer(ok=True)

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    payload = message.successful_payment.invoice_payload
    if payload == "vip_30_days":
        await set_vip(message.from_user.id, 30)
        await message.answer("🎉 <b>Оплата прошла успешно!</b>\nVIP-статус активирован на <b>30 дней</b>!", parse_mode="HTML")
    elif payload.startswith("boost_ad_"):
        ad_id = int(payload.split("_")[2])
        await boost_ad(ad_id)
        await message.answer("🚀 <b>Объявление поднято в топ!</b>\nТеперь оно висит первым в своем отделе.", parse_mode="HTML")
    elif payload == "unban_account":
        await set_ban(message.from_user.id, 0)
        await message.answer("🔓 <b>Блокировка снята!</b> Больше не нарушай правила биржи.", parse_mode="HTML")

@router.message(Command("givevip"))
async def admin_give_vip(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        parts = message.text.split()
        target_id = int(parts[1])
        days = int(parts[2]) if len(parts) > 2 else 30
        await set_vip(target_id, days)
        await message.answer(f"✅ Выдал VIP пользователю <code>{target_id}</code> на <b>{days} дн.</b>", parse_mode="HTML")
    except Exception:
        await message.answer("Используй: <code>/givevip 123456789</code> (или <code>/givevip 123456789 30</code>)", parse_mode="HTML")

@router.message(Command("ban"))
async def admin_ban_user(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        target_id = int(message.text.split()[1])
        await set_ban(target_id, 1)
        await message.answer(f"🔨 Забанил скамера <code>{target_id}</code>", parse_mode="HTML")
    except Exception:
        await message.answer("Используй: <code>/ban 123456789</code>", parse_mode="HTML")

@router.message(F.text == "📜 Правила и Откаты")
async def rules_handler(message: Message):
    text = (
        "📜 <b>Правила безопасной сделки:</b>\n\n"
        "1. Все сделки проводятся <b>только за игровую валюту/ресы</b>.\n"
        "2. Всегда записывай видео (откат) с момента договоренности в боте до передачи лута.\n"
        "3. Жалобы без видеоотката арбитраж не рассматривает.\n"
        "4. Исполнители с галочкой ✅ имеют VIP-статус и высокий рейтинг доверия."
    )
    await message.answer(text, parse_mode="HTML")
