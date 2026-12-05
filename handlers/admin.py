import asyncio
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from config import ADMIN_ID
from database import get_stats, get_all_user_ids
from keyboards import main_menu

router = Router()

class BroadcastState(StatesGroup):
    waiting_message = State()

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    users_count, vip_count, ads_count, deals_count = await get_stats()
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Сделать рассылку", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="🔄 Обновить статистику", callback_data="admin_refresh")]
    ])
    
    text = (
        "🛠 <b>Админ-панель FT Market</b>\n\n"
        f"👥 Всего игроков в боте: <b>{users_count}</b>\n"
        f"👑 Активных VIP: <b>{vip_count}</b>\n"
        f"📢 Активных объявлений: <b>{ads_count}</b>\n"
        f"🤝 Завершённых сделок: <b>{deals_count}</b>\n\n"
        "<i>Команды модерации:</i>\n"
        "• <code>/givevip ID</code> — выдать VIP на 30 дней\n"
        "• <code>/ban ID</code> — забанить скамера"
    )
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data == "admin_refresh")
async def refresh_stats(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    users_count, vip_count, ads_count, deals_count = await get_stats()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Сделать рассылку", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="🔄 Обновить статистику", callback_data="admin_refresh")]
    ])
    text = (
        "🛠 <b>Админ-панель FT Market</b>\n\n"
        f"👥 Всего игроков в боте: <b>{users_count}</b>\n"
        f"👑 Активных VIP: <b>{vip_count}</b>\n"
        f"📢 Активных объявлений: <b>{ads_count}</b>\n"
        f"🤝 Завершённых сделок: <b>{deals_count}</b>\n\n"
        "<i>Команды модерации:</i>\n"
        "• <code>/givevip ID</code> — выдать VIP на 30 дней\n"
        "• <code>/ban ID</code> — забанить скамера"
    )
    try:
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    except Exception:
        pass
    await callback.answer("Статистика обновлена!")

@router.callback_query(F.data == "admin_broadcast")
async def start_broadcast(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return

    await state.set_state(BroadcastState.waiting_message)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_broadcast")]
    ])
    await callback.message.edit_text(
        "📢 <b>Рассылка всем игрокам</b>\n\n"
        "Отправь текст (или фото с подписью), который получат все пользователи бота:",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "cancel_broadcast")
async def cancel_broadcast(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Рассылка отменена.")
    await callback.message.answer("Возвращаемся в меню:", reply_markup=main_menu())
    await callback.answer()

@router.message(BroadcastState.waiting_message)
async def process_broadcast(message: Message, state: FSMContext, bot: Bot):
    if message.from_user.id != ADMIN_ID:
        return

    await state.clear()
    user_ids = await get_all_user_ids()
    
    status_msg = await message.answer(f"⏳ Начинаю рассылку для <b>{len(user_ids)}</b> чел...", parse_mode="HTML")
    
    sent = 0
    for uid in user_ids:
        try:
            await message.copy_to(chat_id=uid)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            pass

    await status_msg.edit_text(f"✅ <b>Рассылка завершена!</b>\nДоставлено: <b>{sent} из {len(user_ids)}</b>.", parse_mode="HTML")
    await message.answer("Главное меню:", reply_markup=main_menu())
