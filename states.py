from aiogram.fsm.state import StatesGroup, State

class UserStates(StatesGroup):
    choosing_action = State()
    entering_product_code = State()
    adding_to_cart = State()
    entering_order_address = State()
    adding_product_name = State()
    adding_product_description = State()
    adding_product_price = State()
    adding_product_code = State()
    adding_product_photo = State()
    entering_address = State()
    choosing_delivery = State()  



class AddProduct(StatesGroup):
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_code = State()
    waiting_photo = State()




class UpdateProduct(StatesGroup):
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_code = State()
    waiting_photo = State()