from aiogram.fsm.state import State, StatesGroup


class OrderStates(StatesGroup):
    choosing_type = State()
    entering_description = State()
    entering_budget = State()
    confirming = State()
