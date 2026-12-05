from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from keyboards import main_menu, categories_kb
from database import add_user, get_user, add_ad, get_ads_by_category, count_user_ads

router = Router()

class CreateAd(StatesGroup):
    category = State()
    title = State()
    description = State()
    price = State()

def build_ad_card(ads, cat: str, index: int):
    ad = ads[index]
    total = len(ads)
    badge = "✅ VIP" if ad["is_vip"] else "👤 Игрок"
    
    text = (
        f"🔹 <b>{ad['title']}</b>\n\n"
        f"📄 {ad['description']}\n\n"
        f"💰 Цена / Условия: <b>{ad['price']}</b>\n"
        f"👨‍💼 Автор: {badge} | ⭐ {ad['rating']} (Сделок: {ad['deals_count']})\n"
        f"<i>Лот {index + 1} из {total}</i>"
    )
    
    buttons = [
        [InlineKeyboardButton(text="💬 Написать автору", callback_data=f"chat_ad_{ad['id']}")]
    ]
    
    nav_row = []
    if index > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"page_{cat}_{index - 1}"))
    if index < total - 1:
        nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"page_{cat}_{index + 1}"))
    if nav_row:
        buttons.append(nav_row)
        
    buttons.append([InlineKeyboardButton(text="🔙 К отделам биржи", callback_data="back_to_cats")])
    return text, InlineKeyboardMarkup(inline_keyboard=buttons)

@router.callback_query(F.data == "back_to_cats")
async def back_to_categories(callback: CallbackQuery):
    await callback.message.edit_text("Выбери нужный отдел биржи:", reply_markup=categories_kb())
    await callback.answer()

@router.callback_query(F.data.startswith("cat_"))
async def category_selected(callback: CallbackQuery):
    cat = callback.data.split("_")[1]
    ads = await get_ads_by_category(cat)
    
    if not ads:
        back_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 К отделам биржи", callback_data="back_to_cats")]
        ])
        await callback.message.edit_text(
            "😔 В этом отделе пока нет активных предложений. Стань первым!",
            reply_markup=back_kb
        )
        await callback.answer()
        return

    text, kb = build_ad_card(ads, cat, 0)
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data.startswith("page_"))
async def paginate_ads(callback: CallbackQuery):
    _, cat, idx_str = callback.data.split("_")
    index = int(idx_str)
    ads = await get_ads_by_category(cat)
    
    if not ads or index >= len(ads):
        await callback.answer("Объявление устарело", show_alert=True)
        return

    text, kb = build_ad_card(ads, cat, index)
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await callback.answer()

# ВОТ ЗДЕСЬ ИСПРАВЛЕНА КНОПКА СОЗДАНИЯ
@router.message(F.text == "➕ Создать объявление")
async def start_create_ad(message: Message, state: FSMContext):
    user = await get_user(message.from_user.id)
    if not user:
        await add_user(message.from_user.id, message.from_user.username or "Без юзернейма")
        user = await get_user(message.from_user.id)

    if user["is_banned"]:
        await message.answer("⛔ Ты забанен на бирже за нарушение правил.")
        return

    current_ads = await count_user_ads(message.from_user.id)
    limit = 10 if user["is_vip"] else 3

    if current_ads >= limit:
        await message.answer(
            f"⚠️ Достигнут лимит активных объявлений (<b>{current_ads}/{limit}</b>)!\n\n"
            "Удали старое в разделе <b>«📋 Мои объявления»</b> или купи <b>👑 VIP-статус за 50 ⭐</b>, чтобы размещать до 10 лотов сразу.",
            parse_mode="HTML"
        )
        return

    await state.set_state(CreateAd.category)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛠 Донат-команды (/fix, /enchant)", callback_data="newad_commands")],
        [InlineKeyboardButton(text="🎒 Продажа вещей и ресурсов", callback_data="newad_kits")],
        [InlineKeyboardButton(text="⚔️ Рейды и помощь в PvP", callback_data="newad_raids")],
        [InlineKeyboardButton(text="🏗 Стройка баз и ферм", callback_data="newad_build")],
        [InlineKeyboardButton(text="🧭 Координаты", callback_data="newad_res")],
        [InlineKeyboardButton(text="👥 Поиск тиммейтов и кланов", callback_data="newad_team")],
        [InlineKeyboardButton(text="✨ Другое / Уникальное", callback_data="newad_other")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_ad")]
    ])
    await message.answer("В какой отдел выставим твое предложение?", reply_markup=kb)

@router.callback_query(F.data == "cancel_ad")
async def cancel_ad(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Создание объявления отменено.")
    await callback.answer()

@router.callback_query(CreateAd.category, F.data.startswith("newad_"))
async def process_cat(callback: CallbackQuery, state: FSMContext):
    await state.update_data(category=callback.data.split("_")[1])
    await state.set_state(CreateAd.title)
    await callback.message.edit_text("✏️ Напиши <b>короткий заголовок</b> объявления:", parse_mode="HTML")
    await callback.answer()

@router.message(CreateAd.title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(CreateAd.description)
    await message.answer("📝 Опиши <b>подробности и условия</b>:", parse_mode="HTML")

@router.message(CreateAd.description)
async def process_desc(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(CreateAd.price)
    await message.answer("💰 Укажи <b>цену</b> (или напиши «Бесплатно / В тиму»):", parse_mode="HTML")

@router.message(CreateAd.price)
async def process_price(message: Message, state: FSMContext):
    data = await state.get_data()
    await add_ad(message.from_user.id, data["category"], data["title"], data["description"], message.text)
    await state.clear()
    await message.answer("✅ <b>Объявление опубликовано на бирже!</b>", reply_markup=main_menu(), parse_mode="HTML")
