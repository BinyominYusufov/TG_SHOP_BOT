import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.context import FSMContext
from classes import User, Product, MAIN_ADMIN_ID,Cart
from states import UserStates, AddProduct,UpdateProduct

TOKEN = "8490433495:AAGEN__bVgrGK5kLBXG18zGoegvWSiqE-AE"
bot = Bot(token=TOKEN)
dp = Dispatcher()

keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="/add_product"), KeyboardButton(text="/view_users")],
                [KeyboardButton(text="/view_orders"), KeyboardButton(text="/view_products")]
            ],
            resize_keyboard=True
)


@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user = User(
        message.from_user.id,
        message.from_user.username,
        f"{message.from_user.first_name} {message.from_user.last_name or ''}"
    )
    user.save()

    role = User.get_role(message.from_user.id)
    print("Telegram ID:", message.from_user.id, "Role:", role)

    if role == "admin":
        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="/add_product"), KeyboardButton(text="/view_users")],
                [KeyboardButton(text="/view_orders"), KeyboardButton(text="/view_products")]
            ],
            resize_keyboard=True
        )
        await message.answer("Hello Admin! Choose an action:", reply_markup=keyboard)
    else:
        keyboard = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="/search_code"),KeyboardButton(text="/view_products")],
                [KeyboardButton(text="/view_cart"),KeyboardButton(text='/my_orders')],
            ],
            resize_keyboard=True
        )
        await message.answer("Hello! Choose an action:", reply_markup=keyboard)

@dp.message(Command("add_admin"))
async def add_admin_command(message: types.Message):
    if message.from_user.id != MAIN_ADMIN_ID:
        await message.answer("You don't have permission to add admins!")
        return

    args = message.get_args()
    if not args:
        await message.answer("Please provide a username: /add_admin username")
        return

    User.make_admin(args.strip("@"))
    await message.answer(f"User @{args} is now an admin!")

@dp.message(Command("add_product"))
async def add_product_start(message: types.Message, state: FSMContext):
    await message.answer("Enter product name:")
    await state.set_state(AddProduct.waiting_name)

@dp.message(AddProduct.waiting_name)
async def add_product_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Enter product description:")
    await state.set_state(AddProduct.waiting_description)

@dp.message(AddProduct.waiting_description)
async def add_product_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("Enter product price:")
    await state.set_state(AddProduct.waiting_price)

@dp.message(AddProduct.waiting_price)
async def add_product_price(message: types.Message, state: FSMContext):
    try:
        price = float(message.text)
    except ValueError:
        await message.answer("Invalid price! Enter a number:")
        return
    await state.update_data(price=price)
    await message.answer("Enter product code:")
    await state.set_state(AddProduct.waiting_code)

@dp.message(AddProduct.waiting_code)
async def add_product_code(message: types.Message, state: FSMContext):
    existing_product = Product.get_by_code(message.text)
    if existing_product:
        await message.answer("⚠️ A product with this code already exists! Please enter a different code.")
        return

    await state.update_data(code=message.text)
    await message.answer("Send product photo:")
    await state.set_state(AddProduct.waiting_photo)

@dp.message(AddProduct.waiting_photo, F.photo)
async def add_product_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    file_id = message.photo[-1].file_id

    product = Product(
        title=data['name'],
        description=data['description'],
        price=data['price'],
        code=data['code'],
        photo_url=file_id
    )
    product.save()

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📝 Update", callback_data=f"update_{product.code}"),
                InlineKeyboardButton(text="❌ Delete", callback_data=f"delete_{product.code}")
            ]
        ]
    )

    await message.answer_photo(
        photo=product.photo_url,
        caption=f"{product.title}\n{product.description}\nPrice: {product.price}",
        reply_markup=kb
    )
    await message.answer("Product added successfully!")
    await state.clear()



@dp.message(Command("view_products"))
async def view_products(message: types.Message):
    role = User.get_role(message.from_user.id)
    products = Product.get_all()
    if not products:
        await message.answer("No products found!")
        return

    for p in products:
        photo_url = p[5] if len(p) > 5 else None

        if role == "admin":
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(text="📝 Update", callback_data=f"update_{p[0]}"),
                        InlineKeyboardButton(text="❌ Delete", callback_data=f"delete_{p[0]}")
                    ]
                ]
            )
        else:
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🛒 Add to Cart", callback_data=f"add_{p[4]}")]
                ]
            )

        if photo_url:
            await message.answer_photo(
                photo=photo_url,
                caption=f"{p[1]}\n{p[2]}\nPrice: {p[3]}",
                reply_markup=kb
            )
        else:
            await message.answer(
                text=f"{p[1]}\n{p[2]}\nPrice: {p[3]}",
                reply_markup=kb
            )





@dp.message(Command("search_code"))
async def search_product_start(message: types.Message, state: FSMContext):
    await message.answer("Enter product code:")
    await state.set_state(UserStates.entering_product_code)

@dp.message(UserStates.entering_product_code)
async def search_product_code(message: types.Message, state: FSMContext):
    product = Product.get_by_code(message.text)
    if not product:
        await message.answer("Product not found!")
        await state.clear()
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🛒 Add to Cart", callback_data=f"add_{product[4]}")]]
    )
    await message.answer_photo(
        photo=product[5],
        caption=f"{product[1]}\n{product[2]}\nPrice: {product[3]}",
        reply_markup=kb
    )
    await state.clear()


@dp.message(Command("view_users"))
async def view_users(message: types.Message):
    role = User.get_role(message.from_user.id)
    if role != "admin":
        await message.answer("❌ You don't have permission to view users!")
        return

    users = User.get_all_users()  
    if not users:
        await message.answer("No users found!")
        return

    text = "Registered Users:\n\n"
    for u in users:
        telegram_id, username, orders_count = u
        text += f"ID: {telegram_id}, Username: @{username}, Orders: {orders_count}\n"

    await message.answer(text)


@dp.message(Command("view_orders"))
async def view_orders(message: types.Message):
    orders = User.get_all_orders()
    if not orders:
        await message.answer("Заказы не найдены!")
        return

    for o in orders:
        order_id, username, items, total, status = o[:5]
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm_{order_id}"),
                    InlineKeyboardButton(text="🚚 В пути", callback_data=f"transit_{order_id}")
                ],
                [
                    InlineKeyboardButton(text="📍 В городе", callback_data=f"city_{order_id}"),
                    InlineKeyboardButton(text="📦 Доставлено", callback_data=f"delivered_{order_id}")
                ]
            ]
        )
        await message.answer(
            f"Пользователь: @{username}\nProducts: {items}\nSum: {total}$\nStatus: {status}",
            reply_markup=kb
        )





@dp.callback_query(lambda c: c.data and c.data.startswith('update_'))
async def update_product_callback(callback: types.CallbackQuery, state: FSMContext):
    product_id = int(callback.data.split('_')[1])
    product = Product.get_by_id(product_id)
    if not product:
        await callback.answer("Product not found!", show_alert=True)
        return

    await state.update_data(product_id=product_id)
    await callback.message.answer("Enter new product name:")
    await state.set_state(UpdateProduct.waiting_name)
    await callback.answer()


@dp.message(UpdateProduct.waiting_name)
async def update_product_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Enter new product description:")
    await state.set_state(UpdateProduct.waiting_description)
@dp.message(UpdateProduct.waiting_description)
async def update_product_description(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("Enter new product price:")
    await state.set_state(UpdateProduct.waiting_price)
@dp.message(UpdateProduct.waiting_price)
async def update_product_price(message: types.Message, state: FSMContext):
    try:
        price = float(message.text)
    except ValueError:
        await message.answer("Invalid price! Enter a number:")
        return
    await state.update_data(price=price)
    await message.answer("Enter new product code:")
    await state.set_state(UpdateProduct.waiting_code)
@dp.message(UpdateProduct.waiting_code)
async def update_product_code(message: types.Message, state: FSMContext):
    await state.update_data(code=message.text)
    await message.answer("Send new product photo:")
    await state.set_state(UpdateProduct.waiting_photo)
@dp.message(UpdateProduct.waiting_photo, F.photo)
async def update_product_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()
    file_id = message.photo[-1].file_id
    product_id = data['product_id']
    Product.update(product_id, 
                   title=data['name'],
                   description=data['description'],
                   price=data['price'],
                   code=data['code'],
                   photo_url=file_id)
    await message.answer("Product updated successfully!",reply_markup=keyboard)
    await state.clear()


@dp.callback_query(lambda c: c.data and c.data.startswith('delete_'))
async def delete_product_callback(callback: types.CallbackQuery):
    product_id = int(callback.data.split('_')[1])
    Product.delete(product_id) 
    await callback.message.delete() 
    await callback.answer("Product deleted successfully!", show_alert=True)


@dp.message(Command("view_cart"))
async def view_cart(message: types.Message):
    telegram_id = message.from_user.id
    items = Cart.get_user_cart(telegram_id)

    if not items:
        await message.answer("🛒 Your cart is empty.")
        return

    total = 0
    for item in items:
        cart_id, title, price, quantity = item
        total += float(price) * quantity

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text = "➖", callback_data=f"minus_{cart_id}"),
                InlineKeyboardButton(text = f"{quantity}", callback_data="none"),
                InlineKeyboardButton(text = "➕", callback_data=f"plus_{cart_id}")
            ],
            [
                InlineKeyboardButton(text = "🗑 Remove", callback_data=f"remove_{cart_id}")
            ]
        ])
        await message.answer(
            f"📦 <b>{title}</b>\n💰 Price: {price}$\n📊 Quantity: {quantity}",
            parse_mode="HTML",
            reply_markup=kb
        )

    confirm_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text = "✅ Place Order", callback_data="confirm_order")]
    ])
    await message.answer(f"💵 <b>Total:</b> {total}$", parse_mode="HTML", reply_markup=confirm_kb)


@dp.callback_query(lambda c: c.data.startswith(("plus_", "minus_", "remove_")))
async def update_cart(callback: types.CallbackQuery):
    action, cart_id = callback.data.split("_")
    cart_id = int(cart_id)

    if action == "plus":
        Cart.increase_quantity(cart_id)
    elif action == "minus":
        Cart.decrease_quantity(cart_id)
    elif action == "remove":
        Cart.remove_item(cart_id)

    await callback.answer("✅ Cart updated!", show_alert=False)
    await callback.message.delete()

@dp.callback_query(lambda c: c.data == "confirm_order")
async def confirm_order(callback: types.CallbackQuery, state: FSMContext):
    telegram_id = callback.from_user.id
    items = Cart.get_user_cart(telegram_id)

    if not items:
        await callback.message.answer("🛒 Your cart is empty.")
        await callback.answer()
        return

    delivery_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚚 Delivery", callback_data="delivery")],
        [InlineKeyboardButton(text="🏬 Pickup", callback_data="pickup")]
    ])
    await state.set_state(UserStates.choosing_delivery)
    await callback.message.answer("Choose delivery method:", reply_markup=delivery_kb)
    await callback.answer()



@dp.message(Command("place_order"))
async def place_order_start(message: types.Message, state: FSMContext):
    telegram_id = message.from_user.id
    items = Cart.get_user_cart(telegram_id)

    if not items:
        await message.answer("🛒 Your cart is empty.")
        return

    total = sum(float(p[2]) * p[3] for p in items)
    text = "🛒 Your Order:\n\n"
    for item in items:
        cart_id, title, price, quantity = item
        text += f"📦 {title} — {quantity} pcs — {price}$ each\n"

    text += f"\n💵 <b>Total: {total}$</b>"

    delivery_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚚 Delivery", callback_data="delivery")],
        [InlineKeyboardButton(text="🏬 Pickup", callback_data="pickup")]
    ])
    
    await message.answer(text, parse_mode="HTML", reply_markup=delivery_kb)
    await state.set_state(UserStates.choosing_delivery) 


@dp.callback_query(lambda c: c.data in ["delivery", "pickup"])
async def choose_delivery(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    current_state = await state.get_state()
    if current_state != UserStates.choosing_delivery:
        await callback.answer("⚠️ You cannot choose delivery right now.", show_alert=True)
        return

    method = callback.data
    await state.update_data(delivery_method=method)

    if method == "delivery":
        await callback.message.answer("Please enter your delivery address:")
        await state.set_state(UserStates.entering_address)
    else: 
        order_id = Cart.confirm_order(callback.from_user.id)
        if order_id:
            await callback.message.answer("✅ Your order for pickup has been successfully placed!")
            await bot.send_message(MAIN_ADMIN_ID, f"New pickup order #{order_id} placed by @{callback.from_user.username}.")
        else:
            await callback.message.answer("⚠️ Cart is empty or an error occurred.")
        await state.clear()

    await callback.answer()


@dp.message(UserStates.entering_address)
async def enter_address(message: types.Message, state: FSMContext):
    data = await state.get_data()
    address = message.text
    await state.update_data(address=address)

    order_id = Cart.confirm_order(message.from_user.id)

    if order_id:
        await message.answer(f"✅ Your order has been successfully placed!\n📍 Delivery Address: {address}")
        await bot.send_message(MAIN_ADMIN_ID, f"New delivery order #{order_id} from @{message.from_user.username}.\nAddress: {address}")
    else:
        await message.answer("⚠️ Cart is empty or an error occurred.")

    await state.clear()


@dp.callback_query(lambda c: c.data.startswith("add_"))
async def add_to_cart_callback(callback: types.CallbackQuery):
    product_code = callback.data.split("_")[1]
    product = Product.get_by_code(product_code)

    if not product:
        await callback.answer("❌ Product not found!", show_alert=True)
        return

    Cart.add_to_cart(callback.from_user.id, product[0])

    await callback.answer(f"✅ {product[1]} added to your cart!", show_alert=True)

@dp.message(Command("my_orders"))
async def my_orders(message: types.Message):
    telegram_id = message.from_user.id
    orders = User.get_orders_by_user(telegram_id)
    
    if not orders:
        await message.answer("You haven't placed any orders yet.")
        return

    text = "Your order history::\n\n"
    for o in orders:
        text += f"Order: #{o[0]}: {o[2]} — {o[3]}$ — Status: {o[4]}\n"
    
    await message.answer(text)


@dp.callback_query(lambda c: "_" in c.data)
async def process_order_callback(callback: types.CallbackQuery):
    parts = callback.data.split("_")
    if len(parts) != 2:
        await callback.answer("Invalid callback data!", show_alert=True)
        return

    action, order_id_str = parts

    try:
        order_id = int(order_id_str)
    except ValueError:
        await callback.answer("Invalid order ID!", show_alert=True)
        return

    if action == "order":
        new_status = "✅ Confirmed"
    elif action == "in_transit":
        new_status = "🚚 In Transit"
    elif action == "in_city":
        new_status = "📍 In City"
    elif action == "delivered":
        new_status = "📦 Delivered"
    else:
        await callback.answer("Unknown action!", show_alert=True)
        return

    await User.update_order_status(order_id, new_status)
    await callback.answer(f"Order status updated to {new_status}", show_alert=True)




async def main():
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
