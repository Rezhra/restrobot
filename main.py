import mysql.connector
from Config import DatabaseName,config
from DDL import * 
from DML import *
from restaurant_panel import *
import telebot
from telebot.types import ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton, KeyboardButton
import os
import time
from texts import texts
import requests
from restaurant_panel import show_restaurant_panel, handle_restaurant_callback
from customer_Panel import *
from telebot.types import InputMediaPhoto
from globals import *
import re
import logging

logging.basicConfig(filename='bot.log',level=logging.DEBUG,format='%(asctime)s - %(levelname)s - %(message)s')

bot = telebot.TeleBot(API_TOKEN)

def clean_number(text):
    cleaned = re.sub(r'[^\d.]', '', text)
    logging.debug(f"clean_number: input='{text}' → cleaned='{cleaned}'")
    return cleaned


def set_step(cid, new_step):
    old_step = user_steps.get(cid)
    logging.info(f"Step change for user {cid}: {old_step} → {new_step}")
    if cid not in user_history:
        user_history[cid] = []
        logging.debug(f"Initialized history for user {cid}")
    if old_step:
        user_history[cid].append(old_step)
        logging.debug(f"Added {old_step} to history for user {cid}")
    user_steps[cid] = new_step

def go_back(cid):
    if cid in user_history and user_history[cid]:
        previous_step = user_history[cid][-1]
        logging.info(f"User {cid} going back to step: {previous_step}")
        user_steps[cid] = user_history[cid].pop()
        return user_steps[cid]
    logging.warning(f"User {cid} has no history to go back")
    return None

def save_photo(file_id, folder_path, filename):
    try:
        file_info = bot.get_file(file_id)
        logging.debug(f"Got file info for {file_id}: {file_info.file_path}")
        downloaded_file = bot.download_file(file_info.file_path)
        os.makedirs(folder_path, exist_ok=True)
        photo_path = os.path.join(folder_path, filename)
        with open(photo_path, 'wb') as f:
            f.write(downloaded_file)
            logging.info(f"Saved photo for {file_id} at {photo_path}")
        return photo_path
    except Exception as e:
        logging.error(f"Error saving photo {file_id}: {e}")
        return None


@bot.message_handler(commands=['start'])
def send_welcome(message):
    cid = message.chat.id
    logging.info(f"User {cid} sent /start command")
    user_status_message.pop(cid, None)
    logging.debug(f"Cleared previous status message for user {cid}")
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["register"], callback_data='register'),
        InlineKeyboardButton(texts["login"], callback_data='login'),
    )
    logging.debug(f"InlineKeyboardMarkup created for user {cid} with register/login buttons")
    try:
        message = bot.send_message(cid, texts["welcome"], reply_markup=markup)
        user_status_message[cid] = message.message_id
        logging.info(f"Welcome message sent to user {cid}, message_id={message.message_id}")
    except Exception as e:
        logging.error(f"Failed to send welcome message to user {cid}: {e}")


def listener(messages):
    for m in messages:
        if m.content_type == 'text':
            print(f"{m.chat.first_name} [{m.chat.id}]: {m.text}")
        elif m.content_type == 'photo':
            print(f"{m.chat.first_name} [{m.chat.id}]: New photo recieved")
        elif m.content_type == 'document':
            print(f"{m.chat.first_name} [{m.chat.id}]: New document recieved, filename: {m.document.filename}")
        else:
            print(f"{m.chat.first_name} [{m.chat.id}]: another content recieved: {m.content_type}")
bot.set_update_listener(listener)  


@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    cid = call.message.chat.id
    data = call.data
    logging.info(f"Callback received from user {cid}: data='{data}'")

    def update_status(text, markup=None):
        if cid in user_status_message:
            try:
                bot.edit_message_text(text, cid, user_status_message[cid], reply_markup=markup)
                logging.debug(f"Edited message for user {cid} with new text: '{text}'")
            except Exception as e:
                logging.error(f"Failed to edit message for user {cid}: {e}")
        else:
            try:
                message = bot.send_message(cid, text, reply_markup=markup)
                user_status_message[cid] = message.message_id
                logging.debug(f"Sent new message to user {cid}, message_id={message.message_id}")
            except Exception as e:
                logging.error(f"Failed to send message to user {cid}: {e}")

     
    if data == 'register':
        logging.info(f"User {cid} selected 'register'")
        role_markup = InlineKeyboardMarkup()
        role_markup.add(
            InlineKeyboardButton(texts["restaurant"], callback_data='role_restaurant'),
            InlineKeyboardButton(texts["customer"], callback_data='role_customer')
        )
        role_markup.add(
            InlineKeyboardButton(texts["back"], callback_data='back_to_main')
        )
        logging.debug(f"Role selection markup created for user {cid}")
        update_status(texts["get_role_reg"], markup=role_markup)
        set_step(cid, 'select_role')

    elif data == 'login':
        logging.info(f"User {cid} selected 'login'")
        role_markup = InlineKeyboardMarkup()
        role_markup.add(
            InlineKeyboardButton(texts["restaurant"], callback_data='login_restaurant'),
            InlineKeyboardButton(texts["customer"], callback_data='login_customer')
        )
        role_markup.add(InlineKeyboardButton(texts["back"], callback_data='back_to_main'))
        logging.debug(f"Login role selection markup created for user {cid}")
        update_status(texts["get_role_login"], markup=role_markup)
        set_step(cid, 'login_select_role')


    elif data == 'role_restaurant':
        logging.info(f"User {cid} selected role: restaurant")
        user_data.setdefault(cid, {})
        user_data[cid] = {}                          
        user_data[cid]['role'] = 'restaurant'      
        set_step(cid, 'restaurant_name')            
        bot.send_message(cid, texts["get_restaurant_name"])
        logging.debug(f"Prompted user {cid} to enter restaurant name")


    elif data == 'role_customer':
        logging.info(f"User {cid} selected role: customer")
        user_data.setdefault(cid, {})
        customer_context.pop(cid, None)  
        user_data[cid] = {}
        user_data[cid]['role'] = 'customer'
        set_step(cid, 'customer_first_name')
        bot.send_message(cid, texts["get_name"])
        logging.debug(f"Prompted user {cid} to enter customer name")

    elif data == 'back_to_main':
        logging.info(f"User {cid} clicked 'back_to_main'")
        prev = go_back(cid)
        logging.debug(f"User {cid} returned to previous step: {prev}")
        if prev == 'register':
            send_welcome(call.message)
            logging.debug(f"Sent welcome message to user {cid} from register")
        elif prev == 'select_role':
            markup = InlineKeyboardMarkup()
            markup.add(
                InlineKeyboardButton(texts["restaurant"], callback_data='role_restaurant'),
                InlineKeyboardButton(texts["customer"], callback_data='role_customer')
            )
            markup.add(
                InlineKeyboardButton(texts["back"], callback_data='back_to_main')
            )
            update_status(texts["get_role_reg"], markup=markup)
            logging.debug(f"Returned user {cid} to role selection")
        else:
            send_welcome(call.message)
            logging.debug(f"Sent welcome message to user {cid} from unknown previous step")


    elif data == 'login_customer':
        logging.info(f"User {cid} selected login as customer")
        user_data.setdefault(cid, {})
        user_data[cid] = {'role': 'customer'}
        set_step(cid, 'login_customer_username')
        bot.send_message(cid, texts["get_username"])
        logging.debug(f"Prompted user {cid} to enter username for customer login")


    elif data == 'login_restaurant':
        logging.info(f"User {cid} selected login as restaurant")
        user_data.setdefault(cid, {})
        user_data[cid] = {'role': 'restaurant'}
        set_step(cid, 'login_restaurant_name')
        bot.send_message(cid,texts["get_restaurant_name"])
        logging.debug(f"Prompted user {cid} to enter restaurant name for login")


    restaurant_buttons = [
    'manage_menu', 'view_orders', 'restaurant_settings', 'manage_delivery',
    'logout_res', 'back_to_panel', 'manage_foods', 'manage_categories',
    'show_category', 'cat_next', 'cat_prev',
    'add_category', 'edit_category', 'remove_category',
    'food_next', 'food_prev', 'cancel_delete',
    'edit_food_options', 'edit_food_name', 'edit_food_price',
    'edit_food_desc', 'edit_food_photo', 'view_foods_full', 'add_food_general','show_restaurant_panel',
    'list_delivery_persons', 'view_delivery_by_status', 'view_active_deliveries',
    'add_delivery_person', 'remove_delivery_person', 'delete_dp_confirmed',
    'restaurant_guide','view_restaurant_info','edit_restaurant_name','edit_restaurant_image',
    'edit_restaurant_address','edit_restaurant_phone','edit_restaurant_description'
]

    restaurant_prefixes = [
    'show_foods_', 'edit_food_', 'delete_food_',
    'add_food_to_cat_', 'edit_cat_', 'delete_cat_',
    'confirm_delete_food_', 'confirm_delete_cat_', 'select_cat_for_food_',
    'view_orders_by_status_', 'view_order_details_', 'change_order_status_',
    'edit_delivery_', 'delete_delivery_', 'change_delivery_status_',
    'confirm_remove_dp_', 'filter_dp_status_', 'view_dp_details_', 'change_dp_status_'
]
    
    if data in restaurant_buttons or any(data.startswith(p) for p in restaurant_prefixes):
        logging.info(f"Restaurant callback triggered for user {cid}: data='{data}'")
        handle_restaurant_callback(call)
    
    customer_buttons = [
    "view_restaurants",
    "res_next", "res_prev",
    "cust_cat_next", "cust_cat_prev",
    "cust_increase_qty", "cust_decrease_qty",
    "customer_panel", "cust_view_cart",
    "my_orders", "cust_clear_cart",
    "customer_settings", "logout",
    "cust_food_next", "cust_food_prev",
    "cust_checkout", "cust_back_to_food",
    "back_to_restaurants",'back_to_customer_panel','go_back_customer',"edit_customer_info",
    "add_new_address","show_help","add_new_address","cust_customer_panel","cust_back_to_food"
]

    customer_prefixes = [
        "cust_view_categories_",
        "view_foods_",
        "view_foods_in_cat_",
        "cust_add_to_cart_",
        "cust_view_reviews_",
        "finalize_order_",
        "edit_address_",
        "use_address_",
        "cancel_order_",'order_details_',"edit_field_",
        "confirm_order_",'download_invoice_','view_restaurants_','view_all_foods_'
]
    if data in customer_buttons or any(data.startswith(p) for p in customer_prefixes):
            logging.info(f"Customer callback triggered for user {cid}: data='{data}'")
            handle_customer_callback(call)

def handle_customer_edit(cid, text):
    if cid in customer_context and customer_context[cid].get('awaiting_field_edit'):
        field = customer_context[cid].pop('awaiting_field_edit')
        new_value = text
        logging.info(f"User {cid} is editing field '{field}' with value '{new_value}'")
        if field == "username":
            if is_username_taken(new_value):
                logging.warning(f"Username '{new_value}' already taken for user {cid}")
                bot.send_message(cid,texts["username_exists"])
                customer_context[cid]['awaiting_field_edit'] = field
                return True
                
        customer_id = customer_context[cid]['customer_id']
        update_customer_field(customer_context[cid]['customer_id'], field, new_value)
        logging.info(f"Updated field '{field}' for customer {customer_id}")
        bot.send_message(cid, texts["field_edited"].format(field=field))
        show_customer_panel(cid)
        return True

    elif cid in customer_context and customer_context[cid].get('awaiting_password_check'):
        customer_context[cid].pop('awaiting_password_check')
        current_password = text
        customer_id = customer_context[cid]['customer_id']
        logging.info(f"User {cid} submitted password for verification")


        if not check_customer_password(customer_id, current_password):
            logging.warning(f"Incorrect password attempt by user {cid}")
            bot.send_message(cid,texts["wrong_password"])
            return True
        
        customer_context[cid]['awaiting_field_edit'] = "password"
        logging.debug(f"User {cid} passed password check, prompting for new password")
        bot.send_message(cid, texts["get_new_password"])
        return True

    elif customer_context.get(cid, {}).get('awaiting_address_name_for_order'):
        customer_context[cid].pop('awaiting_address_name_for_order')
        customer_context[cid]['awaiting_address_for_order'] = True
        customer_context[cid]['new_address_name'] = text
        customer_id = customer_context[cid]['customer_id']
        locations = get_customer_locations(customer_id)
        last_city = locations[-1]['city'] if locations else "نامشخص"
        customer_context[cid]['new_address_city'] = last_city
        logging.info(f"User {cid} is adding new address '{text}' in city '{last_city}'")
        bot.send_message(cid,texts["auto_city_selected"].format(city=last_city))
        bot.send_message(cid,texts["get_full_address"].format(city=last_city))
        return True

    elif customer_context.get(cid, {}).get('awaiting_address_for_order'):
        name = customer_context[cid]['new_address_name']
        city = customer_context[cid]['new_address_city']
        address = text
        customer_id = customer_context[cid]['customer_id']
        logging.info(f"Saving new address for user {cid}: name='{name}', city='{city}', address='{address}'")
        save_new_address(customer_id, name, address, city)
        for key in ['awaiting_address_name_for_order', 'awaiting_address_for_order', 'new_address_name', 'new_address_city']:
            customer_context[cid].pop(key, None)

        bot.send_message(cid, texts["address_saved"].format(name=name, city=name))
        locations = get_customer_locations(customer_id)
        text_msg = texts["registered_addresses"]
        markup = InlineKeyboardMarkup()
        for loc in locations:
            btn_text = f"{loc['name']} - {loc['address'][:30]}..."
            markup.add(InlineKeyboardButton(btn_text, callback_data=f"use_address_order_{loc['id']}"))
        markup.add(InlineKeyboardButton(texts["back_to_main"], callback_data="back_to_customer_panel"))
        logging.debug(f"Sending updated address list to user {cid}")
        bot.send_message(cid, text_msg, reply_markup=markup)
        return True
    
    logging.debug(f"No matching edit context found for user {cid}")
    return False



def handle_customer_login(cid, step, text):
    if step == 'login_customer_username':
        logging.info(f"User {cid} entered username: {text}")
        user_data.setdefault(cid, {})
        user_data[cid]['username'] = text
        set_step(cid, 'login_customer_password')
        logging.debug(f"Step changed to 'login_customer_password' for user {cid}")
        bot.send_message(cid, texts["get_password"])
        return True

    elif step == 'login_customer_password':
        logging.info(f"User {cid} attempting login with password")
        user_data.setdefault(cid, {})
        username = user_data[cid]['username']
        password = text
        user = get_customer_by_username(username)
        if not user or user['password'] != password:
            logging.warning(f"Login failed for user {cid} with username '{username}'")
            bot.send_message(cid, texts["wrong_credentials"])
            return True

        location = get_location_by_customer_id(user['id'])
        user['city'] = location['city'] if location else "نامشخص"
        customer_context[cid] = {
            'user_info': user,
            'customer_id': user['id']
        }
        logging.info(f"User {cid} logged in successfully as '{username}' in city '{user['city']}'")
        show_customer_panel(cid)
        set_step(cid, 'customer_panel')
        logging.debug(f"Step set to 'customer_panel' for user {cid}")
        user_steps.pop(cid, None)
        user_data.pop(cid, None)
        user_history.pop(cid, None)
        return True
    logging.debug(f"No matching login step for user {cid}")
    return False


def handle_customer_register(cid, step, text):
    user_data.setdefault(cid, {}) 
    user_data[cid].setdefault('role', 'customer')
    logging.debug(f"Registration step '{step}' for user {cid} with input: '{text}'")

    if step == 'customer_first_name':
        if text.isdigit():
            logging.warning(f"User {cid} entered numeric first name: '{text}'")
            bot.send_message(cid,texts["invalid_name"])
            return True
        user_data.setdefault(cid, {})
        user_data[cid]['first_name'] = text
        set_step(cid, 'customer_last_name')
        logging.info(f"User {cid} set first name: '{text}'")
        bot.send_message(cid,texts["get_last_name"])
        return True

    elif step == 'customer_last_name':
        if text.isdigit():
            logging.warning(f"User {cid} entered numeric last name: '{text}'")
            bot.send_message(cid,texts["invalid_last_name"])
            return True
        user_data.setdefault(cid, {})
        user_data[cid]['last_name'] = text
        set_step(cid, 'customer_username')
        logging.info(f"User {cid} set last name: '{text}'")
        bot.send_message(cid,texts["get_username"])
        return True

    elif step == 'customer_username':
        user_data.setdefault(cid, {})
        user_data[cid]['username'] = text
        set_step(cid, 'customer_password')
        logging.info(f"User {cid} set username: '{text}'")
        bot.send_message(cid,texts["get_password"])
        return True

    elif step == 'customer_password':
        if len(text) < 4:
            logging.warning(f"User {cid} entered short password")
            bot.send_message(cid,texts["invalid_password_length"])
            return True
        user_data[cid]['password'] = text
        set_step(cid, 'customer_phone')
        logging.debug(f"User {cid} set password")
        bot.send_message(cid,texts["get_phone"])
        return True

    elif step == 'customer_phone':
        if not text.isdigit() or len(text) > 11:
            logging.warning(f"User {cid} entered invalid phone: '{text}'")
            bot.send_message(cid,texts["invalid_phone"])
            return True
        user_data.setdefault(cid, {})
        user_data[cid]['phone'] = text
        set_step(cid, 'customer_city')
        logging.info(f"User {cid} set phone: '{text}'")
        bot.send_message(cid,texts["get_city"])
        return True

    elif step == 'customer_city':
        user_data.setdefault(cid, {})
        user_data[cid]['city'] = text
        set_step(cid, 'customer_address')
        logging.info(f"User {cid} set city: '{text}'")
        bot.send_message(cid,texts["get_full_address"])
        return True

    elif step == 'customer_address':
        user_data.setdefault(cid, {})
        user_data[cid]['address'] = text
        set_step(cid, 'customer_location_name')
        logging.info(f"User {cid} set address")
        bot.send_message(cid,texts["get_address_name"])
        return True

    elif step == 'customer_location_name':
        user_data.setdefault(cid, {})
        try:
            user_data[cid]['location_name'] = text
            logging.info(f"User {cid} set location name: '{text}'")
            customer_id = insert_customer_and_get_id((
                user_data[cid]['first_name'],
                user_data[cid]['last_name'],
                user_data[cid]['username'],
                user_data[cid]['phone'],
                user_data[cid]['password'],
                user_data[cid]['role']
            ))
        
            if not customer_id:
                logging.error(f"Customer registration failed for user {cid}")
                bot.send_message(cid,texts["customer_registration_error"])
                return True
            user_data.setdefault(cid, {})
            insert_Location_all_data([(
                customer_id,
                user_data[cid]['location_name'],
                user_data[cid]['city'],
                user_data[cid]['address']
            )])
            logging.info(f"Customer {customer_id} registered successfully for user {cid}")
            bot.send_message(cid, texts["customer_registration_success"].format(
    first_name=user_data[cid]['first_name'],
    last_name=user_data[cid]['last_name'],
    username=user_data[cid]['username'],
    phone=user_data[cid]['phone'],
    city=user_data[cid]['city'],
    location_name=user_data[cid]['location_name'],
    address=user_data[cid]['address']
))
            user_data.setdefault(cid, {})
            customer_context[cid] = {
    'user_info': {
                    'id': customer_id,
                    'first_name': user_data[cid]['first_name'],
                    'last_name': user_data[cid]['last_name'],
                    'username': user_data[cid]['username'],
                    'phone': user_data[cid]['phone'],
                    'city': user_data[cid]['city']
                },
                'customer_id': customer_id
            }
            show_customer_panel(cid) 
            user_steps.pop(cid, None)
            user_data.pop(cid, None)
            user_history.pop(cid, None)

        except Exception as e:
            logging.exception(f"Exception during customer registration for user {cid}: {e}")
            bot.send_message(cid,texts["data_registration_error"])
        return True
    
    logging.debug(f"No matching registration step for user {cid}")
    return False


def handle_restaurant_register(cid, step, text):
    logging.debug(f"Restaurant registration step '{step}' for user {cid} with input: '{text}'")
    if step == 'restaurant_name':
        if text.isdigit():
            logging.warning(f"User {cid} entered numeric restaurant name: '{text}'")
            bot.send_message(cid,texts["no_numbers_allowed"])
            return True
        user_data.setdefault(cid, {})
        user_data[cid]['name'] = text
        logging.info(f"User {cid} set restaurant name: '{text}'")
        set_step(cid, 'restaurant_phone')
        bot.send_message(cid, texts["get_restaurant_phone"])
        return True

    elif step == 'restaurant_phone':
        if not text.isdigit() or len(text) > 11:
            logging.warning(f"User {cid} entered invalid phone: '{text}'")
            bot.send_message(cid,texts["invalid_restaurant_phone"])
            return True
        user_data.setdefault(cid, {})
        user_data[cid]['phone'] = text
        logging.info(f"User {cid} set restaurant phone: '{text}'")
        set_step(cid, 'restaurant_password')
        bot.send_message(cid,texts["get_restaurant_password"])
        return True

    elif step == 'restaurant_password':
        if len(text) < 4:
            logging.warning(f"User {cid} entered short password")
            bot.send_message(cid,texts["invalid_restaurant_password_length"])
            return True
        user_data.setdefault(cid, {})
        user_data[cid]['password'] = text
        logging.debug(f"User {cid} set restaurant password")
        set_step(cid, 'restaurant_address')
        bot.send_message(cid,texts["get_restaurant_address"])
        return True

    elif step == 'restaurant_address':
        user_data.setdefault(cid, {})
        user_data[cid]['address'] = text
        logging.info(f"User {cid} set restaurant address")
        set_step(cid, 'restaurant_description')
        bot.send_message(cid,texts["get_restaurant_description"])
        return True

    elif step == 'restaurant_description':
        user_data.setdefault(cid, {})
        user_data[cid]['description'] = text
        logging.info(f"User {cid} set restaurant description")
        set_step(cid, 'restaurant_city')
        bot.send_message(cid,texts["get_restaurant_city"])
        return True

    elif step == 'restaurant_city':
        user_data.setdefault(cid, {})
        user_data[cid]['city'] = text
        logging.info(f"User {cid} set restaurant city: '{text}'")
        set_step(cid, 'restaurant_photo')
        bot.send_message(cid,texts["get_restaurant_photo"])
        return True
    
    logging.debug(f"No matching restaurant registration step for user {cid}")
    return False

def handle_restaurant_login(cid, step, text):
    logging.debug(f"Restaurant login step '{step}' for user {cid} with input: '{text}'")
    if step == 'login_restaurant_name':
        user_data.setdefault(cid, {})
        user_data[cid]['name'] = text.strip()
        logging.info(f"User {cid} entered restaurant name: '{text.strip()}'")
        set_step(cid, 'login_restaurant_password')
        bot.send_message(cid,texts["restaurant_login_password"])
        return True  

    elif step == 'login_restaurant_password':
        user_data.setdefault(cid, {})
        restaurant_name = user_data[cid]['name']
        password = text.strip()
        logging.info(f"User {cid} attempting login for restaurant '{restaurant_name}'")
        restaurant = get_restaurant_by_name(restaurant_name)  

        if not restaurant:
            logging.warning(f"Restaurant '{restaurant_name}' not found for user {cid}")
            bot.send_message(cid,texts["restaurant_not_found"])
            set_step(cid, 'login_restaurant_name')
            return True

        if restaurant['password'] != password:
            logging.warning(f"Incorrect password for restaurant '{restaurant_name}' by user {cid}")
            bot.send_message(cid,texts["wrong_restaurant_password"])
            set_step(cid, 'login_restaurant_password')
            return True

        restaurant_context[cid] = {'res_id': restaurant['id']}
        logging.info(f"User {cid} logged in successfully to restaurant '{restaurant_name}'")
        show_restaurant_panel(cid)
        set_step(cid, 'restaurant_panel')

        user_steps.pop(cid, None)
        user_data.pop(cid, None)
        user_history.pop(cid, None)
        return True
    
    logging.debug(f"No matching login step for user {cid}")
    return False  


def handle_food_editing(cid, step, text):
    logging.debug(f"Food editing step '{step}' for user {cid} with input: '{text}'") 
    success_message = None
    if step == 'awaiting_new_food_name':
        user_data.setdefault(cid, {})
        food_id = user_data[cid]['editing_food_id']
        update_food_name(food_id, text)
        logging.info(f"Food name updated for food_id={food_id} by user {cid} to '{text}'")
        success_message = texts["food_name_updated"]
        if 'food_cat_id' not in user_data[cid]:
            logging.warning(f"food_cat_id missing for user {cid}")
            bot.send_message(cid, texts["food_info_incomplete"])
            return False
        cat_id = user_data[cid]['food_cat_id']
        res_id = user_data[cid]['restaurant_id']
        user_data[cid]['foods'] = get_foods_by_category_and_restaurant(cat_id, res_id)
        show_food_at_index(cid, success_message=success_message)
        return True

    elif step == 'awaiting_new_food_price':
        try:
            cleaned_text = clean_number(text)
            price = float(cleaned_text)
            user_data.setdefault(cid, {})
            food_id = user_data[cid]['editing_food_id']
            update_food_price(food_id, price)
            logging.info(f"Food price updated for food_id={food_id} by user {cid} to {price}")
            success_message = texts["food_price_updated"]
            cat_id = user_data[cid]['food_cat_id']
            res_id = user_data[cid]['restaurant_id']
            user_data[cid]['foods'] = get_foods_by_category_and_restaurant(cat_id, res_id)
            show_food_by_mode(cid, success_message=success_message)
            return True
        except Exception as e:
            logging.warning(f"Invalid price input by user {cid}: '{text}' → {e}")
            bot.send_message(cid,texts["only_numbers_allowed"])
            return True

    elif step == 'awaiting_new_food_desc':
        user_data.setdefault(cid, {})
        food_id = user_data[cid]['editing_food_id']
        update_food_description(food_id, text)
        logging.info(f"Food description updated for food_id={food_id} by user {cid}")
        success_message = texts["food_description_updated"]
        cat_id = user_data[cid]['food_cat_id']
        res_id = user_data[cid]['restaurant_id']
        user_data[cid]['foods'] = get_foods_by_category_and_restaurant(cat_id, res_id)
        show_food_at_index(cid, success_message=success_message)
        return True

    elif step == 'awaiting_food_name':
        user_data.setdefault(cid, {})
        user_data[cid]['new_food_name'] = text
        logging.info(f"User {cid} started adding new food: '{text}'")
        bot.send_message(cid,texts["get_food_price"])
        set_step(cid, 'awaiting_food_price')
        return True

    elif step == 'awaiting_food_price':
        user_data.setdefault(cid, {})
        try:
            price = float(text)
            user_data[cid]['new_food_price'] = price
            logging.info(f"User {cid} set new food price: {price}")
            bot.send_message(cid,texts["get_food_description"])
            set_step(cid, 'awaiting_food_description')
            return True
        except Exception as e:
            logging.warning(f"Invalid price input by user {cid}: '{text}' → {e}")
            bot.send_message(cid, texts["only_numbers_allowed"])
            return True

    elif step == 'awaiting_food_description':
        user_data.setdefault(cid, {})
        user_data[cid]['new_food_description'] = text
        logging.info(f"User {cid} set new food description")
        bot.send_message(cid,texts["get_food_photo"])
        set_step(cid, 'awaiting_food_photo')
        return True

    elif step == 'awaiting_category_name':
        category_name = text.strip()
        new_cat_id = add_category(category_name)
        if not new_cat_id:
            logging.warning(f"Duplicate category name attempted by user {cid}: '{category_name}'")
            bot.send_message(cid,texts["category_exists"])
            return True

        res_id = restaurant_context[cid]['res_id']
        insert_res_cat_all_data([(res_id, new_cat_id)])
        bot.send_message(cid,texts["category_added"].format(category_name=category_name))
        categories = get_categories_for_restaurant(res_id)
        user_data.setdefault(cid, {})
        user_data[cid]['categories'] = categories
        user_data[cid]['category_index'] = 0
        logging.info(f"New category '{category_name}' added for restaurant {res_id} by user {cid}")
        success_message = texts["category_added"]
        show_category_at_index(cid, success_message=success_message, new_message=True)
        return True
    
    logging.debug(f"No matching food editing step for user {cid}")
    return False

def handle_delivery_person(cid, step, text):
    logging.debug(f"Delivery person registration step '{step}' for user {cid} with input: '{text}'")
    user_data.setdefault(cid, {})
    if step == 'dp_first_name':
        user_data[cid].setdefault('new_dp', {})
        user_data[cid]['new_dp']['first_name'] = text.strip()
        logging.info(f"User {cid} set delivery person first name: '{text.strip()}'")
        msg = bot.send_message(cid,texts["get_delivery_last_name"])
        user_data[cid]['last_message_id'] = msg.message_id
        set_step(cid, 'dp_last_name')
        return True

    elif step == 'dp_last_name':
        user_data[cid].setdefault('new_dp', {})
        user_data[cid]['new_dp']['last_name'] = text.strip()
        logging.info(f"User {cid} set delivery person last name: '{text.strip()}'")
        msg = bot.send_message(cid, texts["get_delivery_phone"])
        user_data[cid]['last_message_id'] = msg.message_id
        set_step(cid, 'dp_phone')
        return True

    elif step == 'dp_phone':
        user_data[cid].setdefault('new_dp', {})
        user_data[cid]['new_dp']['phone'] = text.strip()
        user_data[cid]['new_dp']['status'] = texts["delivery_available"]
        logging.info(f"User {cid} set delivery person phone: '{text.strip()}'")
        try:
            res_id = restaurant_context.get(cid, {}).get('res_id')
            city = get_restaurant_city(res_id)
            dp = user_data[cid]['new_dp']

            insert_delivery_person_all_data([
                (dp['first_name'], dp['last_name'], dp['phone'], city, dp['status'])
            ])
            logging.info(f"Delivery person registered for restaurant {res_id} by user {cid}: {dp}")
            user_data.setdefault(cid, {})
            msg = bot.send_message(cid,texts["delivery_added"])
            user_data[cid]['last_message_id'] = msg.message_id

            list_delivery_persons(cid)
        except Exception as e:
            logging.exception(f"Exception during delivery person registration for user {cid}: {e}")
            bot.send_message(cid,texts["delivery_registration_error"])
        return True

    logging.debug(f"No matching delivery person registration step for user {cid}")
    return False

def handle_restaurant_edit(cid, step, text):
    logging.debug(f"Restaurant edit step '{step}' for user {cid} with input: '{text}'")
    res_id = restaurant_context.get(cid, {}).get('res_id')
    if not res_id:
        logging.error(f"Restaurant ID not found for user {cid}")
        bot.send_message(cid, texts["restaurant_id_error"])
        return True
    try:
        if step == 'awaiting_new_restaurant_name':
            update_restaurant_name(res_id, text.strip())
            logging.info(f"Restaurant name updated to '{text.strip()}' for restaurant {res_id} by user {cid}")
            bot.send_message(cid,  texts["restaurant_name_updated"].format(restaurant_name=text.strip()), parse_mode='HTML')
            show_updated_restaurant_info(cid, res_id)
            set_step(cid, None)
            return True

        elif step == 'awaiting_new_restaurant_phone':
            update_restaurant_phone(res_id, text.strip())
            logging.info(f"Restaurant phone updated to '{text.strip()}' for restaurant {res_id} by user {cid}")
            update_status_res(cid, texts["restaurant_phone_updated"])
            show_updated_restaurant_info(cid, res_id)
            set_step(cid, None)
            return True

        elif step == 'awaiting_new_restaurant_address':
            update_restaurant_address(res_id, text.strip())
            logging.info(f"Restaurant address updated to '{text.strip()}' for restaurant {res_id} by user {cid}")
            update_status_res(cid, texts["restaurant_address_updated"])
            show_updated_restaurant_info(cid, res_id)
            set_step(cid, None)
            return True

        elif step == 'awaiting_new_restaurant_description':
            update_restaurant_description(res_id, text.strip())
            logging.info(f"Restaurant description updated for restaurant {res_id} by user {cid}")
            update_status_res(cid,texts["restaurant_description_updated"])
            show_updated_restaurant_info(cid, res_id)
            set_step(cid, None)
            return True
        logging.debug(f"No matching restaurant edit step for user {cid}")
        return False
    
    except Exception as e:
        logging.exception(f"Exception during restaurant edit for user {cid}: {e}")
        bot.send_message(cid,texts["restaurant_update_error"])
        return True

def handle_photo_upload(cid, step, message):
    logging.debug(f"Photo upload step '{step}' for user {cid} with content type: '{message.content_type}'")
    user_data.setdefault(cid, {})
    if step == 'restaurant_photo' and message.content_type == 'photo':
        required_keys = ['name', 'phone', 'password', 'address', 'description', 'city', 'role']
        if any(not user_data[cid].get(k) for k in required_keys):
            logging.warning(f"User {cid} has incomplete restaurant data: {user_data[cid]}")
            bot.send_message(cid,texts["incomplete_info"])
            set_step(cid, 'select_role')
            return True

        try:
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            logging.info(f"User {cid} uploaded restaurant photo successfully")
        except Exception as e:
            logging.exception(f"Error downloading restaurant photo for user {cid}: {e}")
            bot.send_message(cid, texts["photo_receive_error"])
            return True
        user_data.setdefault(cid, {})
        restaurant_name = user_data[cid]['name'].strip().replace(' ', '_')
        folder_path = os.path.join('downloads', 'restaurants', restaurant_name)
        os.makedirs(folder_path, exist_ok=True)

        filename = f"{cid}_{int(time.time())}.jpg"
        photo_path = os.path.join(folder_path, filename)

        with open(photo_path, 'wb') as f:
            f.write(downloaded_file)
        user_data.setdefault(cid, {})
        user_data[cid]['photo_path'] = photo_path
        logging.info(f"Restaurant photo saved at: {photo_path}")
        res_id = insert_restaurant_and_get_id((
            user_data[cid]['name'],
            user_data[cid]['phone'],
            user_data[cid]['password'],
            user_data[cid]['address'],
            user_data[cid]['description'],
            user_data[cid]['city'],
            user_data[cid]['photo_path'],
            user_data[cid]['role']
        ))
        logging.info(f"Restaurant registered with ID {res_id} for user {cid}")
        restaurant_context[cid] = {'res_id': res_id}

        info = texts["restaurant_info_registered"].format(
    name=user_data[cid]['name'],
    phone=user_data[cid]['phone'],
    address=user_data[cid]['address'],
    city=user_data[cid]['city'],
    description=user_data[cid]['description']
)

        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(texts["restaurant_panel_login"], callback_data='show_restaurant_panel'))
        markup.add(InlineKeyboardButton(texts["back"], callback_data='back_to_main'))

        with open(photo_path, 'rb') as photo:
            bot.send_photo(cid, photo, caption=info, reply_markup=markup)

        
        return True

    elif step == 'awaiting_food_photo' and user_data[cid].get('food_add_mode') == 'direct':
        logging.debug(f"User {cid} uploading food photo in direct mode")
        try:
            user_data.setdefault(cid, {})
            cat_id = user_data[cid]['adding_food_cat_id']
            res_id = user_data[cid]['restaurant_id']
            name = user_data[cid]['new_food_name']
            price = user_data[cid]['new_food_price']
            desc = user_data[cid]['new_food_description']
            restaurant_name = user_data[cid]['restaurant_name'].replace(" ", "_")
            category_name = get_category_name(cat_id).replace(" ", "_")
            food_name = name.replace(" ", "_")
            timestamp = str(int(time.time()))

            folder_path = os.path.join("photos", restaurant_name, category_name)
            os.makedirs(folder_path, exist_ok=True)
            photo_path = os.path.join(folder_path, f"{food_name}_{timestamp}.jpg")

        
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            with open(photo_path, 'wb') as f:
                f.write(downloaded_file)
            logging.info(f"Food photo saved at: {photo_path}")
        except Exception as e:
            logging.exception(f"Error saving food photo for user {cid}: {e}")
            photo_path = "photos/default.jpg"

        logging.info(f"Food inserted for user {cid} with ID {food_id}")

        food_id = insert_food(name, price, desc, photo_path, cat_id, res_id)
        foods = get_foods_by_category_and_restaurant(cat_id, res_id)
        user_data.setdefault(cid, {})
        user_data[cid]['foods'] = foods
        user_data[cid]['food_index'] = next((i for i, f in enumerate(foods) if f['id'] == food_id), 0)
        user_data[cid]['food_cat_id'] = cat_id
        user_data[cid].pop('food_message_id', None)
        show_food_at_index(cid, success_message=texts["food_added_success"])
        user_steps.pop(cid, None)
        return True

    elif step == 'awaiting_food_photo' and user_data[cid].get('food_add_mode') == 'by_category_selection':
        logging.debug(f"User {cid} uploading food photo in category selection mode")
        try:
            user_data.setdefault(cid, {})
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            photo_path = f"photos/{cid}_{int(time.time())}.jpg"
            with open(photo_path, 'wb') as f:
                f.write(downloaded_file)
            user_data[cid]['new_food_photo_path'] = photo_path
            logging.info(f"Food photo saved at: {photo_path}")
        except Exception as e:
            logging.exception(f"Error receiving food photo for user {cid}: {e}")
            user_data[cid]['new_food_photo_path'] = "photos/default.jpg"

        res_id = user_data[cid]['restaurant_id']
        categories = get_categories_for_restaurant(res_id)
        user_data[cid]['available_categories'] = categories
        markup = InlineKeyboardMarkup()
        for cat in categories:
            markup.add(InlineKeyboardButton(cat['name'], callback_data=f'select_cat_for_food_{cat["id"]}'))

        bot.send_message(cid, texts["select_food_category"], reply_markup=markup)
        set_step(cid, 'awaiting_food_category')
        return True

    elif step == 'awaiting_food_photo' and user_data[cid].get('food_add_mode') != 'by_category_selection':
        logging.debug(f"User {cid} uploading food photo in edit mode")
        try:
            user_data.setdefault(cid, {})
            food_id = user_data[cid].get('editing_food_id')
            if not food_id:
                bot.send_message(cid,texts["food_edit_error"])
                return True

            cat_id = user_data[cid]['food_cat_id']
            res_id = user_data[cid]['restaurant_id']
            restaurant_name = user_data[cid]['restaurant_name'].replace(" ", "_")
            category_name = get_category_name(cat_id).replace(" ", "_")
            food_name = user_data[cid]['editing_food_name'].replace(" ", "_")
            timestamp = str(int(time.time()))
            folder_path = os.path.join("photos", restaurant_name, category_name)
            os.makedirs(folder_path, exist_ok=True)
            photo_path = os.path.join(folder_path, f"{food_name}_{timestamp}.jpg")
            file_info = bot.get_file(message.photo[-1].file_id)
            downloaded_file = bot.download_file(file_info.file_path)
            with open(photo_path, 'wb') as f:
                f.write(downloaded_file)
            print(f"✅ عکس جدید ذخیره شد: {photo_path}")
            logging.info(f"Edited food photo saved at: {photo_path}")
        except Exception as e:
            logging.exception(f"Error editing food photo for user {cid}: {e}")
            photo_path = "photos/default.jpg"
        user_data.setdefault(cid, {})
        update_food_photo(food_id, photo_path)
        user_data[cid]['foods'] = get_foods_by_category_and_restaurant(cat_id, res_id)
        show_food_at_index(cid, success_message=texts["food_photo_updated"])
        return True

    elif step == 'awaiting_restaurant_image':
        logging.debug(f"User {cid} uploading restaurant image")
        res_id = restaurant_context.get(cid, {}).get('res_id')
        if not message.photo:
            logging.warning(f"User {cid} did not send a photo")
            update_status_res(cid,texts["send_photo_prompt"], None)
            return True

        photo = message.photo[-1]
        file_id = photo.file_id
        update_restaurant_image(res_id, file_id)
        logging.info(f"Restaurant image updated for restaurant {res_id} by user {cid}")
        update_status_res(cid,texts["restaurant_photo_updated"])
        show_updated_restaurant_info(cid, res_id)
        set_step(cid, None)
        return True

    return False


@bot.message_handler(content_types=['text', 'photo'])
def handle_registration(message):
    cid = message.chat.id
    step = user_steps.get(cid)
    user_data.setdefault(cid, {})
    logging.debug(f"Incoming message from user {cid} | type: {message.content_type} | text: '{message.text if message.content_type == 'text' else 'photo'}'")
    if step and step.startswith('restaurant_') and step == 'restaurant_photo' and message.content_type == 'photo':
        file_id = message.photo[-1].file_id
        user_data.setdefault(cid, {})
        user_data[cid]['photo'] = file_id
        logging.info(f"User {cid} uploaded restaurant photo with file_id: {file_id}")
        restaurant_id = insert_restaurant_and_get_id((
            user_data[cid]['name'],
            user_data[cid]['phone'],
            user_data[cid]['password'],
            user_data[cid]['address'],
            user_data[cid]['description'],
            user_data[cid]['city'],
            user_data[cid]['photo'],
            user_data[cid]['role'],

        ))

        if not restaurant_id:
            logging.error(f"Restaurant registration failed for user {cid}")
            bot.send_message(cid,texts["restaurant_registration_error"])
            return
        logging.info(f"Restaurant {restaurant_id} registered successfully for user {cid}")       
        bot.send_message(cid, texts["restaurant_registered_success"].format(restaurant_name=user_data[cid]['name']
))
        restaurant_context[cid] = {'res_id': restaurant_id}
        show_restaurant_panel(cid)
    
        return True
    
    elif step == 'awaiting_food_photo' and message.content_type == 'photo':
        user_data.setdefault(cid, {})
        file_id = message.photo[-1].file_id
        user_data[cid]['new_food_photo'] = file_id
        logging.info(f"User {cid} uploaded food photo with file_id: {file_id}")
        res_id = restaurant_context[cid]['res_id']
        name = user_data[cid]['new_food_name']
        price = user_data[cid]['new_food_price']
        description = user_data[cid]['new_food_description']
        cat_id = user_data[cid].get('current_cat_id')  

        photo_path = save_photo(file_id, f"photos/{res_id}", f"{name}_{int(time.time())}.jpg")
        logging.debug(f"Food photo saved at: {photo_path}")
        food_id = insert_food(name, price, description, file_id, cat_id, res_id)

        if food_id:
            logging.info(f"Food '{name}' registered successfully with ID {food_id} for user {cid}")
            show_food_at_index(cid, success_message=texts["food_added_success"].format(food_name=name), new_message=True)
        else:
            logging.error(f"Food registration failed for user {cid}")
            bot.send_message(cid,texts["food_registration_error"])

        for key in ['new_food_name', 'new_food_price', 'new_food_description', 'new_food_photo', 'current_cat_id']:
            user_data[cid].pop(key, None)

        set_step(cid, None)
        return True


    if message.content_type == 'text':
        text = message.text.strip()
        logging.debug(f"Text message received from user {cid}: '{text}'")
        if cid in customer_context and (
            customer_context[cid].get('awaiting_field_edit') or
            customer_context[cid].get('awaiting_password_check') or
            customer_context[cid].get('awaiting_address_name_for_order') or
            customer_context[cid].get('awaiting_address_for_order')
        ):
            if handle_customer_edit(cid, text):
                logging.info(f"Customer edit handled for user {cid}")
                return

        if step and step.startswith('login_customer'):
            if handle_customer_login(cid, step, text):
                logging.info(f"Customer login handled for user {cid}") 
                return
            
        if step and step.startswith('customer_'):
            if handle_customer_register(cid, step, text): 
                logging.info(f"Customer registration handled for user {cid}")
                return
            
        if step and step.startswith('restaurant_'):
            if handle_restaurant_register(cid, step, text): 
                logging.info(f"Restaurant registration handled for user {cid}")
                return
            
        if step and step.startswith('login_restaurant'):
            if handle_restaurant_login(cid, step, text):
                logging.info(f"Restaurant login handled for user {cid}")
                return
            
        if step and (step.startswith('awaiting_') or step.startswith('food_')):
            if handle_food_editing(cid, step, text): 
                logging.info(f"Food editing handled for user {cid}")
                return
            
        if step and step.startswith('dp_'):
            if handle_delivery_person(cid, step, text): 
                logging.info(f"Delivery person registration handled for user {cid}")
                return
            
        if step and step.startswith('awaiting_new_restaurant_'):
            if handle_restaurant_edit(cid, step, text): 
                logging.info(f"Restaurant edit handled for user {cid}")
                return


bot.infinity_polling()