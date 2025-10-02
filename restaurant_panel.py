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
import logging



bot = telebot.TeleBot(API_TOKEN)

status_display_map = {
        "در دسترس": "🟢 در دسترس",
        "مشغول": "🔴 مشغول",
        "غیرفعال": "⚪ غیرفعال"
    }

def set_step(cid, step):
    user_steps[cid] = step
    logging.debug(f"Step updated for user {cid}: '{step}'")
def update_status_res(cid, text, markup=None):
    try:
        msg_id = user_data.get(cid, {}).get('last_message_id')
        if msg_id:
            bot.edit_message_text(chat_id=cid, message_id=msg_id, text=text, reply_markup=markup)
            logging.info(f"Edited message for user {cid} | msg_id: {msg_id} | text: '{text}'")
        else:
            msg = bot.send_message(cid, text, reply_markup=markup)
            user_data.setdefault(cid, {})['last_message_id'] = msg.message_id
            logging.info(f"Sent new message for user {cid} | msg_id: {msg.message_id} | text: '{text}'")
    except Exception as e:
        logging.exception(f"Exception in update_status_res for user {cid}: {e}")
        msg = bot.send_message(cid, text, reply_markup=markup)
        user_data.setdefault(cid, {})['last_message_id'] = msg.message_id
        logging.info(f"Fallback message sent for user {cid} | msg_id: {msg.message_id} | text: '{text}'")



def parse_delivery_time(time_str):
    logging.debug(f"Parsing delivery time from string: '{time_str}'")
    now = datetime.datetime.now()
    today = now.date()

    if texts["tomorrow"] in time_str:
        target_date = today + datetime.timedelta(days=1)
        logging.info("Delivery scheduled for tomorrow")
    elif texts["tonight"] in time_str:
        target_date = today
        logging.info("Delivery scheduled for tonight")
    else:
        logging.warning(f"Unrecognized delivery time format: '{time_str}'")
        return None
    try:
        hour_minute = time_str.split("ساعت")[1].strip()
        hour, minute = map(int, hour_minute.split(":"))
        delivery_datetime = datetime.datetime.combine(target_date, datetime.time(hour, minute))
        logging.debug(f"Parsed delivery datetime: {delivery_datetime}")
        return delivery_datetime
    except (IndexError, ValueError) as e:
        logging.exception(f"Error parsing time from string '{time_str}': {e}")
        return None


def get_eta_minutes(delivery_time_str):
    logging.debug(f"Calculating ETA from string: '{delivery_time_str}'")
    target_time = parse_delivery_time(delivery_time_str)
    if not target_time:
        logging.warning(f"Could not parse delivery time from: '{delivery_time_str}'")
        return texts["default_unknown"]
    now = datetime.datetime.now()
    delta = target_time - now
    minutes = int(delta.total_seconds() / 60)
    if minutes <= 0:
        logging.info(f"Delivery time already passed or is now: {target_time}")
        return texts["delivery_status_unknown"]
    logging.info(texts["delivery_eta"].format(minutes=minutes))
    return texts["remaining_minutes"].format(minutes=minutes)

def show_updated_restaurant_info(cid, res_id):
    logging.debug(f"Fetching updated restaurant info for user {cid} and restaurant {res_id}")
    info = get_restaurant_info(res_id)
    image_path = info.get('image')
    has_image = image_path and os.path.exists(image_path)
    image_status = texts["image_exists"] if has_image else texts["image_not_exists"]
    text = texts["restaurant_current_info"].format(
    name=info.get("name", texts["default_unknown"]),
    phone=info.get("phone", texts["default_unknown"]),
    address=info.get("address", texts["default_unknown"]),
    image_status=image_status,
    description=info.get("description", texts["no_description"])
)

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["edit_restaurant_name"], callback_data='edit_restaurant_name'),
        InlineKeyboardButton(texts["edit_restaurant_image"], callback_data='edit_restaurant_image')
    )
    markup.add(
        InlineKeyboardButton(texts["edit_restaurant_address"], callback_data='edit_restaurant_address'),
        InlineKeyboardButton(texts["edit_restaurant_phone"], callback_data='edit_restaurant_phone')
    )
    markup.add(
        InlineKeyboardButton(texts["edit_restaurant_description"], callback_data='edit_restaurant_description')
    )
    markup.add(
        InlineKeyboardButton(texts["back"], callback_data='restaurant_settings')
    )
    msg = None
    try:
        if has_image and os.path.exists(image_path):
            logging.info(f"Sending restaurant info with image for user {cid}")
            with open(image_path, 'rb') as photo:
                msg = bot.send_photo(cid, photo, caption=text, reply_markup=markup)
        else:
            logging.info(f"Sending restaurant info without image for user {cid}")
            msg = bot.send_message(cid, text, reply_markup=markup)
    except Exception as e:
        logging.exception(f"Error sending restaurant info for user {cid}: {e}")
        msg = bot.send_message(cid,texts["restaurant_info_error"])

    return msg

def show_restaurant_panel(cid):
    logging.debug(f"Showing restaurant panel for user {cid}")
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["menu_management"], callback_data='manage_menu'),
        InlineKeyboardButton(texts["view_orders"], callback_data='view_orders')
    )
    markup.add(
        InlineKeyboardButton(texts["manage_deliveries"], callback_data='manage_delivery'),
        InlineKeyboardButton(texts["settings"], callback_data='restaurant_settings')
    )
    markup.add(
        InlineKeyboardButton(texts["logout"], callback_data='logout_res')
    )
    try:
        update_status_res(
            cid,
            texts["restaurant_panel_welcome"],
            markup
        )
        logging.info(f"Restaurant panel shown to user {cid}")
    except Exception as e:
        logging.exception(f"Error showing restaurant panel for user {cid}: {e}")


def show_food_by_mode(cid, success_message=None):
    if cid not in user_data:
        user_data[cid] = {}
    mode = user_data[cid].get('food_view_mode')
    logging.debug(f"User {cid} viewing food in mode: '{mode}'")
    if mode == 'restaurant_panel':
        logging.info(f"User {cid} viewing food from restaurant panel")
        show_food_at_index_for_restaurant(cid, success_message)
    else:
        logging.info(f"User {cid} viewing food from category panel")
        show_food_at_index(cid, success_message)

def show_category_at_index(cid, success_message=None, new_message=False):
    logging.debug(f"User {cid} requested category view | new_message: {new_message}")
    data = user_data.get(cid)

    if not data or not data.get('categories'):
        logging.warning(f"User {cid} has no categories to show")
        bot.send_message(cid, texts["text_no_categories"])
        return
    res_id = restaurant_context[cid]['res_id']
    index = data.get('category_index', 0)
    categories = data['categories']
    if index < 0 or index >= len(categories):
        logging.warning(f"User {cid} has invalid category index: {index}")
        bot.send_message(cid, texts["invalid_category_position"])
        return
    cat = categories[index]
    foods = get_foods_by_category_and_restaurant(cat['id'], res_id)
    logging.info(f"User {cid} viewing category '{cat['name']}' with {len(foods)} foods")
    if cid not in user_data:
        user_data[cid] = {}
    user_data[cid]['selected_category_id'] = cat['id']
    user_data[cid]['food_cat_id'] = cat['id']
    user_data[cid]['food_res_id'] = res_id
    user_data[cid]['food_index'] = 0
    user_data[cid]['food_view_mode'] = 'category_panel'

    user_data[cid]['return_to'] = 'manage_categories'
    text = texts["current_category_info"].format(category_name=cat['name'])
    if not foods:
        text += texts["no_food_in_category"]
    if success_message:
        text = success_message + "\n" + text
    if cid not in user_data:
        user_data[cid] = {}
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["previous"], callback_data='cat_prev'),
        InlineKeyboardButton(texts["next"], callback_data='cat_next')
    )
    markup.add(
        InlineKeyboardButton(texts["view_category_foods"], callback_data=f'show_foods_{cat["id"]}_{res_id}'),
        InlineKeyboardButton(texts["edit_category"], callback_data=f'edit_cat_{cat["id"]}'),
        InlineKeyboardButton(texts["delete_category"], callback_data=f'delete_cat_{cat["id"]}')
    )
    back_callback = user_data[cid].get('return_to', 'restaurant_panel')
    markup.add(InlineKeyboardButton(texts["back"], callback_data=back_callback))
    try:
        if new_message or 'category_message_id' not in user_data[cid]:
            msg = bot.send_message(cid, text, reply_markup=markup)
            user_data[cid]['category_message_id'] = msg.message_id
            logging.info(f"Sent new category message to user {cid} | msg_id: {msg.message_id}")
        else:
            bot.edit_message_text(text, cid, user_data[cid]['category_message_id'], reply_markup=markup)
            logging.info(f"Edited category message for user {cid} | msg_id: {user_data[cid]['category_message_id']}")
    except Exception as e:
            logging.exception(f"Error showing category for user {cid}: {e}")
            msg = bot.send_message(cid, text, reply_markup=markup)
            user_data[cid]['category_message_id'] = msg.message_id
        
    if back_callback == 'restaurant_panel':
        set_step(cid, 'restaurant_panel')
    else:
        set_step(cid, 'category_navigation')

def show_food_at_index(cid, success_message=None, new_message=False):
    logging.debug(f"User {cid} requested food view | new_message: {new_message}")
    data = user_data.get(cid)
    if not data or 'foods' not in data or not data['foods']:
        logging.warning(f"No foods available for user {cid}")
        bot.send_message(cid, texts["no_food_in_category"])
        return

    index = data.get('food_index', 0)
    foods = data['foods']
    food = foods[index]
    cat_id = data.get('food_cat_id')
    res_id = data.get('food_res_id')
    logging.info(f"Showing food '{food['name']}' (ID: {food['id']}) for user {cid} in category {cat_id}")
    if cid not in user_data:
        user_data[cid] = {}
    user_data[cid]['return_to'] = 'show_category'
    caption = texts["food_details"].format(
    category_name=get_category_name(cat_id),
    food_name=food['name'],
    food_price=food['price'],
    food_description=food['description']
)

    if success_message:
        caption = success_message + "\n\n" + caption
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["previous"], callback_data='food_prev'),
        InlineKeyboardButton(texts["next"], callback_data='food_next')
    )
    markup.add(
        InlineKeyboardButton(texts["edit_food"], callback_data=f'edit_food_{food["id"]}'),
        InlineKeyboardButton(texts["delete_food"], callback_data=f'delete_food_{food["id"]}')
    )
    markup.add(
        InlineKeyboardButton(texts["add_food_to_category"], callback_data=f'add_food_to_cat_{cat_id}')
    )
    back_callback = data.get('return_to', 'restaurant_panel')
    markup.add(
        InlineKeyboardButton(texts["back"], callback_data=back_callback)
    )
    photo_path = food.get('photo_path', '')
    if not os.path.exists(photo_path) or os.path.getsize(photo_path) == 0:
        logging.warning(f"Photo not found or empty for food ID {food['id']} | using default")
        photo_path = "photos/default.jpg"
        update_food_photo(food['id'], photo_path)
    try:
        with open(photo_path, 'rb') as photo:
            media = InputMediaPhoto(photo, caption=caption)
            if cid not in user_data:
                user_data[cid] = {}
            if 'food_message_id' in user_data[cid] and not new_message:
                bot.edit_message_media(
                    chat_id=cid,
                    message_id=user_data[cid]['food_message_id'],
                    media=media,
                    reply_markup=markup
                )
                logging.info(f"Edited food message for user {cid} | msg_id: {user_data[cid]['food_message_id']}")
          
            else:
                msg = bot.send_photo(cid, photo, caption=caption, reply_markup=markup)
                user_data[cid]['food_message_id'] = msg.message_id
                logging.info(f"Sent new food message to user {cid} | msg_id: {msg.message_id}")
    except Exception as e:
        logging.exception(f"Error sending or editing food photo for user {cid}: {e}")
        msg = bot.send_message(cid, caption + "\n❌ عکس غذا پیدا نشد.", reply_markup=markup)
        if cid not in user_data:
                user_data[cid] = {}
        user_data[cid]['food_message_id'] = msg.message_id

    if back_callback == 'restaurant_panel':
        set_step(cid, 'restaurant_panel')
    else:
        set_step(cid, 'food_navigation')

    
def show_food_at_index_for_restaurant(cid, success_message=None, new_message=False):
    logging.debug(f"User {cid} requested food view from restaurant panel | new_message: {new_message}")
    data = user_data.get(cid)
    if not data or 'foods' not in data or not data['foods']:
        logging.warning(f"No foods available for restaurant view for user {cid}")
        bot.send_message(cid, texts["no_food_for_restaurant"])
        return
    index = data.get('food_index', 0)
    foods = data['foods']
    food = foods[index]
    logging.info(f"Showing food '{food['name']}' (ID: {food['id']}) for user {cid}")
    if cid not in user_data:
        user_data[cid] = {}
    user_data[cid]['food_view_mode'] = 'restaurant_panel'
    user_data[cid]['food_index'] = index
    user_data[cid]['return_to'] = 'manage_foods'

    cat_name = food.get('category_name') or texts["no_category_name"]
    caption = texts["food_details_in_category"].format(
    cat_name=cat_name,
    food_name=food['name'],
    food_price=food['price'],
    food_description=food['description']
)
    
    if cid not in user_data:
        user_data[cid] = {}
    if success_message:
        caption = success_message + "\n\n" + caption

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["previous"], callback_data='food_prev'),
        InlineKeyboardButton(texts["next"], callback_data='food_next')
    )
    markup.add(
        InlineKeyboardButton(texts["edit_food"], callback_data=f'edit_food_{food["id"]}'),
        InlineKeyboardButton(texts["delete_food"], callback_data=f'delete_food_{food["id"]}')
    )
    back_callback = user_data[cid].get('return_to', 'restaurant_panel')
    markup.add(InlineKeyboardButton(texts["back"], callback_data=back_callback))

    photo_path = food.get('photo_path', '')
    if not os.path.exists(photo_path) or os.path.getsize(photo_path) == 0:
        logging.warning(f"Photo not found or empty for food ID {food['id']} | using default")
        print(texts["photo_not_found"].format(photo_path=photo_path))
        photo_path = "photos/default.jpg"
        update_food_photo(food['id'], photo_path)
        photo_valid = False
    else:
        photo_valid = True
    logging.info(f"📤 Displaying food {food['id']} | category: {cat_name} | photo: {'✅' if photo_valid else '❌'}")

    
    try:
        with open(photo_path, 'rb') as photo:
            media = InputMediaPhoto(photo, caption=caption)
            if cid not in user_data:
                user_data[cid] = {}
            if 'food_message_id' in user_data[cid] and not new_message:
                try:
                    bot.edit_message_media(
                        chat_id=cid,
                        message_id=user_data[cid]['food_message_id'],
                        media=media,
                        reply_markup=markup
                    )
                    logging.info(f"Edited food message for user {cid} | msg_id: {user_data[cid]['food_message_id']}")
                except Exception as e:
                    logging.exception(f"Error editing food message for user {cid}: {e}")
                    msg = bot.send_photo(cid, photo, caption=caption, reply_markup=markup)
                    user_data[cid]['food_message_id'] = msg.message_id
                    logging.info(f"Sent fallback food photo for user {cid} | msg_id: {msg.message_id}")
            else:
                msg = bot.send_photo(cid, photo, caption=caption, reply_markup=markup)
                user_data[cid]['food_message_id'] = msg.message_id
                logging.info(f"Sent new food photo for user {cid} | msg_id: {msg.message_id}")

    except Exception as e:
        logging.exception(f"Error sending food photo for user {cid}: {e}")
        msg = bot.send_message(cid, caption + texts["photo_send_error"], reply_markup=markup)
        user_data[cid]['food_message_id'] = msg.message_id

    if back_callback == 'restaurant_panel':
        set_step(cid, 'restaurant_panel')
    else:
        set_step(cid, 'food_navigation')

    
def list_delivery_persons(cid):
    logging.debug(f"User {cid} requested delivery person list")
    res_id = restaurant_context.get(cid, {}).get('res_id')
    if not res_id:
        logging.error(f"Restaurant ID not found for user {cid}")
        update_status_res(cid, texts["restaurant_id_not_found"], None)
        return

    city = get_restaurant_city(res_id)
    delivery_persons = get_delivery_persons_by_city(city)
    logging.info(f"Found {len(delivery_persons)} delivery persons for city '{city}' and restaurant {res_id}")
    text =texts["active_delivery_list"]
    if not delivery_persons:
        text += texts["no_delivery_registered"]
    else:
        for i, dp in enumerate(delivery_persons, start=1):
            text += f"{i}. 👤 {dp['first_name']} {dp['last_name']} — 📞 {dp['phone']} — 🟢 {dp['status']}\n"

    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(texts["add_delivery"], callback_data='add_delivery_person'),
        InlineKeyboardButton(texts["delete_delivery"], callback_data='remove_delivery_person')
    )
    markup.add(InlineKeyboardButton(texts["back"], callback_data='manage_delivery'))
    update_status_res(cid, text, markup)
    set_step(cid, 'list_delivery_persons')
    logging.debug(f"Delivery person list sent to user {cid}")


@bot.callback_query_handler(func=lambda call: call.data in ['back_to_restaurant_panel', 'restaurant_panel'])
def go_to_restaurant_panel(call):
    cid = call.message.chat.id
    logging.debug(f"User {cid} navigated to restaurant panel via callback: '{call.data}'")
    set_step(cid, 'restaurant_panel')  
    show_restaurant_panel(cid)          
    logging.info(f"Restaurant panel shown to user {cid}")

    
@bot.callback_query_handler(func=lambda call: True)
def handle_restaurant_callback(call):
    cid = call.message.chat.id
    data = call.data
    logging.debug(f"Callback clicked by user {cid}: '{data}'")
    if data == 'manage_menu':
        logging.info(f"User {cid} entered menu management")
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["foods"], callback_data='manage_foods'),
            InlineKeyboardButton(texts["categories"], callback_data='manage_categories')

        )
        markup.add(
            InlineKeyboardButton(texts["back"], callback_data='back_to_panel')
        )
        update_status_res(cid,texts["menu_management_text"], markup)
        set_step(cid, 'menu_management')

    elif data == 'view_orders':
        logging.info(f"User {cid} entered order management")
        statuses = [texts["status_preparing"], texts["status_sent"], texts["status_canceled"], texts["status_delivered"]]

        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['return_to'] = 'restaurant_panel'
        user_data[cid]['order_statuses'] = statuses

        text = texts["order_management_intro"]
        markup = InlineKeyboardMarkup()
        for status in statuses:
            markup.add(InlineKeyboardButton(f"📦 {status}", callback_data=f"view_orders_by_status_{status}"))
        markup.add(InlineKeyboardButton(texts["back"], callback_data='back_to_panel'))

        update_status_res(cid, text, markup)
        set_step(cid, 'view_orders')

    elif data == 'restaurant_settings':
        logging.info(f"User {cid} entered restaurant settings")
        text = texts["restaurant_settings_intro"]
        user_data[cid]['return_to'] = 'restaurant_settings'
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["restaurant_info_display"], callback_data='view_restaurant_info'),
            InlineKeyboardButton(texts["restaurant_guide"], callback_data='restaurant_guide'), 
            InlineKeyboardButton(texts["back"], callback_data='restaurant_panel')
        )
        update_status_res(cid, text, markup)

    elif data == 'manage_delivery':
        text = texts["delivery_management_intro"]

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["delivery_list"], callback_data='list_delivery_persons'),
            InlineKeyboardButton(texts["delivery_status_view"], callback_data='view_delivery_by_status')
        )
        markup.add(
            InlineKeyboardButton(texts["ongoing_deliveries"], callback_data='view_active_deliveries'),
            InlineKeyboardButton(texts["back"], callback_data='back_to_panel')
        )

        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['return_to'] = 'manage_delivery'
        update_status_res(cid, text, markup)
        set_step(cid, 'manage_delivery')

    elif data == 'logout_res':
        logging.info(f"User {cid} logged out from restaurant account")
        update_status_res(cid,texts["restaurant_logout"], None)
        set_step(cid, 'logged_out')
        
    elif data == 'manage_foods':
        logging.info(f"User {cid} entered food management")
        res_id = restaurant_context.get(cid, {}).get('res_id')
        if not res_id:
            logging.error(f"Restaurant ID not found for user {cid}")
            bot.send_message(cid,texts["restaurant_id_not_found"])
            return
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['restaurant_id'] = res_id
        user_data[cid]['restaurant_name'] = get_restaurant_name(res_id)

        foods = get_foods_by_restaurant(res_id)

        user_data[cid]['foods'] = foods
        user_data[cid]['food_index'] = 0
        user_data[cid]['food_view_mode'] = 'restaurant_panel'

        text = texts["food_list_header"]
        if not foods:
            logging.warning(f"No foods found for restaurant {res_id}")
            text += texts["no_food_registered"]
        else:
            for i, food in enumerate(foods, start=1):
                text += texts["food_item"].format(
    index=i,
    name=food['name'],
    price=food['price']
)
            
            logging.info(f"{len(foods)} foods listed for restaurant {res_id}")

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["view_all_foods"], callback_data='view_foods_full'),
            InlineKeyboardButton(texts["add_new_food"], callback_data='add_food_general')
        )
        markup.add(InlineKeyboardButton(texts["back"], callback_data='manage_menu'))
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['return_to'] = 'manage_menu'
        bot.send_message(cid, text, reply_markup=markup)
        update_status_res(cid, text, markup)
        set_step(cid, 'manage_foods')

    elif data == 'manage_categories':
        logging.info(f"User {cid} entered category management")
        if cid in user_data:
            user_data[cid].pop('category_message_id', None)
            logging.debug(f"Removed previous category message ID for user {cid}")

        res_id = restaurant_context[cid]['res_id']
        categories = get_categories_for_restaurant(res_id)
        logging.info(f"Fetched {len(categories)} categories for restaurant {res_id} and user {cid}")
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['categories'] = categories
        user_data[cid]['category_index'] = 0
        user_data[cid]['return_to'] = 'manage_menu'

        text =texts["menu_categories_info"]
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["categories"], callback_data='show_category'),
            InlineKeyboardButton(texts["add_new_category"], callback_data='add_category'),
        )
        markup.add(InlineKeyboardButton(texts["back"], callback_data='manage_menu'))

        update_status_res(cid, text, markup)
        set_step(cid, 'category_management')
        logging.debug(f"Category management interface sent to user {cid}")


    elif data == 'show_category':
        logging.info(f"User {cid} requested to show categories")
        res_id = restaurant_context[cid]['res_id']
        categories = get_categories_for_restaurant(res_id)
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['categories'] = categories
        user_data[cid]['category_index'] = 0

        if not categories:
            logging.warning(f"No categories found for restaurant {res_id} and user {cid}")
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton("🔙 بازگشت", callback_data='manage_categories'))
            bot.send_message(cid,texts["no_categories"], reply_markup=markup)
            return
        user_data[cid]['categories'] = categories
        user_data[cid]['category_index'] = 0
        user_data[cid]['return_to'] = 'manage_categories'
        logging.debug(f"Showing category index 0 for user {cid}")
        show_category_at_index(cid)

    elif data == 'cat_next':
        if cid not in user_data:
            user_data[cid] = {}
        if cid in user_data and 'categories' in user_data[cid]:
            user_data[cid]['category_index'] += 1
            if user_data[cid]['category_index'] >= len(user_data[cid]['categories']):
                user_data[cid]['category_index'] = 0
            logging.debug(f"User {cid} navigated to next category | index: {user_data[cid]['category_index']}")
            show_category_at_index(cid)

    elif data == 'cat_prev':
        if cid not in user_data:
            user_data[cid] = {}
        if cid in user_data and 'categories' in user_data[cid]:
            user_data[cid]['category_index'] -= 1
            if user_data[cid]['category_index'] < 0:
                user_data[cid]['category_index'] = len(user_data[cid]['categories']) - 1
            logging.debug(f"User {cid} navigated to previous category | index: {user_data[cid]['category_index']}")
            show_category_at_index(cid)

    elif data.startswith('show_foods_'):
        parts = data.split('_')
        try:
            cat_id = int(parts[2])
            res_id = int(parts[3])
            logging.info(f"User {cid} requested foods for category {cat_id} and restaurant {res_id}")
        except (IndexError, ValueError):
            logging.error(f"Invalid category or restaurant ID in callback data: {data}")
            bot.send_message(cid,texts["category_fetch_error"])
            return
        foods = get_foods_by_category_and_restaurant(cat_id, res_id)
        if not foods:
            logging.warning(f"No foods found for category {cat_id} and restaurant {res_id}")
            bot.send_message(cid,texts["no_food_in_category"])
            return
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['foods'] = foods
        user_data[cid]['food_index'] = 0
        user_data[cid]['food_cat_id'] = cat_id
        user_data[cid]['restaurant_id'] = res_id 
        user_data[cid]['food_view_mode'] = 'category_panel' 
        user_data[cid].pop('food_message_id', None)
        set_step(cid, 'food_navigation')
        logging.debug(f"Showing first food in category {cat_id} for user {cid}")
        show_food_at_index(cid)

    elif data == 'food_next':
        if cid not in user_data:
            user_data[cid] = {}
        if cid in user_data and 'foods' in user_data[cid]:
            user_data[cid]['food_index'] += 1
            if user_data[cid]['food_index'] >= len(user_data[cid]['foods']):
                user_data[cid]['food_index'] = 0
            logging.debug(f"User {cid} navigated to next food | index: {user_data[cid]['food_index']}")
            set_step(cid, 'food_navigation')
            show_food_by_mode(cid)

    elif data == 'food_prev':
        if cid not in user_data:
            user_data[cid] = {}
        if cid in user_data and 'foods' in user_data[cid]:
            user_data[cid]['food_index'] -= 1
            if user_data[cid]['food_index'] < 0:
                user_data[cid]['food_index'] = len(user_data[cid]['foods']) - 1
            logging.debug(f"User {cid} navigated to previous food | index: {user_data[cid]['food_index']}")
            set_step(cid, 'food_navigation')
            show_food_by_mode(cid)

    
    elif data.startswith('delete_food_'):
        try:
            food_id = int(data.split('_')[2])
            logging.debug(f"User {cid} initiated deletion for food ID {food_id}")
        except (IndexError, ValueError):
            logging.error(f"Invalid food ID format in callback: {data}")
            bot.send_message(cid,texts["error_food_info"])
            return
        food = get_food_by_id(food_id)
        if not food:
            logging.warning(f"Food not found for ID {food_id} by user {cid}")
            bot.send_message(cid,texts["error_food_not_found"])
            return
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['return_to'] = user_data[cid].get('food_view_mode') == 'restaurant_panel' and 'manage_foods' or 'show_category'
       
        text = texts["confirm_delete_food"].format(
    name=food["name"],
    price=food["price"],
    description=food["description"]
)

        if cid not in user_data:
            user_data[cid] = {}
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["confirm_delete_yes"], callback_data=f'confirm_delete_food_{food_id}')
        )
        back_callback = user_data[cid].get('return_to', 'restaurant_panel')
        markup.add(InlineKeyboardButton(texts["back"], callback_data=back_callback))


        photo_path = food.get('photo_path')
        if not photo_path or not os.path.exists(photo_path):
            logging.warning(f"Photo not found for food ID {food_id}, using default")
            photo_path = "photos/default.jpg"
            update_food_photo(food_id, photo_path)

        try:
            with open(photo_path, 'rb') as photo:
                media = InputMediaPhoto(photo, caption=text)
                food_msg_id = user_data[cid].get('food_message_id')
                if food_msg_id:
                    try:
                        bot.edit_message_media(chat_id=cid, message_id=food_msg_id, media=media, reply_markup=markup)
                        logging.info(f"Edited food deletion message for user {cid} | food ID {food_id}")
                    except Exception as e:
                        logging.exception(f"Error editing food deletion message for user {cid}: {e}")
                        msg = bot.send_photo(cid, photo, caption=text, reply_markup=markup)
                        user_data[cid]['food_message_id'] = msg.message_id
                else:
                    msg = bot.send_photo(cid, photo, caption=text, reply_markup=markup)
                    user_data[cid]['food_message_id'] = msg.message_id
                    logging.info(f"Sent new food deletion message for user {cid} | food ID {food_id}")
        except Exception as e:
            logging.exception(f"Error sending food deletion photo for user {cid}: {e}")
            msg = bot.send_message(cid, text + texts["photo_send_error"], reply_markup=markup)
            user_data[cid]['food_message_id'] = msg.message_id

        set_step(cid, 'confirming_food_deletion')

    elif data.startswith('confirm_delete_food_'):
        try:
            food_id = int(data.split('_')[-1])
            logging.debug(f"User {cid} confirmed deletion for food ID {food_id}")
        except (IndexError, ValueError):
            logging.error(f"Invalid food ID format in confirmation: {data}")
            bot.send_message(cid,texts["error_food_info"])
            return

        food = get_food_by_id(food_id)
        food_name = food['name'] if food else texts["default_unknown"]
        if cid not in user_data:
            user_data[cid] = {}
        delete_food_by_id(food_id)
        logging.info(f"Food ID {food_id} deleted by user {cid}")
        user_data[cid]['foods'] = [f for f in user_data[cid]['foods'] if f['id'] != food_id]

        if not user_data[cid]['foods']:
            logging.warning(f"No foods left after deletion for user {cid}")
            bot.send_message(cid, texts["food_deleted"].format(food_name=food_name))
            return

        msg = bot.send_message(cid,texts["food_delete_success"].format(food_name=food_name))
        success_msg_id = msg.message_id

        try:
            bot.delete_message(cid, success_msg_id)
            logging.debug(f"Deleted success message for food deletion for user {cid}")
        except Exception as e:
            logging.exception(f"Error deleting success message for user {cid}: {e}")

        user_data[cid]['food_index'] = max(0, user_data[cid]['food_index'] - 1)
        set_step(cid, 'food_navigation')
        show_food_by_mode(cid)


    elif data.startswith('edit_food_'):
        parts = data.split('_')
        if len(parts) == 3 and parts[2].isdigit():
            food_id = int(parts[2])
            logging.debug(f"User {cid} requested to edit food ID {food_id}")
            food = get_food_by_id(food_id)
            if cid not in user_data:
                user_data[cid] = {}
            if not food:
                logging.warning(f"Food not found for ID {food_id} by user {cid}")
                bot.send_message(cid,texts["error_food_not_found"])
                return
            
            user_data[cid]['editing_food_id'] = food_id
            user_data[cid]['return_to'] = user_data[cid].get('food_view_mode') == 'restaurant_panel' and 'manage_foods' or 'show_category'
            text = texts["edit_food_text"].format(
                        name=food['name'],
                        price=food['price'],
                        description=food['description']
                    )

            if cid not in user_data:
                user_data[cid] = {}
            markup = InlineKeyboardMarkup()
            markup.add(
                InlineKeyboardButton(texts["image"], callback_data='edit_food_photo'),
                InlineKeyboardButton(texts["label_name"], callback_data='edit_food_name'),
                InlineKeyboardButton(texts["label_price"], callback_data='edit_food_price'),
                InlineKeyboardButton(texts["label_description"], callback_data='edit_food_desc')
            )
            back_callback = user_data[cid].get('return_to', 'restaurant_panel')
            markup.add(InlineKeyboardButton(texts["back"], callback_data=back_callback))
            photo_path = food.get('photo_path')
            if photo_path and os.path.exists(photo_path):
                msg = bot.send_photo(cid, open(photo_path, 'rb'), caption=text, reply_markup=markup)
                user_data[cid]['food_message_id'] = msg.message_id
                logging.info(f"Sent food edit interface with photo for food ID {food_id} to user {cid}")
            else:
                bot.send_message(cid, text + texts["error_no_food_photo"], reply_markup=markup)
                logging.warning(f"No photo found for food ID {food_id} for user {cid}")

            set_step(cid, 'editing_food')

        elif data == 'edit_food_name':
            logging.debug(f"User {cid} chose to edit food name")
            bot.send_message(cid,texts["prompt_new_food_name"])
            set_step(cid, 'awaiting_new_food_name')

        elif data == 'edit_food_price':
            logging.debug(f"User {cid} chose to edit food price")
            bot.send_message(cid,texts["prompt_new_food_price"])
            set_step(cid, 'awaiting_new_food_price')

        elif data == 'edit_food_desc':
            logging.debug(f"User {cid} chose to edit food description")
            bot.send_message(cid,texts["prompt_new_food_description"])
            set_step(cid, 'awaiting_new_food_desc')

        elif data == 'edit_food_photo':
            logging.debug(f"User {cid} chose to edit food photo")
            bot.send_message(cid,texts["prompt_new_food_photo"])
            set_step(cid, 'awaiting_new_food_photo')

    elif data.startswith('add_food_to_cat_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            cat_id = int(data.split('_')[4])
            user_data[cid]['adding_food_cat_id'] = cat_id
            logging.info(f"User {cid} started adding food to category ID {cat_id}")
            bot.send_message(cid,texts["prompt_food_name"])
            set_step(cid, 'awaiting_food_name')
        except Exception as e:
            logging.exception(f"Error handling add_food_to_cat for user {cid}: {e}")
            bot.send_message(cid,texts["error_fetch_category"])
    
    elif data.startswith('delete_cat_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            cat_id = int(data.split('_')[-1])
            logging.debug(f"User {cid} requested deletion for category ID {cat_id}")
        except (IndexError, ValueError):
            logging.error(f"Invalid category ID format in callback: {data}")
            bot.send_message(cid,texts["category_fetch_error"])
            return
        res_id = restaurant_context[cid]['res_id']
        if not is_category_owned_by_restaurant(cat_id, res_id):
            logging.warning(f"User {cid} tried to delete category {cat_id} not owned by restaurant {res_id}")
            bot.answer_callback_query(call.id,texts["error_not_your_category"])
            return
       
        cat_name = get_category_name(cat_id)
        food_count = count_foods_in_category(cat_id, res_id)
        user_data[cid]['return_to'] = 'show_category'
        text =texts["confirm_delete_category"].format(cat_name=cat_name, food_count=food_count)
        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["confirm_delete"], callback_data=f'confirm_delete_cat_{cat_id}'),  
        )
        back_callback = user_data[cid].get('return_to', 'manage_categories')
        markup.add(InlineKeyboardButton(texts["back"], callback_data=back_callback))

        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup)
        logging.info(f"Sent category deletion confirmation to user {cid} for category {cat_id}")

    elif data.startswith('confirm_delete_cat_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            cat_id = int(data.split('_')[-1])
            logging.debug(f"User {cid} confirmed deletion for category ID {cat_id}")
        except (IndexError, ValueError):
            logging.error(f"Invalid category ID format in confirmation: {data}")
            bot.send_message(cid,texts["error_fetch_category"])
            return
        res_id = restaurant_context[cid]['res_id']
        delete_all_foods_in_category(cat_id)  
        delete_category(cat_id)
        logging.info(f"Category {cat_id} and its foods deleted by user {cid}")
        if cid not in user_data:
            user_data[cid] = {}
        bot.edit_message_text(texts["category_and_foods_deleted"], cid, call.message.message_id)
        categories = get_categories_for_restaurant(res_id)
        user_data[cid]['categories'] = categories
        user_data[cid]['category_index'] = 0

        if not categories:
            logging.warning(f"No categories left after deletion for restaurant {res_id}")
            bot.send_message(cid, texts["no_categories_left"])
            return
        logging.debug(f"Refreshing category view for user {cid}")
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context[cid]['res_id']
        categories = get_categories_for_restaurant(res_id)
        user_data[cid]['categories'] = categories
        user_data[cid]['category_index'] = 0
        
        show_category_at_index(cid, new_message=True)


    elif data.startswith('edit_cat_'):
        if cid not in user_data:
            user_data[cid] = {}
        cat_id = int(data.split('_')[-1])
        logging.debug(f"User {cid} requested to edit category ID {cat_id}")
        res_id = restaurant_context[cid]['res_id']
        if not res_id:
            logging.error(f"Restaurant ID not found for user {cid}")
            bot.answer_callback_query(call.id,texts["restaurant_id_not_found_error"])
            return
       
        if not is_category_owned_by_restaurant(cat_id, res_id):
            logging.warning(f"User {cid} tried to edit category {cat_id} not owned by restaurant {res_id}")
            bot.answer_callback_query(call.id,texts["error_not_your_category"])
            return
        
        user_data[cid]['edit_cat_id'] = cat_id
        user_data[cid]['return_to'] = 'show_category'
        bot.send_message(cid,texts["get_new_category_name"])
        set_step(cid, 'edit_category_name')

    elif data == 'add_category':
        if cid not in user_data:
            user_data[cid] = {}
        logging.info(f"User {cid} started adding a new category")
        bot.send_message(cid, texts["get_new_category_name"])
        set_step(cid, 'awaiting_category_name')


    elif data == 'view_foods_full':
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context[cid]['res_id']
        foods = get_foods_by_restaurant(res_id)
        logging.info(f"User {cid} requested full food list for restaurant {res_id} | total: {len(foods)}")
        if not foods:
            logging.warning(f"No foods found for restaurant {res_id}")
            bot.send_message(cid,texts["no_food_for_restaurant"])
            return
        user_data[cid]['foods'] = foods
        user_data[cid]['food_index'] = 0
        user_data[cid]['food_view_mode'] = 'restaurant_panel'  
        user_data[cid].pop('food_message_id', None)
        user_data[cid]['return_to'] = 'manage_foods'
        show_food_at_index_for_restaurant(cid, new_message=True)

    elif data == 'add_food_general':
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['food_add_mode'] = 'by_category_selection'  
        logging.info(f"User {cid} started general food addition")
        bot.send_message(cid, texts["prompt_food_name"])
        set_step(cid, 'awaiting_food_name')

    elif data.startswith('select_cat_for_food_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            cat_id = int(data.split('_')[-1])
            logging.debug(f"User {cid} selected category ID {cat_id} for food addition")

        except (IndexError, ValueError):
            logging.error(f"Invalid category ID format in callback: {data}")
            bot.send_message(cid,texts["category_info_error"])
            return

        res_id = user_data.get(cid, {}).get('restaurant_id')
        if not res_id:
            logging.error(f"Restaurant ID missing for user {cid}")
            bot.send_message(cid,texts["restaurant_id_not_found_error"])
            return
        if not is_category_owned_by_restaurant(cat_id, res_id):
            logging.warning(f"User {cid} selected invalid category {cat_id} for restaurant {res_id}")
            bot.send_message(cid,texts["invalid_category_selected"])
            return
        name = user_data[cid].get('new_food_name')
        price = user_data[cid].get('new_food_price')
        desc = user_data[cid].get('new_food_description')
        photo_path = user_data[cid].get('new_food_photo_path')

        if not all([name, price, desc, photo_path]):
            logging.warning(f"Incomplete food data for user {cid}")
            bot.send_message(cid,texts["food_info_incomplete"])
            return
        try:
            price = int(price)
        except ValueError:
            logging.error(f"Invalid price format for food by user {cid}")
            bot.send_message(cid,texts["invalid_food_price"])
            return
        restaurant_name = user_data[cid].get('restaurant_name', 'restaurant').replace(" ", "_")
        category_name = get_category_name(cat_id).replace(" ", "_")
        food_name_safe = name.replace(" ", "_")
        timestamp = str(int(time.time()))
        folder_path = os.path.join("photos", restaurant_name, category_name)
        os.makedirs(folder_path, exist_ok=True)
        final_photo_path = os.path.join(folder_path, f"{food_name_safe}_{timestamp}.jpg")

        if not os.path.exists(photo_path) or os.path.getsize(photo_path) == 0:
            logging.warning(f"Photo missing or empty for new food by user {cid}")
            final_photo_path = "photos/default.jpg"
        else:
            try:
                shutil.copy(photo_path, final_photo_path)
                logging.debug(f"Copied food photo for user {cid} to {final_photo_path}")
            except Exception as e:
                logging.exception(f"Error copying food photo for user {cid}: {e}")
                final_photo_path = "photos/default.jpg"
        try:
            food_id = insert_food(name, price, desc, final_photo_path, cat_id, res_id)
            logging.info(f"Food '{name}' added successfully by user {cid} with ID {food_id}")
        except Exception as e:
            logging.exception(f"Error inserting food for user {cid}: {e}")
            bot.send_message(cid, texts["food_add_error"])
            return
        if cid not in user_data:
            user_data[cid] = {}
        foods = get_foods_by_category_and_restaurant(cat_id, res_id)
        user_data[cid]['foods'] = foods
        user_data[cid]['food_index'] = len(foods) - 1
        user_data[cid]['food_cat_id'] = cat_id
        user_data[cid].pop('food_message_id', None)
        cat_name = get_category_name(cat_id)
        user_data[cid]['food_view_mode'] = 'restaurant_panel'
        set_step(cid, 'food_navigation')
        show_food_by_mode(cid, success_message=texts["food_add_success"].format(name=food_name))

       
    elif data.startswith('view_orders_by_status_'):
        if cid not in user_data:
            user_data[cid] = {}
        status = data.replace('view_orders_by_status_', '')
        logging.info(f"User {cid} requested orders with status: {status}")
        orders = get_orders_by_status(status) 

        text = texts["selected_status"].format(status=status)

        if not orders:
            logging.warning(f"No orders found with status '{status}' for user {cid}")
            text += texts["no_orders_in_status"]
        else:
            logging.debug(f"{len(orders)} orders found with status '{status}' for user {cid}")
            text +=texts["orders_count"].format(count=len(orders))
            for i, order in enumerate(orders, start=1):
                text += texts["order_item"].format(
        index=i,
        id=order['id'],
        total_price=order['total_price'])

        markup = InlineKeyboardMarkup()
        if orders:
            markup.add(InlineKeyboardButton(texts["view_details"], callback_data=f"view_order_details_{status}_0"))
        markup.add(InlineKeyboardButton(texts["back"], callback_data='view_orders'))
        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup)


    elif data.startswith('view_order_details_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            parts = data.split('_')
            status = parts[3]
            index = int(parts[4])
            logging.debug(f"User {cid} requested order details | status: {status} | index: {index}")
        except (IndexError, ValueError):
            logging.error(f"Invalid order detail format in callback: {data}")
            bot.send_message(cid, "❌ خطا در دریافت اطلاعات سفارش.")
            return
        
        valid_statuses = [texts["status_preparing"],texts["sending"],texts["ارسال شد"],texts["تحویل داده شد"], texts["لغو شد"]]
        if status not in valid_statuses:
            logging.warning(f"Invalid status '{status}' requested by user {cid}")
            bot.send_message(cid, texts["invalid_status"])
            return

        res_id = restaurant_context.get(cid, {}).get('res_id')
        if not res_id:
            logging.error(f"Restaurant ID not found for user {cid}")
            bot.send_message(cid,texts["restaurant_id_not_found_error"])
            return

        orders = get_orders_by_status_and_restaurant(status, res_id)
        if not orders:
            logging.warning(f"No orders with status '{status}' found for restaurant {res_id}")
            bot.send_message(cid,texts["no_orders_status"].format(status=status))
            return
        if index >= len(orders):
            index = 0
        order = orders[index]
        order_id = order['id']
        details = get_order_details(order_id)
        customer_name = get_customer_name(order['customer_id'])
        logging.info(f"Showing details for order #{order_id} to user {cid}")
        text = texts["order_details"].format(
    order_id=order_id,
    customer_name=customer_name,
    loc_id=order['loc_id'],
    total_price=order['total_price'],
    date=order['date'],
    last_update=order['last_update']
)
        for item in details:
            food_name = get_food_name(item['food_id'])
            text += texts["order_food_item"].format(
                    inv=item['inv'],
                    food_name=food_name,
                    unit_price=item['unit_price']
)
        text += texts["order_status"].format(status=order['status'])
        text += texts["change_order_status"]

        markup = InlineKeyboardMarkup()
        if len(orders) > 1:
            prev_index = (index - 1) % len(orders)
            next_index = (index + 1) % len(orders)
            markup.row(
                InlineKeyboardButton(texts["previous"], callback_data=f"view_order_details_{status}_{prev_index}"),
                InlineKeyboardButton(texts["next"], callback_data=f"view_order_details_{status}_{next_index}")
            )
        all_statuses = [texts["status_preparing"],texts["sending"], texts["status_sent"],texts["status_delivered"],texts["status_canceled"]]
        for status in all_statuses:
            if status != order['status']:
                markup.add(InlineKeyboardButton(texts["change_to_status"].format(status=status), callback_data=f"change_order_status_{order_id}_{status}"))

        markup.add(InlineKeyboardButton(texts["back_to_orders"], callback_data='view_orders'))
        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup)

    elif data.startswith('change_order_status_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            parts = data.split('_')
            order_id = int(parts[3])
            new_status = parts[4]
            logging.debug(f"User {cid} requested status change for order #{order_id} to '{new_status}'")
        except (IndexError, ValueError):
            logging.error(f"Invalid format in callback data: {data}")
            bot.send_message(cid,texts["order_info_error"])
            return

        update_order_status(order_id, new_status)
        res_id = restaurant_context.get(cid, {}).get('res_id')
        valid_statuses = [texts["status_preparing"],texts["sending"],texts["status_sent"],texts["status_delivered"],texts["status_canceled"]]
        if new_status not in valid_statuses:
            logging.warning(f"User {cid} tried to set invalid status '{new_status}'")
            bot.send_message(cid, texts["invalid_status"])
            return

        orders = get_orders_by_status_and_restaurant(new_status, res_id)
        if not orders:
            logging.info(f"Order #{order_id} updated, but no other orders found with status '{new_status}'")
            bot.send_message(cid,texts["order_deleted_or_empty"].format(order_id=order_id))
            return

        index = next((i for i, o in enumerate(orders) if o['id'] == order_id), 0)
        order = orders[index]
        details = get_order_details(order_id)
        customer_name = get_customer_name(order['customer_id'])
        logging.info(f"Order #{order_id} status changed to '{new_status}' by user {cid}")
        text = texts["order_status_detailed"].format(
        order_id=order_id,
        new_status=new_status,
        customer_name=customer_name,
        loc_id=order['loc_id'],
        total_price=order['total_price'],
        date=order['date'],
        last_update=order['last_update']
    )
        for item in details:
            food_name = get_food_name(item['food_id'])
            text += texts["order_food_item"].format(
                    inv=item['inv'],
                    food_name=food_name,
                    unit_price=item['unit_price'])

        text += texts["order_current_status"].format(status=order['status'])
        text += texts["order_change_or_nav"]
        markup = InlineKeyboardMarkup()
        if len(orders) > 1:
            prev_index = (index - 1) % len(orders)
            next_index = (index + 1) % len(orders)
            markup.row(
                InlineKeyboardButton(texts["previous"], callback_data=f"view_order_details_{new_status}_{prev_index}"),
                InlineKeyboardButton(texts["next"], callback_data=f"view_order_details_{new_status}_{next_index}")
            )

        for s in valid_statuses:
            if s != order['status']:
                markup.add(InlineKeyboardButton(texts["change_status"].format(status=s), callback_data=f"change_order_status_{order_id}_{s}"))
        markup.add(InlineKeyboardButton(texts["back_to_orders"], callback_data='view_orders'))
        bot.edit_message_text(text, cid, call.message.message_id, reply_markup=markup)

       
    elif data == 'list_delivery_persons':
        logging.debug(f"User {cid} requested delivery person list")
        list_delivery_persons(cid)

    elif data == 'add_delivery_person':
        if cid not in user_data:
            user_data[cid] = {}
        user_data[cid]['new_dp'] = {}
        logging.info(f"User {cid} started adding a new delivery person")
        update_status_res(cid, texts["enter_courier_name"], None)
        set_step(cid, 'dp_first_name')


    elif data == 'remove_delivery_person':
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context.get(cid, {}).get('res_id')
        if not res_id:
            logging.error(f"Restaurant ID not found for user {cid}")
            update_status_res(cid,texts["restaurant_id_not_found_error"], None)
            return

        city = get_restaurant_city(res_id)
        delivery_persons = get_delivery_persons_by_city(city)
        logging.info(f"User {cid} requested delivery person removal list for city '{city}'")
        if not delivery_persons:
            logging.warning(f"No delivery persons found for removal in city '{city}'")
            update_status_res(cid,texts["no_courier_to_delete"], None)
            return

        text = texts["select_courier_to_delete"]
        markup = InlineKeyboardMarkup()

        for dp in delivery_persons:
            dp_id = dp['id']  
            full_name = f"{dp['first_name']} {dp['last_name']}"
            markup.add(InlineKeyboardButton(full_name, callback_data=f"confirm_remove_dp_{dp_id}"))
            logging.debug(f"Listed delivery person {full_name} (ID: {dp_id}) for user {cid}")
        markup.add(InlineKeyboardButton(texts["back"], callback_data='list_delivery_persons'))
        update_status_res(cid, text, markup)
        set_step(cid, 'awaiting_dp_removal')


    elif data.startswith('confirm_remove_dp_'):
        if cid not in user_data:
            user_data[cid] = {}
        try:
            dp_id = int(data.split('_')[-1])
            logging.debug(f"User {cid} selected delivery person ID {dp_id} for removal confirmation")
        except (IndexError, ValueError):
            logging.error(f"Invalid delivery person ID format in callback: {data}")
            bot.send_message(cid,texts["courier_data_error"])
            return

        dp = get_delivery_person_by_id(dp_id) 
        if not dp:
            logging.warning(f"Delivery person ID {dp_id} not found for user {cid}")
            update_status_res(cid,texts["courier_not_found"], None)
            return

        user_data[cid]['pending_remove_dp_id'] = dp_id
        logging.info(f"User {cid} reviewing delivery person {dp_id} for deletion")
        text =texts["courier_delete_confirm"].format(
                first_name=dp['first_name'],
                last_name=dp['last_name'],
                phone=dp['phone'],
                city=dp['city'],
                status=dp['status']
            )

        markup = InlineKeyboardMarkup()
        markup.add(
            InlineKeyboardButton(texts["confirm_delete"], callback_data='delete_dp_confirmed'),
            InlineKeyboardButton(texts["back"], callback_data='remove_delivery_person')
        )

        update_status_res(cid, text, markup)
    

    elif data == 'delete_dp_confirmed':
        if cid not in user_data:
            user_data[cid] = {}
        dp_id = user_data[cid].get('pending_remove_dp_id')
        if not dp_id:
            logging.warning(f"User {cid} tried to confirm deletion without selecting a delivery person")
            update_status_res(cid,texts["courier_delete_missing"], None)
            return

        if is_delivery_person_used(dp_id):
            logging.info(f"User {cid} tried to delete delivery person {dp_id} who is currently active")
            update_status_res(cid,texts["courier_delete_in_progress"], None)
            return

        soft_delete_delivery_person(dp_id)
        logging.info(f"Delivery person {dp_id} deleted by user {cid}")
        msg = bot.send_message(cid,texts["courier_deleted"])
        user_data[cid]['last_message_id'] = msg.message_id
        list_delivery_persons(cid)

    elif data == 'view_active_deliveries':
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context.get(cid, {}).get('res_id')
        deliveries = get_active_deliveries_by_res(res_id)
        logging.info(f"User {cid} requested active deliveries for restaurant {res_id}")

        if not deliveries:
            logging.warning(f"No active deliveries found for restaurant {res_id}")
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(texts["back"], callback_data='view_orders'))
            bot.send_message(cid,texts["no_active_orders"], reply_markup=markup)
            return

        text =texts["active_orders_header"]
        for d in deliveries:
            eta = get_eta_minutes(d['arrive_at'])
            text += texts["order_details_summary"].format(
                    order_id=d['order_id'],
                    order_status=d['order_status'],
                    customer_name=d['customer_name'],
                    customer_phone=d['customer_phone'],
                    location_name=d['location_name'],
                    address=d['address'],
                    city=d['city'],
                    dp_name=d['dp_name'],
                    dp_phone=d['dp_phone'],
                    eta=eta
                )

        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(texts["back"], callback_data='manage_delivery'))
        update_status_res(cid, text, markup)
    

    elif data == 'view_delivery_by_status':
        user_data.setdefault(cid, {})
        logging.info(f"User {cid} requested delivery person status filter options")
        text = texts["filter_delivery_status"]

        markup = InlineKeyboardMarkup()
        for status in ["در دسترس", "مشغول", "غیرفعال"]:
            markup.add(InlineKeyboardButton(status_display_map[status], callback_data=f'filter_dp_status_{status}'))
        markup.add(InlineKeyboardButton(texts["back"], callback_data='manage_delivery'))
        update_status_res(cid, text, markup)

    elif data.startswith('filter_dp_status_'):
        user_data.setdefault(cid, {})
        status = data.replace('filter_dp_status_', '')  # مقدار فارسی مثل "مشغول"
        logging.debug(f"User {cid} filtering delivery persons by status: {status}")

        res_id = restaurant_context.get(cid, {}).get('res_id')
        city = get_restaurant_city(res_id)
        delivery_persons = get_delivery_persons_by_city_and_status(city, status)

        if not delivery_persons:
            logging.warning(f"No delivery persons found with status '{status}' in city '{city}'")
            text = texts["no_courier_status"].format(status=status_display_map.get(status, status))
            markup = InlineKeyboardMarkup()
            markup.add(InlineKeyboardButton(texts["back"], callback_data='view_delivery_by_status'))
            update_status_res(cid, text, markup)
            return

        logging.info(f"User {cid} viewing {len(delivery_persons)} delivery persons with status '{status}'")
        text = texts["courier_status_list"].format(status=status_display_map.get(status, status))
        for dp in delivery_persons:
            text += texts["courier_info"].format(
                first_name=dp['first_name'],
                last_name=dp['last_name'],
                phone=dp['phone'],
                city=dp['city'],
                status=status_display_map.get(dp['status'], dp['status'])
            )

        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(texts["back"], callback_data='view_delivery_by_status'))
        update_status_res(cid, text, markup)
    elif data == 'view_restaurant_info':
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context.get(cid, {}).get('res_id')
        if not res_id:
            logging.error(f"Restaurant ID not found for user {cid}")
            bot.send_message(cid,texts["restaurant_id_error"])
            return
        logging.info(f"User {cid} requested to view restaurant info")
        show_updated_restaurant_info(cid, res_id)

    elif data == 'edit_restaurant_name':
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context.get(cid, {}).get('res_id')
        if not res_id:
            logging.error(f"Restaurant ID not found for user {cid}")
            bot.send_message(cid, texts["restaurant_id_not_found"])
            return
        logging.info(f"User {cid} started editing restaurant name")
        bot.send_message(cid, texts["new_restaurant_name"])
        set_step(cid, 'awaiting_new_restaurant_name')

    elif data == 'restaurant_guide':
        if cid not in user_data:
            user_data[cid] = {}
        res_id = restaurant_context.get(cid, {}).get('res_id')
        logging.info(f"User {cid} requested restaurant guide")
        food_stats = get_food_stats_by_category(res_id)
        delivery_stats = get_delivery_person_stats(res_id)
        order_stats = get_order_stats(res_id)

        total_foods = sum([cat['count'] for cat in food_stats])
        total_dps = sum([dp['count'] for dp in delivery_stats])
        total_orders = sum([o['count'] for o in order_stats])

        text = texts["restaurant_guide"]
        text += texts["welcome_message"]

        text += texts["menu_header"]
        text += texts["total_foods"].format(total_foods=total_foods)
        for cat in food_stats:
            text +=texts["category_item"].format(category=cat['category'], count=cat['count'])

        text += texts["couriers_section"]
        text += texts["total_couriers"].format(total_dps=total_dps)
        for dp in delivery_stats:
            icon =texts["dp_status_icons"].get(dp['status'], "⚪")
            text += texts["courier_status_line"].format(
                    icon=icon,
                    status=dp['status'],
                    count=dp['count']
                )

        text += texts["orders_section"]
        text += texts["total_orders"].format(total_orders=total_orders)
        for o in order_stats:
            icon = "⏳" if texts["ready"] in o['status'] else "🛵" if "ارسال" in o['status'] else "✅"
            text += f" • {icon} {o['status']}: {o['count']} عدد\n"

        text += texts["panel_buttons_info"]
        text += texts["panel_features"]

        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton(texts["back"], callback_data='restaurant_settings'))

        bot.send_message(cid, text, reply_markup=markup, parse_mode='HTML')

    elif data == 'edit_restaurant_description':
        logging.info(f"User {cid} started editing restaurant description")
        set_step(cid, 'awaiting_new_restaurant_description')
        bot.send_message(cid, texts["edit_new_restaurant_description"])

    elif data == 'edit_restaurant_phone':
        logging.info(f"User {cid} started editing restaurant phone")
        set_step(cid, 'awaiting_new_restaurant_phone')
        bot.send_message(cid, texts["edit_new_restaurant_phone"])

    elif data == 'edit_restaurant_address':
        logging.info(f"User {cid} started editing restaurant address")
        set_step(cid, 'awaiting_new_restaurant_address')
        bot.send_message(cid, texts["edit_new_restaurant_address"])

    elif data == 'edit_restaurant_image':
        logging.info(f"User {cid} started editing restaurant image")
        set_step(cid, 'awaiting_restaurant_image')
        bot.send_message(cid, texts["edit_new_restaurant_image"])


    elif data == 'back_to_panel':
        cid = call.message.chat.id
        logging.debug(f"User {cid} returned to restaurant panel")
        set_step(cid, 'restaurant_panel')
        show_restaurant_panel(cid)