import psycopg2

conn = psycopg2.connect(
    dbname='tg_shop_bot',
    user='postgres',
    password='admin2009',
    host='localhost',
    port='5432'
)
cursor = conn.cursor()

MAIN_ADMIN_ID = 6065744001 

class User:
    def __init__(self, telegram_id, username=None, full_name=None, is_admin=False):
        self.telegram_id = telegram_id
        self.username = username
        self.full_name = full_name
        self.is_admin = is_admin

    def save(self):
        cursor.execute(
            """
            INSERT INTO users (telegram_id, username, full_name, is_admin)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (telegram_id) DO NOTHING
            """,
            (self.telegram_id, self.username, self.full_name, self.is_admin)
        )
        conn.commit()

    @staticmethod
    def get_role(telegram_id):
        if telegram_id == MAIN_ADMIN_ID:
            return 'admin'
        cursor.execute("SELECT is_admin FROM users WHERE telegram_id=%s", (telegram_id,))
        user = cursor.fetchone()
        if user and user[0]:
            return 'admin'
        return 'user'

    @staticmethod
    def make_admin(username):
        cursor.execute(
            "UPDATE users SET is_admin=TRUE WHERE username=%s",
            (username,)
        )
        conn.commit()
    
    @staticmethod
    def get_all_users():
        cursor.execute(
            """
            SELECT u.telegram_id, u.username, COUNT(o.id) as orders_count
            FROM users u
            LEFT JOIN orders o ON u.telegram_id = o.user_id
            GROUP BY u.telegram_id, u.username
            """
        )
        return cursor.fetchall()
    @staticmethod
    def get_all_orders():
        cursor.execute("""
            SELECT o.id, u.username, p.title, oi.quantity, o.total_price, o.status
            FROM orders o
            JOIN users u ON o.user_id = u.id
            JOIN order_items oi ON o.id = oi.order_id
            JOIN products p ON oi.product_id = p.id
            ORDER BY o.id
        """)
        return cursor.fetchall()
    @staticmethod
    @staticmethod
    async def update_order_status(order_id: int, new_status: str):
        try:
            conn = psycopg2.connect(
                dbname='tg_shop_bot',
                user='postgres',
                password='admin2009',
                host='localhost',
                port='5432'
            )
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE orders SET status = %s WHERE id = %s",
                (new_status, order_id)
            )
            conn.commit()
        except Exception as e:
            print(f"Error updating order: {e}")
        finally:
            cursor.close()
            conn.close()

            
    @staticmethod
    def get_orders_by_user(telegram_id):
        orders = []
        all_orders = User.get_all_orders()  
        for order in all_orders:
            if order[1] == telegram_id: 
                orders.append(order)
        return orders




class Product:
    def __init__(self, title, description, price, code, photo_url):
        self.title = title
        self.description = description
        self.price = price
        self.code = code
        self.photo_url = photo_url

    def save(self):
        cursor.execute(
            """
            INSERT INTO products (title, description, price, code, photo_url)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (self.title, self.description, self.price, self.code, self.photo_url)
        )
        conn.commit()

    @staticmethod
    def get_by_code(code):
        cursor.execute("SELECT * FROM products WHERE code=%s", (code,))
        return cursor.fetchone()

    @staticmethod
    def get_all():
        cursor.execute("SELECT * FROM products")
        return cursor.fetchall()

    @staticmethod
    def get_by_id(product_id):
        cursor.execute("SELECT * FROM products WHERE id=%s", (product_id,))
        return cursor.fetchone()

    @staticmethod
    def update(product_id, title, description, price, code, photo_url):
        cursor.execute("""
            UPDATE products
            SET title=%s, description=%s, price=%s, code=%s, photo_url=%s
            WHERE id=%s
        """, (title, description, price, code, photo_url, product_id))
        conn.commit()

    @staticmethod
    def delete(product_id):
        cursor.execute("DELETE FROM products WHERE id=%s", (product_id,))
        conn.commit()



class Cart:
    @staticmethod
    def get_user_cart(telegram_id):
        cursor.execute("""
            SELECT c.id, p.title, p.price, c.quantity
            FROM cart c
            JOIN products p ON c.product_id = p.id
            JOIN users u ON c.user_id = u.id
            WHERE u.telegram_id = %s
        """, (telegram_id,))
        return cursor.fetchall()

    @staticmethod
    def increase_quantity(cart_id):
        cursor.execute("UPDATE cart SET quantity = quantity + 1 WHERE id = %s", (cart_id,))
        conn.commit()

    @staticmethod
    def decrease_quantity(cart_id):
        cursor.execute("UPDATE cart SET quantity = GREATEST(quantity - 1, 1) WHERE id = %s", (cart_id,))
        conn.commit()

    @staticmethod
    def remove_item(cart_id):
        cursor.execute("DELETE FROM cart WHERE id = %s", (cart_id,))
        conn.commit()

    @staticmethod
    def confirm_order(telegram_id):
        cursor.execute("SELECT id FROM users WHERE telegram_id = %s", (telegram_id,))
        user = cursor.fetchone()
        if not user:
            return None
        user_id = user[0]

        cursor.execute("""
            SELECT c.product_id, c.quantity, p.price
            FROM cart c
            JOIN products p ON c.product_id = p.id
            WHERE c.user_id = %s
        """, (user_id,))
        cart_items = cursor.fetchall()

        if not cart_items:
            return None

        total_price = sum(float(p[2]) * p[1] for p in cart_items)

        cursor.execute(
            "INSERT INTO orders (user_id, total_price) VALUES (%s, %s) RETURNING id",
            (user_id, total_price)
        )
        order_id = cursor.fetchone()[0]

        for product_id, quantity, price in cart_items:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                (order_id, product_id, quantity, price)
            )

        cursor.execute("DELETE FROM cart WHERE user_id = %s", (user_id,))
        conn.commit()
        return order_id
    
    
    @staticmethod
    def add_to_cart(telegram_id, product_id):
        cursor.execute("SELECT id FROM users WHERE telegram_id=%s", (telegram_id,))
        user = cursor.fetchone()
        if not user:
            return False
        user_id = user[0]

        cursor.execute(
            "SELECT id, quantity FROM cart WHERE user_id=%s AND product_id=%s",
            (user_id, product_id)
        )
        item = cursor.fetchone()
        if item:
            cursor.execute(
                "UPDATE cart SET quantity = quantity + 1 WHERE id=%s",
                (item[0],)
            )
        else:
            cursor.execute(
                "INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)",
                (user_id, product_id, 1)
            )
        conn.commit()
        return True