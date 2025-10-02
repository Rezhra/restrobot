import mysql.connector
from Config import DatabaseName,config,API_TOKEN
from DDL import * 
from DML import *
import telebot
from telebot.types import ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton
import os
import time
from texts import texts
import requests
from globals import *
from telebot.types import InputMediaPhoto
import shutil
import datetime
from datetime import datetime
from openpyxl import load_workbook
from openpyxl.utils.cell import coordinate_from_string, column_index_from_string
from telebot import types
import logging






bot = telebot.TeleBot(API_TOKEN)


INVOICE_TEMPLATE = "factor.xlsx"
INVOICE_OUTPUT_DIR = "invoices"

def ensure_dirs():
    if not os.path.exists(INVOICE_OUTPUT_DIR):
        os.makedirs(INVOICE_OUTPUT_DIR)

def set_cell_value(ws, coord, value):
  
    col_letter, row = coordinate_from_string(coord)
    col = column_index_from_string(col_letter)
    for m in ws.merged_cells.ranges:
        if m.min_row <= row <= m.max_row and m.min_col <= col <= m.max_col:
            ws.cell(row=m.min_row, column=m.min_col).value = value
            return
    ws.cell(row=row, column=col).value = value

def generate_invoice_files(order_id):
    logging.info(f"Generating invoice for order #{order_id}")
    ensure_dirs()
    rest = get_restaurant_info_by_order(order_id)
    cust = get_customer_info_by_order(order_id)
    items = get_order_items(order_id)

    logging.debug(f"Restaurant info: {rest}")
    logging.debug(f"Customer info: {cust}")
    logging.debug(f"Order items: {items}")

    restaurant_name = rest.get("restaurant_name", "-")
    restaurant_address = rest.get("restaurant_address", "-")
    restaurant_phone = rest.get("restaurant_phone", "-")

    customer_fullname = f"{cust.get('first_name','')} {cust.get('last_name','')}".strip()
    customer_address = cust.get('address', '-')
    customer_phone = cust.get('phone', '-')

    total_price = sum(i['quantity'] * i['unit_price'] for i in items)
    logging.info(f"Total price for order #{order_id}: {total_price}")
    wb = load_workbook(INVOICE_TEMPLATE)
    ws = wb.active

    ws.sheet_view.showGridLines = False

    set_cell_value(ws, "B2", restaurant_name)
    set_cell_value(ws, "B3", restaurant_address)
    set_cell_value(ws, "B4", restaurant_phone)

    set_cell_value(ws, "E5", f" {order_id}")
    set_cell_value(ws, "E3", f" {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    set_cell_value(ws, "E2", customer_fullname)
    set_cell_value(ws, "E3", customer_address)
    set_cell_value(ws, "E4", customer_phone)

    START_ROW = 7
    row = START_ROW
    for idx, it in enumerate(items, start=1):
        name = it['name']
        qty = it['quantity']
        unit = it['unit_price']
        line_total = qty * unit

        logging.debug(f"Item {idx}: {name}, qty={qty}, unit={unit}, total={line_total}")

        set_cell_value(ws, f"A{row}", idx)
        set_cell_value(ws, f"B{row}", name)
        set_cell_value(ws, f"C{row}", qty)
        set_cell_value(ws, f"D{row}", unit)
        set_cell_value(ws, f"E{row}", line_total)
        row += 1

    set_cell_value(ws, f"A{row}", "جمع کل")
    set_cell_value(ws, f"E{row}", total_price)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    xlsx_filename = f"invoice_order_{order_id}_{timestamp}.xlsx"
    xlsx_path = os.path.join(INVOICE_OUTPUT_DIR, xlsx_filename)
    wb.save(xlsx_path)
    logging.info(f"Invoice saved to {xlsx_path}")
    return xlsx_path


def show_address_edit_menu(cid):
    logging.info(f"User {cid} requested address edit menu")
    customer_id = customer_context[cid]['customer_id']
    locations = get_customer_locations(customer_id)

    if not locations:
        logging.warning(f"No addresses found for customer {customer_id}")
        bot.send_message(cid, texts["no_address"])
        return
    logging.debug(f"Found {len(locations)} addresses for customer {customer_id}")
    text = texts["registered_addresses"]
    markup = InlineKeyboardMarkup()
    logging.debug(f"Added address button for location ID {loc['id']}")
    for loc in locations:
        btn_text = f"{loc['name']} - {loc['address'][:30]}..."
        markup.add(InlineKeyboardButton(btn_text, callback_data=f"edit_address_{loc['id']}"))

    markup.add(InlineKeyboardButton(texts["add_new_address"], callback_data="add_new_address"))
    markup.add(InlineKeyboardButton(texts["back"], callback_data="edit_customer_info"))

    bot.send_message(cid, text, reply_markup=markup)


def show_customer_panel(cid):
    user = customer_context.get(cid, {}).get('user_info')
    if not user:
        logging.warning(f"User {cid} tried to access customer panel without being logged in")
        bot.send_message(cid, texts["login_required"])
        return

    name = user.get('name', texts["dear_customer"])
    logging.info(f"Customer panel opened for user {cid} ({name})")
    text = texts["welcome_message_customer"].format(name=name)

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["show_restaurants"], callback_data="view_restaurants_"),
        InlineKeyboardButton(texts["cart"], callback_data="cust_view_cart")
    )
    markup.add(
        InlineKeyboardButton(texts["my_orders"], callback_data="my_orders"),
        InlineKeyboardButton(texts["account_settings"], callback_data="customer_settings")
    )
    markup.add(InlineKeyboardButton(texts["logout"], callback_data="logout"))
    
    bot.send_message(cid, text, reply_markup=markup)
    
def show_restaurant_details(cid, msg_id):
    logging.info(f"User {cid} requested restaurant details view")
    index = customer_context[cid]['res_index']
    restaurants = customer_context[cid]['restaurants']
    res = restaurants[index]

    name = res['name']
    phone = res['phone']
    address = res['address']
    description = res.get('description', texts["no_description"])
    photo_path = res.get('photo_path')

    photo_valid = (
        photo_path and
        os.path.exists(photo_path) and
        os.path.getsize(photo_path) > 0
    )

    if not photo_valid:
        logging.warning(f"Photo not found or empty for restaurant '{name}' | path: {photo_path}")
        description += texts["no_restaurant_image"]

    caption = texts["restaurant_info_card"].format(
    name=name,
    phone=phone,
    address=address,
    description=description
)

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["previous"], callback_data="res_prev"),
        InlineKeyboardButton(texts["next"], callback_data="res_next")
    )
    markup.add(
        InlineKeyboardButton(texts["categories"], callback_data=f"cust_view_categories_{res['id']}"),
        InlineKeyboardButton(texts["foods"], callback_data=f"view_all_foods_{res['id']}")
    )
    markup.add(InlineKeyboardButton(texts["back"], callback_data="back_to_customer_panel"))

    try:
        if photo_valid:
            with open(photo_path, 'rb') as photo:
                bot.edit_message_media(
                    media=types.InputMediaPhoto(photo, caption=caption, parse_mode="HTML"),
                    chat_id=cid,
                    message_id=msg_id,
                    reply_markup=markup
                )
                logging.info(f"Sent restaurant photo for '{name}' to user {cid}")
        else:
            bot.edit_message_text(caption, cid, msg_id, reply_markup=markup, parse_mode="HTML")
            logging.info(f"Sent restaurant details without photo for '{name}' to user {cid}")
    except Exception as e:
        logging.exception(f"Error editing restaurant message for user {cid}: {e}")



def show_category_at_index_for_customer(cid, msg_id):
    logging.info(f"User {cid} viewing category at index {customer_context[cid]['cat_index']}")
    customer_context[cid]['category_message_id'] = msg_id
    index = customer_context[cid]['cat_index']
    categories = customer_context[cid]['categories']
    category = categories[index]

    name = category['name']
    description = category.get('description', texts["no_description"])
    logging.debug(f"Category selected: {name} | Description: {description}")
    text =texts["category_info_card"].format(
    name=name,
    description=description
)
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["previous"], callback_data="cust_cat_prev"),
        InlineKeyboardButton(texts["next"], callback_data="cust_cat_next")
    )
    markup.add(
        InlineKeyboardButton(texts["view_category_foods"], callback_data=f"view_foods_in_cat_{category['id']}_{customer_context[cid]['res_id']}"),
        InlineKeyboardButton(texts["back"], callback_data="back_to_restaurants")    )

    try:
        logging.info(f"Category message edited for user {cid}")
        bot.edit_message_text(text, cid, msg_id, reply_markup=markup, parse_mode="HTML")
    except Exception as e :
        logging.exception(f"Error editing category message for user {cid}: {e}")
        msg = bot.send_message(cid, text, reply_markup=markup, parse_mode="HTML")
        customer_context[cid]['category_message_id'] = msg.message_id
        logging.debug(f"Fallback message sent for category to user {cid}")


def show_food_at_index_for_customer(cid, success_message=None):
    data = customer_context.get(cid, {})
    if not data or 'foods' not in data or not data['foods']:
        logging.warning(f"User {cid} tried to view food but no items found")
        bot.send_message(cid, texts["no_food_in_category"])
        return

    index = data.get('food_index', 0)
    qty = data.get('food_qty', 1)
    foods = data['foods']
    food = foods[index]
    logging.info(f"User {cid} viewing food '{food['name']}' (ID: {food['id']}) at index {index} with qty {qty}")
    avg_score, review_count = get_food_rating_info(food['id'])

    caption = texts["food_info_card"].format(
    food=food,
    avg_score=avg_score,
    qty=qty
)


    if success_message:
        caption = f"{success_message}\n\n{caption}"

    photo_path = food.get('photo_path')
    photo_valid = photo_path and os.path.exists(photo_path) and os.path.getsize(photo_path) > 0
    if not photo_valid:
        logging.warning(f"Photo not found or empty for food ID {food['id']} | path: {photo_path}")

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["previous"], callback_data="cust_food_prev"),
        InlineKeyboardButton(texts["next"], callback_data="cust_food_next")
    )
    markup.add(
        InlineKeyboardButton("➖", callback_data="cust_decrease_qty"),
        InlineKeyboardButton(f"{qty}", callback_data="noop"),
        InlineKeyboardButton("➕", callback_data="cust_increase_qty")
    )
    markup.add(
        InlineKeyboardButton(texts["reviews_count"].format(review_count=review_count), callback_data=f"cust_view_reviews_{food['id']}")
    )
    markup.add(
        InlineKeyboardButton(texts["add_to_cart"], callback_data=f"cust_add_to_cart_{food['id']}"),
        InlineKeyboardButton(texts["cart"], callback_data="cust_view_cart")
    )
    
    entry_source = data.get('food_entry_source', 'restaurant')

    if entry_source == "restaurant":
        markup.add(
            InlineKeyboardButton(texts["back"], callback_data=f"view_restaurant_{data['res_id']}")
        )
    elif entry_source == "category":
        markup.add(
            InlineKeyboardButton(texts["back"], callback_data=f"cust_view_categories_{data['res_id']}")
        )
    

    prev_msg_id = data.get('food_message_id')
    prev_photo = data.get('food_has_photo', False)

    try:
        if photo_valid:
            with open(photo_path, 'rb') as photo:
                media = InputMediaPhoto(photo, caption=caption, parse_mode="HTML")
                if prev_msg_id and prev_photo:
                    bot.edit_message_media(chat_id=cid, message_id=prev_msg_id, media=media, reply_markup=markup)
                    logging.info(f"Edited food photo message for user {cid}")
                else:
                    msg = bot.send_photo(cid, photo, caption=caption, reply_markup=markup, parse_mode="HTML")
                    customer_context[cid]['food_message_id'] = msg.message_id
                    customer_context[cid]['food_has_photo'] = True
                    logging.info(f"Sent new food photo message for user {cid}")
        else:
            caption += texts["error_no_food_photo"]
            if prev_msg_id and not prev_photo:
                bot.edit_message_text(caption, cid, prev_msg_id, reply_markup=markup, parse_mode="HTML")
                logging.info(f"Edited food text message without photo for user {cid}")
            else:
                msg = bot.send_message(cid, caption, reply_markup=markup, parse_mode="HTML")
                customer_context[cid]['food_message_id'] = msg.message_id
                customer_context[cid]['food_has_photo'] = False
                logging.info(f"Sent new food text message without photo for user {cid}")

    except Exception as e:
        logging.exception(f"Error displaying food for user {cid}: {e}")        
        error_caption = caption + "\n❌ ارسال با خطا مواجه شد."
        msg = bot.send_message(cid, error_caption, reply_markup=markup, parse_mode="HTML")
        customer_context[cid]['food_message_id'] = msg.message_id
        customer_context[cid]['food_has_photo'] = False
    customer_context[cid]['food_index'] = index
    customer_context[cid]['food_qty'] = qty


def show_cart_for_customer(cid):
    customer_id = customer_context.get(cid, {}).get('customer_id')
    if not customer_id:
        logging.warning(f"Customer ID not found for user {cid}")
        bot.send_message(cid, texts["customer_id_not_found"])
        return

    items = get_cart_by_customer_id(customer_id)
    logging.info(f"User {cid} requested cart view | items found: {len(items)}")
    if not items:
        logging.debug(f"Cart is empty for customer {customer_id}")
        bot.send_message(cid, texts["empty_cart"])
        return

    res_id = items[0].get('res_id')
    if res_id:
        customer_context[cid]['res_id'] = res_id
        logging.debug(f"res_id set from cart for user {cid}: {res_id}")
    else:
        logging.warning(f"Cart items missing res_id for user {cid}")

    total_price = sum(item['quantity'] * item['unit_price'] for item in items)
    text = texts["cart_header"]
    for item in items:
        text += f"🍽 {item['name']} × {item['quantity']} = {item['quantity'] * item['unit_price']} \n"
    text +=texts["cart_total"].format(total_price=total_price)
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["empty_shopping_cart"], callback_data="cust_clear_cart"),
        InlineKeyboardButton(texts["confirm_order"], callback_data="cust_checkout")
    )

    source = customer_context[cid]['cart_source']
    if source == "panel":
        back_cb = "cust_customer_panel"
    elif source == "category":
        back_cb = f"cust_view_categories_{customer_context[cid]['res_id']}"
    else:
        back_cb = f"view_restaurant_{customer_context[cid]['res_id']}"


    markup.add(
        InlineKeyboardButton(texts["back"], callback_data=back_cb)
    )

    bot.send_message(cid, text, reply_markup=markup, parse_mode="HTML")
    logging.info(f"Cart message sent to user {cid}")



def show_final_order_summary(cid, order_id):
    logging.info(f"User {cid} requested final order summary for order #{order_id}")
    items = get_order_items(order_id)
    info = get_customer_info_by_order(order_id)  
    restaurant_name = get_restaurant_name_by_order(order_id)
    address = get_address_by_order(order_id)

    total_price = sum(item['quantity'] * item['unit_price'] for item in items)
    full_name = f"{info['first_name']} {info['last_name']}"
    logging.debug(f"Order #{order_id} summary: {len(items)} items, total {total_price} تومان")
    text = texts["order_summary"].format(restaurant_name=restaurant_name)
    for item in items:
        text += f"🍽 {item['name']} × {item['quantity']} = {item['quantity'] * item['unit_price']} \n"

    text += texts["total_price"].format(total_price=total_price)
    text +=texts["customer_name"].format(full_name=full_name)
    text += texts["customer_address"].format(address=address)

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["finalize_order"], callback_data=f"finalize_order_{order_id}"),
        InlineKeyboardButton(texts["cancel_order"], callback_data=f"cancel_order_{order_id}")
    )
    bot.send_message(cid, text, reply_markup=markup, parse_mode="HTML")
    logging.info(f"Final order summary sent to user {cid} for order #{order_id}")


@bot.callback_query_handler(func=lambda call: True)
def handle_customer_callback(call):
    cid = call.message.chat.id
    data = call.data
    customer_id = customer_context.get(cid, {}).get('customer_id')

    logging.debug(f"Callback received from user {cid}: {data}")
    if data == "view_restaurants_":
        customer_id = customer_context[cid].get('customer_id')
        if not customer_id:
            logging.warning(f"Customer ID not found for user {cid}")
            bot.send_message(cid, texts["user_id_not_found"])
            return

        city = get_customer_city(customer_id)
        restaurants = get_restaurants_by_city(city)
        logging.info(f"User {cid} requested restaurants in city '{city}' | found: {len(restaurants)}")

        if not restaurants:
            bot.edit_message_text(texts["no_restaurants_in_city"], cid, call.message.message_id)
            return

        customer_context[cid] = customer_context.get(cid, {})
        customer_context[cid]['restaurants'] = restaurants
        customer_context[cid]['res_index'] = 0
        customer_context[cid].pop('food_message_id', None)  

        show_restaurant_details(cid, call.message.message_id)

    
    elif data == 'res_next':
        if len(customer_context[cid]['restaurants']) > 1 and customer_context[cid]['res_index'] < len(customer_context[cid]['restaurants']) - 1:
            customer_context[cid]['res_index'] += 1
            logging.debug(f"User {cid} navigated to next restaurant | index: {customer_context[cid]['res_index']}")
            show_restaurant_details(cid, call.message.message_id)
        else:
            logging.info(f"User {cid} tried to go next but already at last restaurant")
            bot.answer_callback_query(call.id,texts["only_one_restaurant"], show_alert=False)

    elif data == 'res_prev':
        if len(customer_context[cid]['restaurants']) > 1 and customer_context[cid]['res_index'] > 0:
            customer_context[cid]['res_index'] -= 1
            logging.debug(f"User {cid} navigated to previous restaurant | index: {customer_context[cid]['res_index']}")
            show_restaurant_details(cid, call.message.message_id)
        else:
            logging.info(f"User {cid} tried to go previous but already at first restaurant")
            bot.answer_callback_query(call.id,texts["only_one_restaurant"], show_alert=False)

    elif data.startswith('cust_view_categories_'):
        try:
            res_id = int(data.split('_')[-1])
        except ValueError:
            logging.error(f"Invalid restaurant ID in callback: {data}")
            bot.send_message(cid, texts["restaurant_id_not_found_error"])
            return

        categories = get_categories_by_restaurant(res_id)
        if not categories:
            logging.warning(f"No categories found for restaurant ID {res_id}")
            bot.edit_message_text(texts["no_categories"], cid, call.message.message_id)
            return

        customer_context[cid]['categories'] = categories
        customer_context[cid]['cat_index'] = 0
        customer_context[cid]['res_id'] = res_id
        customer_context[cid].pop('food_message_id', None)  
        show_category_at_index_for_customer(cid, call.message.message_id)

    elif data.startswith("view_foods_in_cat_"):
        try:
            parts = data.split('_')
            cat_id = int(parts[4])
            res_id = int(parts[5])
            logging.info(f"User {cid} requested foods in category {cat_id} for restaurant {res_id}")
        except (IndexError, ValueError):
            logging.error(f"Invalid category or restaurant ID in callback: {data}")
            bot.answer_callback_query(call.id, texts["invalid_category_info"])
            return
    
        foods = get_foods_by_category_and_restaurant(cat_id, res_id)
        if not foods:
            logging.warning(f"No foods found in category {cat_id} for restaurant {res_id}")
            bot.answer_callback_query(call.id,texts["empty_category"])
            return

        cat_msg_id = customer_context.get(cid, {}).pop('category_message_id', None)
        if cat_msg_id:
            try:
                bot.delete_message(cid, cat_msg_id)
                logging.debug(f"Deleted previous category message for user {cid}")
            except Exception as e:
                logging.exception(f"Error deleting category message for user {cid}: {e}")

        customer_context[cid]['foods'] = foods
        customer_context[cid]['food_index'] = 0
        customer_context[cid]['food_qty'] = 1
        customer_context[cid]['food_entry_source'] = "category"
        customer_context[cid]['res_id'] = res_id

        show_food_at_index_for_customer(cid)

    elif data == 'cust_cat_next':
        if len(customer_context[cid]['categories']) > 1:
            customer_context[cid]['cat_index'] = (customer_context[cid]['cat_index'] + 1) % len(customer_context[cid]['categories'])
            logging.debug(f"User {cid} navigated to next category | index: {customer_context[cid]['cat_index']}")
            show_category_at_index_for_customer(cid, call.message.message_id)
        else:
            logging.info(f"User {cid} tried to go next but only one category exists")
            bot.answer_callback_query(call.id, texts["single_category"])

    elif data == 'cust_cat_prev':
        if len(customer_context[cid]['categories']) > 1:
            customer_context[cid]['cat_index'] = (customer_context[cid]['cat_index'] - 1) % len(customer_context[cid]['categories'])
            logging.debug(f"User {cid} navigated to previous category | index: {customer_context[cid]['cat_index']}")
            show_category_at_index_for_customer(cid, call.message.message_id)
        else:
            logging.info(f"User {cid} tried to go previous but only one category exists")
            bot.answer_callback_query(call.id, texts["single_category"])

    elif data == 'cust_food_next':
        if 'foods' in customer_context[cid] and customer_context[cid]['foods']:
            customer_context[cid]['food_index'] = (customer_context[cid]['food_index'] + 1) % len(customer_context[cid]['foods'])
            logging.debug(f"User {cid} navigated to next food | index: {customer_context[cid]['food_index']}")
            show_food_at_index_for_customer(cid)

    elif data == 'cust_food_prev':
        if 'foods' in customer_context[cid] and customer_context[cid]['foods']:
            customer_context[cid]['food_index'] = (customer_context[cid]['food_index'] - 1) % len(customer_context[cid]['foods'])
            logging.debug(f"User {cid} navigated to previous food | index: {customer_context[cid]['food_index']}")
            show_food_at_index_for_customer(cid)

    elif data == 'cust_increase_qty':
        customer_context[cid]['food_qty'] += 1
        logging.debug(f"User {cid} increased quantity to {customer_context[cid]['food_qty']}")
        show_food_at_index_for_customer(cid)

    elif data == 'cust_decrease_qty':
        if customer_context[cid]['food_qty'] > 1:
            customer_context[cid]['food_qty'] -= 1
            logging.debug(f"User {cid} decreased quantity to {customer_context[cid]['food_qty']}")
            show_food_at_index_for_customer(cid)
        else:
            logging.info(f"User {cid} tried to decrease quantity below 1")
            bot.answer_callback_query(call.id, texts["order_minimum_error"])

    elif data.startswith('cust_add_to_cart_'):
        try:
            food_id = int(data.split('_')[-1])
            qty = customer_context[cid].get('food_qty', 1)
            customer_id = customer_context[cid].get('customer_id')
            logging.info(f"User {cid} adding food ID {food_id} to cart with quantity {qty}")
        except Exception as e:
            logging.exception(f"Error parsing food ID or quantity for user {cid}: {e}")
            bot.send_message(cid, texts["add_to_cart_error"])
            return

        if not customer_id:
            logging.warning(f"Customer ID not found for user {cid}")
            bot.send_message(cid, texts["customer_id_not_found"])
            return
        
        add_to_cart(customer_id, food_id, qty)
        bot.answer_callback_query(call.id, texts["added_to_cart"].format(qty=qty))
        logging.debug(f"Food ID {food_id} added to cart for customer {customer_id}")
  
    elif data == "cust_view_cart":
        logging.info(f"User {cid} triggered 'cust_view_cart'")
        if 'foods' in customer_context[cid]:
            customer_context[cid]['cart_source'] = "food_list"
            logging.debug(f"Cart source set to 'food_list' for user {cid}")
        else:
            customer_context[cid]['cart_source'] = "panel"
            logging.debug(f"Cart source set to 'panel' for user {cid}")

        items = get_cart_by_customer_id(customer_id)
        logging.debug(f"Retrieved {len(items)} items from cart for customer {customer_id}")

        if not items:
            logging.info(f"Cart is empty for customer {customer_id}")
            back_target = "cust_customer_panel" if customer_context[cid]['cart_source'] == "panel" else "cust_back_to_food"
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(texts["back"], callback_data=back_target))
            return

        total_price = sum(item['quantity'] * item['unit_price'] for item in items)
        logging.debug(f"Total cart price for customer {customer_id}: {total_price} ")
        text = texts["cart_header"]
        for item in items:
            logging.debug(f" {item['name']} × {item['quantity']} = {item['quantity'] * item['unit_price']} \n")
            text += f"🍽 {item['name']} × {item['quantity']} = {item['quantity'] * item['unit_price']} \n"
        text += texts["cart_total"].format(total_price=total_price)

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["empty_shopping_cart"], callback_data="cust_clear_cart"),
            InlineKeyboardButton(texts["confirm_order"], callback_data="cust_checkout")
        )
        back_target = "cust_customer_panel" if customer_context[cid]['cart_source'] == "panel" else "cust_back_to_food"
        markup.add(
            InlineKeyboardButton(texts["back"], callback_data=back_target)
        )
        bot.send_message(cid, text, reply_markup=markup, parse_mode="HTML")
        logging.info(f"Cart message updated for user {cid}")

    elif data == "cust_clear_cart":
        logging.info(f"User {cid} requested to clear cart")
        if clear_cart(customer_id):
            logging.debug(f"Cart cleared successfully for customer {customer_id}")
            bot.answer_callback_query(call.id,texts["cart_emptied"])
            back_target = "cust_customer_panel" if customer_context[cid].get('cart_source') == "panel" else "cust_back_to_food"
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(texts["back"], callback_data=back_target))
            bot.edit_message_text(texts["empty_cart"], cid, call.message.message_id, reply_markup=markup)
        else:
            logging.error(f"Failed to clear cart for customer {customer_id}")
            bot.answer_callback_query(call.id, texts["empty_cart_error"])
            
    elif data == "cust_checkout":
        logging.info(f"User {cid} initiated checkout")
        items = get_cart_by_customer_id(customer_id)
        if not items:
            logging.warning(f"Checkout failed: cart is empty for customer {customer_id}")
            bot.answer_callback_query(call.id, texts["empty_cart"])
            return

        total_price = sum(item['quantity'] * item['unit_price'] for item in items)
        res_id = customer_context[cid].get('res_id')
        if not res_id:
            res_id = items[0].get('res_id')
            if not res_id:
                logging.error(f"Restaurant ID missing during checkout for user {cid}")
                bot.answer_callback_query(call.id, texts["restaurant_id_not_found_error"])
                return
            customer_context[cid]['res_id'] = res_id

        customer_info = get_customer_info(customer_id)
        loc_id = customer_info['loc_id']
        order_id = insert_order(customer_id, items, res_id, loc_id)
        logging.info(f"Order #{order_id} created for customer {customer_id} with total {total_price} ")
        text = texts["order_details_header"]
        for item in items:
            text += f"🍽 {item['name']} × {item['quantity']} = {item['quantity'] * item['unit_price']:,} \n"
        text += texts["total_price"].format(total_price=total_price)
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["continue"], callback_data=f"confirm_order_{order_id}"),
            InlineKeyboardButton(texts["cancel"], callback_data=f"cancel_order_{order_id}")
        )
        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup, parse_mode="HTML")

    elif data.startswith("cust_view_reviews_"):
        food_id = int(data.split('_')[-1])
        reviews = get_food_reviews(food_id)  
        if not reviews:
            logging.debug(f"No reviews found for food ID {food_id}")
            bot.answer_callback_query(call.id, texts["no_reviews"], show_alert=True)
            return

        text = texts["food_reviews_header"]
        for r in reviews:
            text += f"👤 {r['first_name']} {r['last_name']}\n📝 {r['comment']}\n\n"

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["back"], callback_data="cust_back_to_food")
        )
        bot.send_message(cid, text, reply_markup=markup, parse_mode="HTML")

    elif data.startswith("confirm_order_"):
        order_id = int(data.split('_')[-1])
        customer_id = customer_context[cid]['customer_id']
        logging.info(f"User {cid} confirming order #{order_id}")
        locations = get_customer_locations(customer_id)
        if not locations:
            logging.warning(f"No address found for customer {customer_id} during order confirmation")
            bot.answer_callback_query(call.id, texts["no_address_yet"])
            customer_context[cid]['awaiting_address_for_order'] = order_id
            customer_context[cid]['awaiting_address_name_for_order'] = True
            bot.send_message(cid,texts["enter_address_name"])
            return

        text =texts["select_delivery_address"]
        markup = InlineKeyboardMarkup()
        for loc in locations:
            btn_text = f"{loc['name']} - {loc['address'][:30]}..."
            markup.add(InlineKeyboardButton(btn_text, callback_data=f"use_address_{order_id}_{loc['id']}"))
        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup, parse_mode="HTML")

    elif data.startswith("use_address_"):
        parts = data.split('_')
        order_id = int(parts[-2])
        location_id = int(parts[-1])
        logging.info(f"User {cid} selected address {location_id} for order #{order_id}")
        set_order_location(order_id, location_id)
        show_final_order_summary(cid, order_id)

    elif data.startswith("finalize_order_"):
        order_id = int(data.split('_')[-1])
        logging.info(f"User {cid} finalized order #{order_id}")
        bot.answer_callback_query(call.id, texts["order_registered"])

        bot.edit_message_text(texts["order_success"], cid, call.message.message_id)
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["download_invoice"], callback_data=f"download_invoice_{order_id}"),
            InlineKeyboardButton(texts["back"], callback_data="back_to_customer_panel")
        )

        bot.send_message(cid,texts["choose_option_prompt"], reply_markup=markup)

    elif data.startswith("cancel_order_"):
        order_id = int(data.split('_')[-1])
        logging.info(f"User {cid} canceled order #{order_id}")
        delete_order(order_id)
        bot.answer_callback_query(call.id, texts["order_deleted"])
        show_customer_panel(cid)

    elif data.startswith("download_invoice_"):
        order_id = int(data.split('_')[-1])
        logging.info(f"User {cid} requested invoice download for order #{order_id}")
        try:
            xlsx_path = generate_invoice_files(order_id)  
            with open(xlsx_path, "rb") as doc:
                bot.send_document(cid, doc, caption=texts["excel_invoice"])
            markup = InlineKeyboardMarkup()
            markup.add(
                InlineKeyboardButton(texts["back"], callback_data="back_to_customer_panel")
            )
            bot.send_message(cid, texts["done_return_panel"], reply_markup=markup)
            logging.info(f"Invoice sent successfully for order #{order_id}")
        except Exception as e:
            logging.exception(f"Error generating invoice for order #{order_id}: {e}")
            bot.answer_callback_query(call.id,texts["invoice_creation_error"])
            bot.send_message(cid,texts["invoice_creation_error"])

    elif data.startswith("view_all_foods_"):
        res_id = int(data.split('_')[-1])
        logging.info(f"User {cid} requested all foods for restaurant {res_id}")
        foods = get_all_foods_by_restaurant(res_id)
        if not foods:
            logging.warning(f"No foods found for restaurant {res_id}")
            bot.answer_callback_query(call.id, texts["no_food_in_restaurant"])
            return
        cat_msg_id = customer_context.get(cid, {}).pop('category_message_id', None)
        if cat_msg_id:
            try:
                bot.delete_message(cid, cat_msg_id)
                logging.debug(f"Deleted category message for user {cid}")
            except Exception as e:
                logging.exception(f"Error deleting category message for user {cid}: {e}")

        customer_context[cid]['foods'] = foods
        customer_context[cid]['food_index'] = 0
        customer_context[cid]['food_qty'] = 1
        customer_context[cid]['res_id'] = res_id
        customer_context[cid]['food_entry_source'] = "restaurant"

        show_food_at_index_for_customer(cid)
    
    elif data == "my_orders":
        customer_id = customer_context[cid]['customer_id']
        logging.info(f"User {cid} requested order history")
        orders = get_customer_orders(customer_id)

        if not orders:
            logging.info(f"No orders found for customer {customer_id}")
            bot.answer_callback_query(call.id, texts["no_orders_yet"])
            return

        text = texts["orders_section_customer"]
        markup = InlineKeyboardMarkup()

        for order in orders:
            logging.debug(f"Order #{order['id']} | {order['restaurant_name']} | {order['total_price']} tomans")
            text += texts["order_id"].format(id=order["id"])
            text += texts["order_restaurant"].format(restaurant_name=order["restaurant_name"])
            text += texts["order_address"].format(address=order["address"])
            text += texts["order_date"].format(date=order["date"].strftime("%Y-%m-%d %H:%M"))
            text += texts["order_total_price"].format(total_price=order["total_price"])
            text += "----------------------\n"

            markup.add(
                InlineKeyboardButton(
                    texts["order_details"].format(order_id=order["id"]),
                    callback_data=f"order_details_{order['id']}"
                )
            )
        markup.add(InlineKeyboardButton(texts["back"], callback_data="back_to_customer_panel"))

        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup, parse_mode="HTML")

    elif data.startswith("order_details_"):
        order_id = int(data.split('_')[-1])
        logging.info(f"User {cid} requested details for order #{order_id}")
        rest_info = get_restaurant_info_by_order(order_id)
        cust_info = get_customer_info_by_order(order_id)
        items = get_order_items(order_id)
        text = texts["order_id_line"].format(order_id=order_id)
        text += texts["order_restaurant_name"].format(restaurant_name=rest_info['restaurant_name'])
        text += texts["order_restaurant_address"].format(restaurant_address=rest_info['restaurant_address'])
        text += texts["order_restaurant_phone"].format(restaurant_phone=rest_info['restaurant_phone'])
        text += texts["order_customer_name"].format(first_name=cust_info['first_name'],last_name=cust_info['last_name'])
        text += texts["order_customer_address"].format(address=cust_info['address'])
        text += texts["order_customer_phone"].format(phone=cust_info['phone'])
        text += texts["order_items_title"]
        total_price = 0
        for item in items:
            line_total = item['quantity'] * item['unit_price']
            total_price += line_total
            logging.debug(f"Order item: {item['name']} × {item['quantity']} = {line_total} ")
            text += texts["order_item_line"].format(name=item['name'],quantity=item['quantity'],line_total=line_total)
        text += texts["total_price_line"].format(total_price=total_price)
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(texts["back"], callback_data="my_orders"))

        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup, parse_mode="HTML")

    elif data == "customer_settings":
        logging.info(f"User {cid} opened customer settings")
        text = texts["customer_settings"]
        text += texts["customer_settings_info"]

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["edit_info"], callback_data="edit_customer_info"),
            InlineKeyboardButton(texts["add_new_address"] , callback_data="add_new_address"),
            InlineKeyboardButton(texts["guide"], callback_data="show_help"),
            InlineKeyboardButton(texts["back"], callback_data="back_to_customer_panel")
        )

        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup, parse_mode="HTML")
    
    elif data == "edit_customer_info":
        customer_id = customer_context[cid]['customer_id']
        logging.info(f"User {cid} opened edit customer info panel")
        info = get_customer_info(customer_id)

        text = texts["customer_info"].format(
                first_name=info.get("first_name", texts["not_set"]),
                last_name=info.get("last_name", texts["not_set"]),
                phone=info.get("phone", texts["not_set"]),
                username=info.get("username", texts["not_set"])
            )

        addresses = info.get("addresses", [])
        if addresses:
            for i, addr in enumerate(addresses, 1):
                text += f"\n  {i}. {addr}"
        else:
            text += texts["not_set"]

        text += texts["edit_field_prompt"]
        markup = InlineKeyboardMarkup()
        if info.get("first_name"):
            markup.add(InlineKeyboardButton(texts["edit_first_name"], callback_data="edit_field_first_name"))
        if info.get("last_name"):
            markup.add(InlineKeyboardButton(texts["edit_last_name"], callback_data="edit_field_last_name"))
        if info.get("phone"):
            markup.add(InlineKeyboardButton(texts["phone_label"], callback_data="edit_field_phone"))
        if info.get("username"):
            markup.add(InlineKeyboardButton(texts["username_label"], callback_data="edit_field_username"))
        markup.add(InlineKeyboardButton(texts["addresses_label"], callback_data="edit_field_address"))
        markup.add(InlineKeyboardButton(texts["password_label"], callback_data="edit_field_password"))
        markup.add(InlineKeyboardButton(texts["back"], callback_data="customer_settings"))
        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup, parse_mode="HTML")

    elif data.startswith("edit_field_"):
        field = data[len("edit_field_"):]  
        logging.info(f"User {cid} selected field '{field}' for editing")
        if field == "password":
            customer_context[cid]['awaiting_password_check'] = True
            bot.send_message(cid, texts["enter_current_password"])
        elif field == "address":
            show_address_edit_menu(cid)
        else:
            if cid not in customer_context:
                customer_context[cid] = {}
            customer_context[cid]['awaiting_field_edit'] = field
            bot.send_message(cid, texts["enter_new_value"].format(field=field), parse_mode="HTML")

    elif data == "add_new_address":
        logging.info(f"User {cid} started adding a new address")
        customer_context[cid]['awaiting_address_name_for_order'] = True 
        bot.send_message(cid,texts["enter_address_name"])

    elif data == "back_to_restaurants":
        logging.info(f"User {cid} requested to go back to restaurant list")
        if 'restaurants' in customer_context[cid] and customer_context[cid]['restaurants']:
            show_restaurant_details(cid, call.message.message_id)
        else:
            logging.warning(f"Restaurant list not found for user {cid}")
            bot.send_message(cid, texts["restaurants_not_found"])

    elif data.startswith("view_restaurant_"):
        res_id = int(data.split("_")[-1])
        logging.info(f"User {cid} requested to view restaurant ID {res_id}")
        for idx, r in enumerate(customer_context[cid].get('restaurants', [])):
            if r['id'] == res_id:
                customer_context[cid]['res_index'] = idx
                logging.debug(f"Restaurant index set to {idx} for user {cid}")
                break
        show_restaurant_details(cid, call.message.message_id)


    elif data == "show_help":
        logging.info(f"User {cid} requested help guide")
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["back"], callback_data="back_to_customer_panel")
        )
        bot.send_message(cid, texts["usage_guide"], reply_markup=markup, parse_mode="HTML")

    elif data == "cust_customer_panel":
        logging.info(f"User {cid} returned to customer panel via 'cust_customer_panel'")
        show_customer_panel(cid)

    elif data == "cust_back_to_food":
        logging.info(f"User {cid} returned to food view via 'cust_back_to_food'")
        show_food_at_index_for_customer(cid)

    elif data == 'back_to_customer_panel':
        logging.info(f"User {cid} returned to customer panel via 'back_to_customer_panel'")
        show_customer_panel(cid)

    elif data == "cust_back_to_food":
        logging.info(f"User {cid} returned to food view via 'cust_back_to_food'")
        show_food_at_index_for_customer(cid)

    elif data == "logout":
        logging.info(f"User {cid} logged out")
        if cid in customer_context:
            del customer_context[cid]
            logging.debug(f"Customer context cleared for user {cid}")
        bot.edit_message_text(texts["logged_out"], cid, call.message.message_id)
        show_customer_panel(cid)
