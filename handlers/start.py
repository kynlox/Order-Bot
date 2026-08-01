from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from keyboards import order_type_keyboard, start_keyboard
from states import OrderStates

router = Router()

START_TEXT = (
    "👋 Привет! Это бот для заявок на разработку.\n\n"
    "Помогу быстро оформить задачу — отвечу тебе сразу, \n"
    "как только гляну заявку."
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    if await state.get_state() is not None:
        await state.clear()
        await message.answer("⏹️ Заполнение заявки сброшено.")
    await message.answer(START_TEXT, reply_markup=start_keyboard())


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    if await state.get_state() is None:
        await message.answer("У тебя нет активной заявки 🤷")
        return
    await state.clear()
    await message.answer(
        "Окей, заявка отменена. Если что — просто нажми /start заново."
    )


@router.callback_query(F.data == "start_order")
async def callback_start_order(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await state.set_state(OrderStates.choosing_type)
    await callback.message.edit_text(
        "Что нужно сделать?", reply_markup=order_type_keyboard()
    )
