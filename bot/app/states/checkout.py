from aiogram.fsm.state import State, StatesGroup


class CheckoutState(StatesGroup):
    waiting_name = State()
    waiting_phone = State()
