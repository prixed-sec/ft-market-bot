from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, LabeledPrice
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_ID
from database import get_user, set_ban
from keyboards import main_menu

router = Router()

class ReportState(StatesGroup):
    waiting_proof = State()

@router.message(F.text.contains("Жалоба"))
async def start_report(message: Message, state: FSMContext):
    await state.set_state(ReportState.waiting_proof)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_report")]
    ])
    await message.answer(
        "🚨 <b>Подача жалобы на скам / нарушение</b>\n\n"
        "Опиши ситуацию одним сообщением:\n"
        "1. Юзернейм нарушителя (`@username`)\n"
        "2. Что произошло\n"
        "3. Ссылка на видеооткат (YouTube, Imgur или ТГ-канал)\n\n"
        "<i>Жалобы без видеоотката отклоняются!</i>",
        reply_markup=kb,
        parse_mode="HTML"
    )

@router.callback_query(F.data == "cancel_report")
async def cancel_report(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Отправка жалобы отменена.")
    await callback.answer()

@router.message(ReportState.waiting_proof)
async def process_report(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    admin_text = (
        f"🚨 <b>НОВАЯ ЖАЛОБА НА БИРЖЕ!</b>\n\n"
        f"👤 От кого: @{message.from_user.username} (ID: <code>{message.from_user.id}</code>)\n"
        f"📄 Текст и пруфы:\n{message.text}\n\n"
        f"<i>Чтобы забанить нарушителя, узнай его ID и введи /ban ID</i>"
    )
    await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
    await message.answer(
        "✅ <b>Жалоба отправлена администрации!</b>\nМы проверим откат и примем меры.",
        reply_markup=main_menu(),
        parse_mode="HTML"
    )

# --- ПЛАТНЫЙ РАЗБАН ЗА 150 STARS ---
@router.message(Command("unban"))
async def buy_unban_cmd(message: Message):
    user = await get_user(message.from_user.id)
    if not user or not user["is_banned"]:
        await message.answer("✅ Ты не забанен на бирже!")
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔓 Купить разбан за 150 Stars", callback_data="pay_unban_stars")]
    ])
    await message.answer(
        "⛔ <b>Твой аккаунт заблокирован за нарушение правил.</b>\n\n"
        "Ты можешь выкупить амнистию и вернуть доступ к бирже за <b>150 Telegram Stars</b>.",
        reply_markup=kb,
        parse_mode="HTML"
    )

@router.callback_query(F.data == "pay_unban_stars")
async def send_unban_invoice(callback: CallbackQuery):
    await callback.message.answer_invoice(
        title="Платный разбан на FT Market",
        description="Снятие блокировки аккаунта и возврат доступа к созданию объявлений.",
        payload="unban_account",
        currency="XTR",
        prices=[LabeledPrice(label="Разбан аккаунта", amount=150)]
    )
    await callback.answer()
