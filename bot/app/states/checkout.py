from aiogram.fsm.state import State, StatesGroup


class CheckoutStates(StatesGroup):
    waiting_full_name = State()
    waiting_address = State()
    confirm = State()
