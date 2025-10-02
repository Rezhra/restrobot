import mysql.connector
from Config import config
from data import *
import os
import datetime

def insert_customer_all_data(data):
    conn=mysql.connector.connection.MySQLConnection(**config)
    cur=conn.cursor()
    SQL_QUERY="INSERT INTO Customer (first_name,last_name,username,phone,password,role) VALUES (%s,%s,%s,%s,%s,%s);"
    cur.executemany( SQL_QUERY,data)
    conn.commit()
    cur.close()
    conn.close()
    print(f' Customers info added to database')


def insert_restaurant_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    SQL_QUERY = """
        INSERT INTO Restaurant (name, phone, password, city, address, description, photo_path, role)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
    """
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()

    print("✅ Restaurant info added to database with city.")


def insert_restaurant_and_get_id(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    SQL_QUERY = """
        INSERT INTO Restaurant (name, phone, password, city, address, description, photo_path, role)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
    """
    cur.execute(SQL_QUERY, data)
    conn.commit()
    res_id = cur.lastrowid  
    cur.close()
    conn.close()
    return res_id


def insert_food_all_data(data):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    SQL_QUERY = """
    INSERT INTO Food (res_id, cat_id, name, price, description, photo_path)
    VALUES (%s, %s, %s, %s, %s, %s);
"""
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()
    print('✅ Food info added to database')

    
def insert_category_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    SQL_QUERY = "INSERT INTO Category (name) VALUES (%s);"
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()
    print(f' Category info added to database')


def insert_food_and_get_id(res_id, name, price, description, photo_path):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO Food (res_id, name, price, description, photo_path)
        VALUES (%s, %s, %s, %s, %s);
    """, (res_id, name, price, description, photo_path))
    conn.commit()
    cur.execute("SELECT LAST_INSERT_ID();")
    food_id = cur.fetchone()[0]
    cur.close()
    conn.close()
    return food_id


def insert_Location_all_data(data):
    conn=mysql.connector.connection.MySQLConnection(**config)
    cur=conn.cursor()
    SQL_QUERY="INSERT INTO Location (customer_id,name,city,address) VALUES (%s,%s,%s,%s);"
    cur.executemany( SQL_QUERY,data)
    conn.commit()
    cur.close()
    conn.close()
    print(f' Res_food info added to database')


def insert_rating_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    SQL_QUERY = "INSERT INTO Rating (res_id, food_id, customer_id, score, comment) VALUES (%s, %s, %s, %s, %s);"
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Rating info added to database")

def insert_order_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    SQL_QUERY = "INSERT INTO `Order` (customer_id, loc_id, res_id, total_price, status) VALUES (%s, %s, %s, %s, %s);"
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Order info added to database with res_id.")


def insert_order_details_all_data(data):
    conn=mysql.connector.connection.MySQLConnection(**config)
    cur=conn.cursor()
    SQL_QUERY="INSERT INTO Order_details (order_id,food_id,unit_price,inv) VALUES (%s,%s,%s,%s);"
    cur.executemany( SQL_QUERY,data)
    conn.commit()
    cur.close()
    conn.close()
    print(f' Ordr_details info added to database')

def get_orders_by_status(status):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM `Order` WHERE status = %s", (status,))
    orders = cur.fetchall()
    cur.close()
    conn.close()
    return orders

def insert_delivery_person_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()

    SQL_QUERY = """
        INSERT INTO Delivery_person (first_name, last_name, phone, city, status)
        VALUES (%s, %s, %s, %s, %s);
    """

    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()

    print("✅ Delivery person info added to database with city.")


def insert_delivery_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    
    SQL_QUERY = """
        INSERT INTO Delivery (order_id, dp_id, status, arrive_at)
        VALUES (%s, %s, %s, %s);
    """
    
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()
    
    print("Delivery info added to database.")
    

def insert_res_cat_all_data(data):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    SQL_QUERY = "INSERT INTO Res_Cat (res_id, cat_id) VALUES (%s, %s);"
    cur.executemany(SQL_QUERY, data)
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Res_Cat relations added to database.")

def get_all_category():
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name FROM Category Order BY id DESC")    
    result = cursor.fetchall()
    cursor.close()
    conn.close()
    return result

def delete_category(cat_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("DELETE FROM res_cat WHERE cat_id = %s", (cat_id,))
    cur.execute("DELETE FROM Category WHERE id = %s", (cat_id,))
    conn.commit()
    cur.close()
    conn.close()
    print(f" دسته {cat_id} و وابستگی‌هاش حذف شدند.")


def get_foods_by_category(cat_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    SQL_QUERY = """
        SELECT id, name, price, description, photo_path
        FROM Food
        WHERE cat_id = %s
        Order BY id DESC;
    """
    cur.execute(SQL_QUERY, (cat_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_category_name(cat_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT name FROM Category WHERE id = %s", (cat_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else "نامشخص"


def get_foods_by_restaurant(res_id):
    try:
        conn = mysql.connector.connect(**config)
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT 
                Food.id,
                Food.name,
                Food.price,
                Food.description,
                Food.photo_path,
                Food.cat_id,
                Category.name AS category_name
            FROM Food
            LEFT JOIN Category ON Food.cat_id = Category.id
            WHERE Food.res_id = %s
            Order BY Food.id DESC
        """, (res_id,))
        result = cur.fetchall()
        cur.close()
        conn.close()
        return result
    except Exception as e:
        print(f"⚠️ خطا در واکشی غذاهای رستوران {res_id}: {e}")
        return []

def get_food_names_by_restaurant(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT name FROM Food WHERE res_id = %s Order BY id DESC", (res_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return [row[0] for row in result]


def get_food_id_by_name(name):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT id FROM Food WHERE name = %s", (name,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else None

def insert_category_and_get_id(category_name):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("INSERT INTO Category (name) VALUES (%s);", (category_name,))
    conn.commit()
    cur.execute("SELECT LAST_INSERT_ID();")
    cat_id = cur.fetchone()[0]
    cur.close()
    conn.close()
    print(f'Category "{category_name}" added with ID {cat_id}')
    return cat_id



def get_customer_by_username(username):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Customer WHERE username = %s", (username,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def get_restaurant_by_name(name):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Restaurant WHERE name = %s", (name,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def get_categories_by_restaurant(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT DISTINCT Category.id, Category.name
        FROM Category
        JOIN Food ON Category.id = Food.cat_id
        WHERE Food.res_id = %s
        Order BY Category.id DESC
    """, (res_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_categories_for_restaurant(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Category.id, Category.name
        FROM Category
        JOIN Res_Cat ON Category.id = Res_Cat.cat_id
        WHERE Res_Cat.res_id = %s
        Order BY Category.id DESC
    """, (res_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

def get_foods_by_category_and_restaurant(cat_id, res_id):
    try:
        conn = mysql.connector.connect(**config)
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT 
                Food.id,
                Food.name,
                Food.price,
                Food.description,
                Food.photo_path,
                Food.cat_id,
                Category.name AS category_name
            FROM Food
            LEFT JOIN Category ON Food.cat_id = Category.id
            WHERE Food.cat_id = %s AND Food.res_id = %s
            ORDER BY Food.id DESC
        """, (cat_id, res_id))
        result = cur.fetchall()
        cur.close()
        conn.close()
        return result
    except Exception as e:
        print(f"⚠️ خطا در واکشی غذاهای دسته {cat_id} برای رستوران {res_id}: {e}")
        return []


def update_food_name(food_id, new_name):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("UPDATE Food SET name = %s WHERE id = %s", (new_name, food_id))
    conn.commit()
    cur.close()
    conn.close()

def update_food_price(food_id, new_price):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("UPDATE Food SET price = %s WHERE id = %s", (new_price, food_id))
    conn.commit()
    cur.close()
    conn.close()

def update_food_description(food_id, new_desc):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("UPDATE Food SET description = %s WHERE id = %s", (new_desc, food_id))
    conn.commit()
    cur.close()
    conn.close()

def update_food_photo(food_id, photo_path):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("UPDATE Food SET photo_path = %s WHERE id = %s", (photo_path, food_id))
    conn.commit()
    cur.close()
    conn.close()


def insert_food(name, price, description, photo_path, cat_id, res_id):
    if not os.path.exists(photo_path):
        print(f"⚠️ عکس '{photo_path}' پیدا نشد. مسیر پیش‌فرض استفاده می‌شود.")
        photo_path = "photos/default.jpg"

    try:
        conn = mysql.connector.connect(**config)
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO Food (name, price, description, photo_path, cat_id, res_id)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (name, price, description, photo_path, cat_id, res_id))
        food_id = cur.lastrowid
        conn.commit()
        print(f"✅ غذا جدید ثبت شد: {name} | قیمت: {price} | دسته: {cat_id} | رستوران: {res_id}")
    except Exception as e:
        print(f"❌ خطا در ثبت غذا: {e}")
        food_id = None
    finally:
        cur.close()
        conn.close()
    return food_id

def get_food_by_id(food_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, name, price, description, photo_path
        FROM Food
        WHERE id = %s
    """, (food_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def delete_food_by_id(food_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM cart WHERE food_id = %s", (food_id,))
        cur.execute("DELETE FROM Order_details WHERE food_id = %s", (food_id,))
        cur.execute("DELETE FROM Rating WHERE food_id = %s", (food_id,))
        cur.execute("DELETE FROM Food WHERE id = %s", (food_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"❌ خطا در حذف غذا: {e}")
    finally:
        cur.close()
        conn.close()

def get_restaurant_name(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT name FROM Restaurant WHERE id = %s", (res_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else "رستوران_ناشناخته"



def is_category_owned_by_restaurant(cat_id, res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    SQL_QUERY = """
        SELECT COUNT(*) FROM Food
        WHERE cat_id = %s AND res_id = %s
    """
    cur.execute(SQL_QUERY, (cat_id, res_id))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] > 0

def count_foods_in_category(cat_id, res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    SQL_QUERY = """
        SELECT COUNT(*) FROM Food
        WHERE cat_id = %s AND res_id = %s
    """
    cur.execute(SQL_QUERY, (cat_id, res_id))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0]


def delete_all_foods_in_category(cat_id, res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    SQL_QUERY = """
        DELETE FROM Food
        WHERE cat_id = %s AND res_id = %s
    """
    cur.execute(SQL_QUERY, (cat_id, res_id))
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ همه غذاهای دسته {cat_id} برای رستوران {res_id} حذف شدند.")

def update_category_name(cat_id, new_name):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    SQL_QUERY = "UPDATE Category SET name = %s WHERE id = %s"
    cur.execute(SQL_QUERY, (new_name, cat_id))
    conn.commit()
    cur.close()
    conn.close()
    print(f'✅ نام دسته {cat_id} به "{new_name}" تغییر یافت.')

def delete_all_foods_in_category(cat_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT id FROM Food WHERE cat_id = %s", (cat_id,))
    food_ids = [row[0] for row in cur.fetchall()]

    if food_ids:
        format_strings = ','.join(['%s'] * len(food_ids))
        cur.execute(f"DELETE FROM cart WHERE food_id IN ({format_strings})", tuple(food_ids))
        cur.execute(f"DELETE FROM Rating WHERE food_id IN ({format_strings})", tuple(food_ids))
        cur.execute(f"DELETE FROM Food WHERE id IN ({format_strings})", tuple(food_ids))

    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ همه غذاهای دسته {cat_id} و آیتم‌های مرتبط در سبد خرید و امتیازها حذف شدند.")

def add_category(name):
    try:
        conn = mysql.connector.connect(**config)
        cur = conn.cursor()

        cur.execute("SELECT id FROM Category WHERE name = %s", (name,))
        existing = cur.fetchone()
        if existing:
            return None   
        cur.execute("INSERT INTO Category (name) VALUES (%s)", (name,))
        conn.commit()
        new_id = cur.lastrowid
        cur.close()
        conn.close()
        return new_id
    except Exception as e:
        print(f"⚠️ خطا در افزودن دسته: {e}")
        return None

def link_category_to_restaurant(cat_id, res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        INSERT IGNORE INTO Res_Cat (res_id, cat_id)
        VALUES (%s, %s)
    """, (res_id, cat_id))
    conn.commit()
    cur.close()
    conn.close()


def get_last_inserted_category_id():
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT MAX(id) FROM Category")
    cat_id = cur.fetchone()[0]
    cur.close()
    conn.close()
    return cat_id


def get_order_details(order_id):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM Order_details WHERE order_id = %s", (order_id,))
    details = cur.fetchall()
    cur.close()
    conn.close()
    return details

def get_food_name(food_id):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("SELECT name FROM food WHERE id = %s", (food_id,))
    name = cur.fetchone()[0]
    cur.close()
    conn.close()
    return name

def update_order_status(order_id, new_status):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("UPDATE `Order` SET status = %s WHERE id = %s", (new_status, order_id))
    conn.commit()
    cur.close()
    conn.close()


def get_orders_by_status_and_restaurant(status, res_id):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT * FROM `Order`
        WHERE status = %s AND res_id = %s
        ORDER BY date DESC
    """, (status, res_id))
    orders = cur.fetchall()
    cur.close()
    conn.close()
    return orders


def get_order_by_id(order_id):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM `Order` WHERE id = %s", (order_id,))
    order = cur.fetchone()
    cur.close()
    conn.close()
    return order
def get_customer_name(customer_id):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("SELECT first_name, last_name FROM customer WHERE id = %s", (customer_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    if result:
        return f"{result[0]} {result[1]}"
    return "نامشخص"

def update_delivery_status(order_id, new_status):
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("UPDATE Delivery SET status = %s WHERE order_id = %s", (new_status, order_id))
    conn.commit()
    cur.close()
    conn.close()


def get_restaurant_city(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT city FROM Restaurant WHERE id = %s", (res_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else None

def get_restaurants_by_city(city):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, name, phone, address, description, photo_path
        FROM Restaurant
        WHERE city = %s
    """, (city,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_delivery_persons_by_city(city):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, first_name, last_name, phone, status
        FROM Delivery_person
        WHERE city = %s AND status != 'deleted'
        ORDER BY id DESC
    """, (city,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

def get_delivery_person_by_id(dp_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT id, first_name, last_name, phone, city, status
        FROM Delivery_person
        WHERE id = %s
    """, (dp_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result  

def soft_delete_delivery_person(dp_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()

    cur.execute("""
        UPDATE Delivery_person
        SET status = 'حذف‌شده'
        WHERE id = %s
    """, (dp_id,))

    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ پیک با شناسه {dp_id} به‌صورت نرم حذف شد.")

def is_delivery_person_used(dp_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM Delivery
        WHERE dp_id = %s
    """, (dp_id,))
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count > 0


def is_delivery_person_used(dp_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM Delivery
        WHERE dp_id = %s AND status IN ('در حال ارسال', 'در صف ارسال')
    """, (dp_id,))
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count > 0


def get_active_deliveries_by_res(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT 
            d.order_id,
            d.arrive_at,
            dp.first_name AS dp_name,
            dp.phone AS dp_phone,
            o.status AS order_status,
            l.address,
            l.name AS location_name,
            l.city,
            CONCAT(c.first_name, ' ', c.last_name) AS customer_name,
            c.phone AS customer_phone
        FROM Delivery d
        JOIN Delivery_person dp ON d.dp_id = dp.id
        JOIN `Order` o ON d.order_id = o.id
        JOIN Location l ON o.loc_id = l.id
        JOIN Customer c ON o.customer_id = c.id
        WHERE o.res_id = %s AND d.status IN ('delivering', 'assigned')
        ORDER BY d.Order_id DESC
    """, (res_id,))

    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_delivery_persons_by_city_and_status(city, status):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, first_name, last_name, phone, city, status
        FROM Delivery_person
        WHERE city = %s AND status = %s
        Order BY id DESC
    """, (city, status))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_restaurant_info(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)

    cur.execute("""
    SELECT name, phone, address, photo_path AS image, description
    FROM restaurant
    WHERE id = %s
""", (res_id,))

    result = cur.fetchone()
    cur.close()
    conn.close()

    return result if result else {}

def update_restaurant_name(res_id, new_name):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()

    cur.execute("""
        UPDATE restaurant
        SET name = %s
        WHERE id = %s
    """, (new_name, res_id))

    conn.commit()
    cur.close()
    conn.close()

def update_restaurant_phone(res_id, new_phone):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()

    cur.execute("""
        UPDATE restaurant
        SET phone = %s
        WHERE id = %s
    """, (new_phone, res_id))

    conn.commit()
    cur.close()
    conn.close()

def update_restaurant_address(res_id, new_address):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()

    cur.execute("""
        UPDATE restaurant
        SET address = %s
        WHERE id = %s
    """, (new_address, res_id))

    conn.commit()
    cur.close()
    conn.close()

def update_restaurant_description(res_id, new_description):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()

    cur.execute("""
        UPDATE restaurant
        SET description = %s
        WHERE id = %s
    """, (new_description, res_id))

    conn.commit()
    cur.close()
    conn.close()



def update_restaurant_image(res_id, new_image_url):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()

    cur.execute(
        "UPDATE restaurant SET photo_path = %s WHERE id = %s",
        (new_image_url, res_id)
    )

    conn.commit()
    cur.close()
    conn.close()


def get_food_stats_by_category(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT c.name AS category, COUNT(*) AS count
        FROM Food f
        JOIN category c ON f.cat_id = c.id
        WHERE f.res_id = %s
        GROUP BY c.name
    """, (res_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result

def get_delivery_person_stats(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT status, COUNT(*) AS count
        FROM Delivery_person
        WHERE city = (
            SELECT city FROM restaurant WHERE id = %s
        )
        GROUP BY status
    """, (res_id,))

    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_order_stats(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT status, COUNT(*) AS count
        FROM `Order`
        WHERE res_id = %s
        GROUP BY status
    """, (res_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_location_by_customer_id(customer_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT city FROM Location WHERE customer_id = %s LIMIT 1", (customer_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result



def insert_cart_all_data(data):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT id FROM Customer")
    valid_ids = set(row[0] for row in cur.fetchall())
    valid_data = []
    for row in data:
        if row[0] in valid_ids:
            valid_data.append(row)
        else:
            print(f"❌ customer_id نامعتبر: {row[0]}")

    if not valid_data:
        print("⚠️ هیچ داده‌ی معتبری برای درج وجود ندارد.")
        cur.close()
        conn.close()
        return

    SQL_QUERY = """
        INSERT INTO Cart (customer_id, food_id, quantity, unit_price)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            quantity = quantity + VALUES(quantity),
            unit_price = VALUES(unit_price),
            last_update = CURRENT_TIMESTAMP;
    """

    cur.executemany(SQL_QUERY, valid_data)
    conn.commit()
    cur.close()
    conn.close()

    print("✅ Cart info added or updated in database.")



def add_to_cart(customer_id, food_id, quantity):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT id FROM Customer WHERE id = %s", (customer_id,))
    if not cur.fetchone():
        print(f"❌ مشتری با شناسه {customer_id} وجود ندارد.")
        cur.close()
        conn.close()
        return
    cur.execute("SELECT price FROM Food WHERE id = %s", (food_id,))
    result_price = cur.fetchone()
    if not result_price:
        print("❌ غذا پیدا نشد.")
        cur.close()
        conn.close()
        return

    unit_price = result_price[0]

    cur.execute("""
        SELECT quantity FROM Cart
        WHERE customer_id = %s AND food_id = %s
    """, (customer_id, food_id))
    result = cur.fetchone()

    if result:
        new_qty = result[0] + quantity
        cur.execute("""
            UPDATE Cart SET quantity = %s, unit_price = %s, last_update = CURRENT_TIMESTAMP
            WHERE customer_id = %s AND food_id = %s
        """, (new_qty, unit_price, customer_id, food_id))
    else:
        cur.execute("""
            INSERT INTO Cart (customer_id, food_id, quantity, unit_price)
            VALUES (%s, %s, %s, %s)
        """, (customer_id, food_id, quantity, unit_price))

    conn.commit()
    cur.close()
    conn.close()


def clear_cart(customer_id):
    """
    حذف تمام آیتم‌های سبد خرید یک مشتری
    """
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("DELETE FROM Cart WHERE customer_id = %s", (customer_id,))
    conn.commit()
    cur.close()
    conn.close()
    return True

def get_cart_by_customer_id(customer_id):
    """
    برمی‌گردونه لیست آیتم‌های سبد خرید یک مشتری به همراه نام غذا، تعداد، قیمت واحد و شناسه رستوران
    """
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT 
            Cart.food_id, 
            Cart.quantity, 
            Cart.unit_price, 
            Food.name,
            Food.res_id
        FROM Cart
        JOIN Food ON Cart.food_id = Food.id
        WHERE Cart.customer_id = %s
    """, (customer_id,))
    result = cur.fetchall()
    cur.close()
    conn.close()
    return result


def get_food_rating_info(food_id):
    """
    برمی‌گردونه میانگین امتیاز و تعداد نظرات یک غذا
    """
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT AVG(score), COUNT(*) FROM Rating WHERE food_id = %s", (food_id,))
    avg_score, count_reviews = cur.fetchone()
    cur.close()
    conn.close()
    return (round(avg_score, 1) if avg_score else 0, count_reviews)

def get_food_reviews(food_id):
    """
    برمی‌گردونه لیست نظرات یک غذا به همراه نام و نام خانوادگی کاربر
    """
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Customer.first_name, Customer.last_name, Rating.comment
        FROM Rating
        JOIN Customer ON Rating.customer_id = Customer.id
        WHERE Rating.food_id = %s
    """, (food_id,))
    reviews = cur.fetchall()
    cur.close()
    conn.close()
    return reviews


def insert_order(customer_id, items, res_id=None, address=None):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    if res_id and address:
        cur.execute("INSERT INTO `Order` (customer_id, res_id, total_price, status, loc_id) VALUES (%s, %s, %s, %s, %s)", 
                    (customer_id, res_id, 0, 'در حال بررسی', 1))  
    else:
        cur.execute("INSERT INTO `Order` (customer_id, total_price, status, loc_id) VALUES (%s, %s, %s, %s)", 
                    (customer_id, 0, 'در حال بررسی', 1))
    order_id = cur.lastrowid
    for item in items:
        cur.execute("""
            INSERT INTO Order_details (order_id, food_id, unit_price, inv)
            VALUES (%s, %s, %s, %s)
        """, (order_id, item['food_id'], item['unit_price'], item['quantity']))
    total_price = sum(item['unit_price'] * item['quantity'] for item in items)
    cur.execute("UPDATE `Order` SET total_price = %s WHERE id = %s", (total_price, order_id))
    cur.execute("DELETE FROM Cart WHERE customer_id = %s", (customer_id,))
    conn.commit()
    cur.close()
    conn.close()
    return order_id

def update_order_address(order_id, new_address):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("UPDATE `Order` SET address = %s WHERE id = %s", (new_address, order_id))
    conn.commit()
    cur.close()
    conn.close()

def get_customer_info(customer_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT first_name, last_name, username, phone
        FROM Customer
        WHERE id = %s
    """, (customer_id,))
    
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result


def delete_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("DELETE FROM Order_details WHERE order_id = %s", (order_id,))
    cur.execute("DELETE FROM `Order` WHERE id = %s", (order_id,))
    conn.commit()
    cur.close()
    conn.close()

def get_restaurant_name(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT name FROM Restaurant WHERE id = %s", (res_id,))
    name = cur.fetchone()[0]
    cur.close()
    conn.close()
    return name

def get_order_address(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT address FROM `Order` WHERE id = %s", (order_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else "آدرس یافت نشد"

def get_restaurant_name_by_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        SELECT Restaurant.name
        FROM `Order`
        JOIN Restaurant ON Order.res_id = Restaurant.id
        WHERE Order.id = %s
    """, (order_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else "نام رستوران یافت نشد"

def get_order_items(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Food.name, Order_details.inv AS quantity, Order_details.unit_price
        FROM Order_details
        JOIN Food ON Order_details.food_id = Food.id
        WHERE Order_details.order_id = %s
    """, (order_id,))
    items = cur.fetchall()
    cur.close()
    conn.close()
    return items

def get_customer_info(customer_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Customer.id, Customer.first_name, Customer.last_name,
               Location.id AS loc_id, Location.address
        FROM Customer
        JOIN Location ON Location.customer_id = Customer.id
        WHERE Customer.id = %s
    """, (customer_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def get_customer_info_by_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Customer.first_name, Customer.last_name, Location.address
        FROM `Order`
        JOIN Customer ON Order.customer_id = Customer.id
        JOIN Location ON Order.loc_id = Location.id
        WHERE Order.id = %s
    """, (order_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result

def get_order_address(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        SELECT Location.address
        FROM `Order`
        JOIN Location ON Order.loc_id = Location.id
        WHERE Order.id = %s
    """, (order_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result[0] if result else "آدرس یافت نشد"



def get_restaurant_info_by_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Restaurant.name AS restaurant_name, Restaurant.address AS restaurant_address, Restaurant.phone AS restaurant_phone
        FROM `Order`
        JOIN Restaurant ON `Order`.res_id = Restaurant.id
        WHERE `Order`.id = %s
    """, (order_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result or {"restaurant_name": "-", "restaurant_address": "-", "restaurant_phone": "-"}


def get_customer_info_by_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Customer.first_name, Customer.last_name, Customer.phone, Location.address
        FROM `Order`
        JOIN Customer ON `Order`.customer_id = Customer.id
        JOIN Location ON `Order`.loc_id = Location.id
        WHERE `Order`.id = %s
    """, (order_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result



def get_order_items(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT Food.name, Order_details.inv AS quantity, Order_details.unit_price
        FROM Order_details
        JOIN Food ON Order_details.food_id = Food.id
        WHERE Order_details.order_id = %s
    """, (order_id,))
    items = cur.fetchall()
    cur.close()
    conn.close()
    return items

def get_all_foods_by_restaurant(res_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, name, description, price, photo_path
        FROM Food
        WHERE res_id = %s
        ORDER BY id DESC
    """, (res_id,))
    foods = cur.fetchall()
    cur.close()
    conn.close()
    return foods


def get_customer_city(customer_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT city
        FROM Location
        WHERE customer_id = %s
        ORDER BY id DESC
        LIMIT 1
    """, (customer_id,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result['city'] if result else None

def get_customer_locations(customer_id):
    conn = mysql.connector.connect(**config)
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, name, address, city FROM Location WHERE customer_id = %s", (customer_id,))
    rows = cursor.fetchall()  
    cursor.close()
    conn.close()
    return rows


def insert_new_location(customer_id, name, address, city=None):
    if city is None:
        city = get_customer_city(customer_id)   
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO Location (customer_id, name, city, address)
        VALUES (%s, %s, %s, %s)
    """, (customer_id, name, city, address))
    conn.commit()
    location_id = cur.lastrowid
    cur.close()
    conn.close()
    return location_id


def set_order_location(order_id, location_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        UPDATE `Order`
        SET loc_id = %s
        WHERE id = %s
    """, (location_id, order_id))
    conn.commit()
    cur.close()
    conn.close()


def get_address_by_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT L.address
        FROM `Order` O
        JOIN Location L ON O.loc_id = L.id
        WHERE O.id = %s
    """, (order_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    return row['address'] if row else "آدرس ثبت نشده"

    
def get_customer_orders(customer_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT O.id, R.name AS restaurant_name, L.address, O.total_price, O.date
        FROM `Order` O
        JOIN Restaurant R ON O.res_id = R.id
        JOIN Location L ON O.loc_id = L.id
        WHERE O.customer_id = %s
        ORDER BY O.date DESC
    """, (customer_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows



def check_customer_password(customer_id, current_password):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT password FROM Customer WHERE id = %s", (customer_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        return False

    return row[0] == current_password  


def update_customer_field(customer_id, field, new_value):
    allowed_fields = ["first_name", "last_name", "phone", "username", "password"]
    if field not in allowed_fields:
        return False

    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    query = f"UPDATE Customer SET {field} = %s WHERE id = %s"
    cur.execute(query, (new_value, customer_id))
    conn.commit()
    cur.close()
    conn.close()
    return True

def is_username_taken(username):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM Customer WHERE username = %s", (username,))
    count = cur.fetchone()[0]
    cur.close()
    conn.close()
    return count > 0



def save_new_address(customer_id, name, address, city):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO Location (customer_id, name, address, city)
        VALUES (%s, %s, %s, %s)
    """, (customer_id, name, address, city))
    conn.commit()
    cur.close()
    conn.close()





def cancel_order(order_id):
    conn = mysql.connector.connect(**config)
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM Orders WHERE id = %s", (order_id,))
        conn.commit()
        print(f"🗑 سفارش {order_id} با موفقیت حذف شد.")
    except Exception as e:
        print(f"⚠️ خطا در حذف سفارش: {e}")
    finally:
        cur.close()
        conn.close()


"""

def reset_all_data():
    conn = mysql.connector.connection.MySQLConnection(**config)
    cur = conn.cursor()
    cur.execute("DELETE FROM Order_details;")      
    cur.execute("DELETE FROM Delivery;")           
    cur.execute("DELETE FROM Rating;")             
    cur.execute("DELETE FROM `Order`;")            
    cur.execute("DELETE FROM Location;")          
    cur.execute("DELETE FROM Food;")              
    cur.execute("DELETE FROM Res_Cat;")    
    cur.execute("DELETE FROM Category;")
    cur.execute("DELETE FROM Customer;")
    cur.execute("DELETE FROM Restaurant;")
    cur.execute("DELETE FROM Delivery_person;")
    conn.commit()
    cur.close()
    conn.close()
    print("All data reset successfully.")

"""
insert_category_all_data(categories)               
insert_restaurant_all_data(restaurants)           

insert_customer_all_data(customers)               
insert_res_cat_all_data(res_cat_data)
insert_food_all_data(foods_tehran)                
insert_food_all_data(foods_shiraz)               
insert_food_all_data(foods_mashhad)             
insert_food_all_data(foods_tabriz)
insert_Location_all_data(locations)               
insert_order_all_data(orders)                    
insert_order_details_all_data(order_details)       
insert_rating_all_data(ratings)                   
insert_delivery_person_all_data(delivery_persons) 
insert_delivery_all_data(deliveries)             
insert_cart_all_data(cart_data)




