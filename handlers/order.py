from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMIN_ID
from database import save_order
from keyboards import budget_keyboard, confirm_keyboard, order_type_keyboard
from states import OrderStates

router = Router()

ORDER_TYPES = {
    "type_bot": "Бот",
    "type_automation": "Автоматизация",
    "type_desktop": "Десктоп-приложение",
    "type_other": "Другое",
}

MIN_DESCRIPTION_LENGTH = 10


async def _show_summary(message: Message, data: dict) -> None:
    await message.answer(
        "Проверь, всё верно?\n\n"
        f"Тип: {data['order_type']}\n"
        f"Описание: {data['description']}\n"
        f"Бюджет/сроки: {data['budget']}",
        reply_markup=confirm_keyboard(),
    )


@router.callback_query(OrderStates.choosing_type, F.data.in_(ORDER_TYPES.keys()))
async def choose_type(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.update_data(order_type=ORDER_TYPES[callback.data])
    await state.set_state(OrderStates.entering_description)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        "Опиши задачу в свободной форме — что нужно, для чего, \n"
        "какие есть пожелания. Можно коротко, главное — суть."
    )


@router.callback_query(OrderStates.choosing_type)
async def unexpected_type(callback: CallbackQuery) -> None:
    await callback.answer("Выбери один из вариантов выше.", show_alert=False)


@router.message(OrderStates.choosing_type)
async def type_not_callback(message: Message) -> None:
    await message.answer(
        "Выбери тип задачи кнопкой ниже 👇",
        reply_markup=order_type_keyboard(),
    )


@router.message(OrderStates.entering_description, F.text)
async def enter_description(message: Message, state: FSMContext) -> None:
    description = message.text.strip()
    if len(description) < MIN_DESCRIPTION_LENGTH:
        await message.answer(
            f"Слишком коротко — напиши чуть подробнее (минимум "
            f"{MIN_DESCRIPTION_LENGTH} символов), чтобы я понял суть задачи."
        )
        return

    await state.update_data(description=description)
    await state.set_state(OrderStates.entering_budget)
    await message.answer(
        "Есть бюджет или сроки, которые стоит учитывать? \n"
        "Можно пропустить этот шаг.",
        reply_markup=budget_keyboard(),
    )


@router.message(OrderStates.entering_description)
async def enter_description_non_text(message: Message) -> None:
    await message.answer("Пожалуйста, опиши задачу текстовым сообщением.")


@router.message(OrderStates.entering_budget, F.text)
async def enter_budget(message: Message, state: FSMContext) -> None:
    budget = message.text.strip() or "Не указано"
    await state.update_data(budget=budget)
    await state.set_state(OrderStates.confirming)
    data = await state.get_data()
    await _show_summary(message, data)


@router.callback_query(OrderStates.entering_budget, F.data == "skip_budget")
async def skip_budget(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.update_data(budget="Не указано")
    await state.set_state(OrderStates.confirming)
    await callback.message.edit_reply_markup(reply_markup=None)
    data = await state.get_data()
    await _show_summary(callback.message, data)


@router.message(OrderStates.entering_budget)
async def enter_budget_non_text(message: Message) -> None:
    await message.answer(
        "Пришли бюджет/сроки текстом или нажми «Пропустить».",
        reply_markup=budget_keyboard(),
    )


@router.callback_query(OrderStates.confirming, F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    data = await state.get_data()
    user = callback.from_user

    await callback.message.edit_reply_markup(reply_markup=None)

    await save_order(
        user_id=user.id,
        username=user.username,
        order_type=data["order_type"],
        description=data["description"],
        budget=data["budget"],
    )

    if ADMIN_ID:
        username = user.username or "—"
        try:
            await callback.bot.send_message(
                ADMIN_ID,
                "📥 Новая заявка\n\n"
                f"От: @{username} (id: {user.id})\n"
                f"Тип: {data['order_type']}\n"
                f"Описание: {data['description']}\n"
                f"Бюджет/сроки: {data['budget']}",
            )
        except Exception as exc:
            print(f"[!] Не удалось отправить заявку админу: {exc}")
    else:
        print("[!] ADMIN_ID не задан — заявка сохранена, но админу не отправлена")

    await state.clear()
    await callback.message.answer("Спасибо! Заявка принята, свяжусь с тобой в течение дня 🙌")


@router.callback_query(OrderStates.confirming, F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        "Окей, заявка отменена. Если что — просто нажми /start заново."
    )


@router.callback_query(OrderStates.confirming)
async def unexpected_in_confirm(callback: CallbackQuery) -> None:
    await callback.answer("Нажми «Подтвердить» или «Отменить».", show_alert=False)
