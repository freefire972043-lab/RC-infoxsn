import requests
import telebot
from telebot import types
import html
import os
import json
import time
import random
import string
from typing import Dict, Any

# ========== CONFIG ==========
BOT_TOKEN = "8491937567:AAH3KXPtBVl6B6OwsSoa8MixhuheWTA0Uy8"
OWNER_ID = 6820574331
API_URL = "https://rc-info-j4tnx.onrender.com/rc={}"
USERS_FILE = "users.txt"
CREDITS_FILE = "credits.json"
REDEEM_FILE = "redeem_codes.json"
VIP_FILE = "vip_users.json"

# Required channels
CHANNELS = ["@snnetwork7", "@snxrajput_bio", "@babitajiii", "@INDIANETWORKSLL"]

# Default credits
NEW_USER_CREDITS = 1
REFERRAL_BONUS = 2

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# ======== HELPER FUNCTIONS ========
def ensure_files():
    """Ensure required files exist with proper structure"""
    if not os.path.exists(USERS_FILE):
        open(USERS_FILE, 'w').close()
    
    if not os.path.exists(CREDITS_FILE):
        with open(CREDITS_FILE, 'w') as f:
            json.dump({"balances": {}, "referrals": {}}, f)
    else:
        with open(CREDITS_FILE, 'r') as f:
            data = json.load(f)
        if "balances" not in data:
            data["balances"] = {}
        if "referrals" not in data:
            data["referrals"] = {}
        with open(CREDITS_FILE, 'w') as f:
            json.dump(data, f)
    
    if not os.path.exists(REDEEM_FILE):
        with open(REDEEM_FILE, 'w') as f:
            json.dump({}, f)
    
    if not os.path.exists(VIP_FILE):
        with open(VIP_FILE, 'w') as f:
            json.dump({"vip_users": []}, f)

def load_credits() -> Dict[str, Any]:
    ensure_files()
    with open(CREDITS_FILE, 'r') as f:
        return json.load(f)

def save_credits(data: Dict[str, Any]):
    with open(CREDITS_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def get_credits(user_id: int) -> int:
    if user_id == OWNER_ID:
        return 10**9  # Unlimited credits for owner
    data = load_credits()
    return data["balances"].get(str(user_id), 0)

def set_credits(user_id: int, amount: int):
    if user_id == OWNER_ID:
        return
    data = load_credits()
    data["balances"][str(user_id)] = amount
    save_credits(data)

def add_credits(user_id: int, amount: int):
    if user_id == OWNER_ID:
        return
    data = load_credits()
    current = data["balances"].get(str(user_id), 0)
    data["balances"][str(user_id)] = current + amount
    save_credits(data)
    return data["balances"][str(user_id)]

def load_all_users() -> list:
    ensure_files()
    with open(USERS_FILE, 'r') as f:
        return [int(line.strip()) for line in f if line.strip().isdigit()]

def user_in_channel(user_id: int, channel: str) -> bool:
    if user_id == OWNER_ID:
        return True
    try:
        member = bot.get_chat_member(channel, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False

def all_channels_joined(user_id: int) -> bool:
    return all(user_in_channel(user_id, ch) for ch in CHANNELS)

def generate_code(length: int = 8) -> str:
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

def load_redeem_codes() -> Dict[str, Any]:
    ensure_files()
    with open(REDEEM_FILE, 'r') as f:
        return json.load(f)

def save_redeem_codes(data: Dict[str, Any]):
    with open(REDEEM_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def load_vip_users() -> Dict[str, Any]:
    ensure_files()
    if not os.path.exists(VIP_FILE):
        with open(VIP_FILE, 'w') as f:
            json.dump({"vip_users": []}, f)
        return {"vip_users": []}
    with open(VIP_FILE, 'r') as f:
        return json.load(f)

def save_vip_users(data: Dict[str, Any]):
    with open(VIP_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def is_vip_user(user_id: int) -> bool:
    if user_id == OWNER_ID:
        return True
    data = load_vip_users()
    return str(user_id) in data["vip_users"]

def add_vip_user(user_id: int):
    data = load_vip_users()
    if str(user_id) not in data["vip_users"]:
        data["vip_users"].append(str(user_id))
        save_vip_users(data)

def remove_vip_user(user_id: int):
    data = load_vip_users()
    if str(user_id) in data["vip_users"]:
        data["vip_users"].remove(str(user_id))
        save_vip_users(data)

# ======== COMMAND HANDLERS ========
@bot.message_handler(commands=['start'])
def start_cmd(message):
    user_id = message.chat.id
    existing_users = load_all_users()
    is_new_user = user_id not in existing_users

    if is_new_user:
        # Register new user
        with open(USERS_FILE, 'a') as f:
            f.write(f"{user_id}\n")
        
        # GUARANTEED CREDIT FOR NEW USER
        data = load_credits()
        data["balances"][str(user_id)] = NEW_USER_CREDITS  # Direct assignment
        save_credits(data)  # Immediate save

        # Process referral if exists
        if len(message.text.split()) > 1:
            try:
                referrer_id = int(message.text.split()[1])
                if referrer_id != user_id:  # Prevent self-referral
                    data = load_credits()
                    
                    # Initialize referral data
                    data.setdefault("referrals", {})
                    data["referrals"].setdefault(str(referrer_id), [])
                    
                    # Check for duplicate
                    if str(user_id) not in data["referrals"][str(referrer_id)]:
                        # Add referral record
                        data["referrals"][str(referrer_id)].append(str(user_id))
                        
                        # GUARANTEED BONUS FOR REFERRER
                        current = data["balances"].get(str(referrer_id), 0)
                        data["balances"][str(referrer_id)] = current + REFERRAL_BONUS
                        
                        # Save all changes
                        save_credits(data)
                        
                        # Notify both parties
                        try:
                            # Notify referrer
                            bot.send_message(
                                referrer_id,
                                f"🎉 New referral! +{REFERRAL_BONUS} credits\n"
                                f"User: {user_id}\n"
                                f"Your referrals: {len(data['referrals'][str(referrer_id)])}\n"
                                f"Your balance: {data['balances'][str(referrer_id)]}"
                            )
                            
                            # Notify new user
                            bot.send_message(
                                user_id,
                                f"🎉 Welcome! You received {NEW_USER_CREDITS} free credits\n"
                                f"Referred by: {referrer_id}"
                            )
                        except Exception as e:
                            print(f"Notification error: {e}")
            except Exception as e:
                print(f"Referral error: {e}")

    # Welcome message
    welcome_msg = """
✨ <b>🚗 WELCOME TO RC INFO BOT</b> ✨

<i>Your Ultimate Vehicle RC Details Finder</i>

📌 <b>How To Use:</b>
1. Send an <b>RC Number</b> (e.g. <code>MH20EE7601</code>)
2. Get Complete Vehicle Details Instantly!

🎁 <b>New User Bonus:</b> +1 Free Credit!
    """

    # Main keyboard
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    markup.add(
        types.KeyboardButton("🔍 Search RC"),
        types.KeyboardButton("ℹ️ About Bot"),
        types.KeyboardButton("👤 My Credit"),
        types.KeyboardButton("💳 Buy Credit")
    )

    bot.send_message(user_id, welcome_msg, reply_markup=markup)
    
    # Channel join section (only for non-VIP users)
    if not is_vip_user(user_id):
        join_msg = "⚠️ <b>Please join our channels to use the bot:</b>"
        join_markup = types.InlineKeyboardMarkup()
        buttons = [types.InlineKeyboardButton("Join", url=f"https://t.me/{channel[1:]}") for channel in CHANNELS]
        join_markup.row(*buttons)
        join_markup.add(types.InlineKeyboardButton("✅ Verify Join", callback_data="verify_join"))
        bot.send_message(user_id, join_msg, reply_markup=join_markup)

@bot.callback_query_handler(func=lambda call: call.data == "verify_join")
def verify_join(call):
    user_id = call.from_user.id
    if is_vip_user(user_id):
        bot.answer_callback_query(call.id, "✅ VIP users don't need to join channels")
        return
        
    if all_channels_joined(user_id):
        bot.answer_callback_query(call.id, "✅ Verified! You can now use the bot.")
        bot.send_message(user_id, "🎉 Thank you for joining! You can now search RC numbers.")
    else:
        bot.answer_callback_query(call.id, "❌ You haven't joined all channels yet")
        join_msg = "⚠️ <b>You need to join all these channels:</b>"
        join_markup = types.InlineKeyboardMarkup()
        buttons = [types.InlineKeyboardButton("Join", url=f"https://t.me/{channel[1:]}") for channel in CHANNELS]
        join_markup.row(*buttons)
        join_markup.add(types.InlineKeyboardButton("🔁 Check Again", callback_data="verify_join"))
        bot.send_message(user_id, join_msg, reply_markup=join_markup)

@bot.message_handler(commands=['referral'])
def referral_cmd(message):
    user_id = message.chat.id
    try:
        bot_username = bot.get_me().username
        ref_link = f"https://t.me/{bot_username}?start={user_id}"
    except:
        ref_link = f"/start {user_id}"
    
    data = load_credits()
    ref_count = len(data.get("referrals", {}).get(str(user_id), []))
    current_credits = get_credits(user_id)
    
    bot.send_message(
        user_id,
        f"📢 <b>Referral Program</b>\n\n"
        f"🔗 Your link: <code>{ref_link}</code>\n\n"
        f"• You get: {REFERRAL_BONUS} credits per referral\n"
        f"• New user gets: {NEW_USER_CREDITS} credit\n"
        f"• Your total referrals: {ref_count}\n"
        f"• Your current credits: {current_credits}\n\n"
        f"Share your link and earn more credits!",
        disable_web_page_preview=True
    )

@bot.message_handler(commands=['mycredit'])
def my_credit(message):
    user_id = message.chat.id
    credits = get_credits(user_id)
    data = load_credits()
    ref_count = len(data.get("referrals", {}).get(str(user_id), []))
    
    if user_id == OWNER_ID:
        bot.send_message(user_id, "💰 <b>Your Credits:</b> Unlimited (Owner)")
    elif is_vip_user(user_id):
        bot.send_message(
            user_id,
            f"🌟 <b>VIP User Status</b>\n\n"
            f"💰 <b>Your Credits:</b> {credits} (Unlimited searches)\n"
            f"👥 <b>Total Referrals:</b> {ref_count}\n"
            f"🔗 1 Referral = {REFERRAL_BONUS} Credits"
        )
    else:
        bot.send_message(
            user_id,
            f"💰 <b>Your Credits:</b> {credits}\n"
            f"👥 <b>Total Referrals:</b> {ref_count}\n"
            f"🔗 1 Referral = {REFERRAL_BONUS} Credits\n\n"
            f"Use /referral to get your referral link"
        )

@bot.message_handler(commands=['addcredit'])
def add_credit_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    try:
        _, user_id, amount = message.text.split()
        user_id = int(user_id)
        amount = int(amount)
        new_balance = add_credits(user_id, amount)
        bot.send_message(
            OWNER_ID,
            f"✅ Added {amount} credits to {user_id}\n"
            f"New balance: {new_balance}"
        )
        try:
            bot.send_message(
                user_id,
                f"🎉 You received {amount} credits from admin!\n"
                f"New balance: {new_balance}"
            )
        except:
            pass
    except:
        bot.send_message(OWNER_ID, "Usage: /addcredit user_id amount")

@bot.message_handler(commands=['removecredit'])
def remove_credit_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    try:
        _, user_id, amount = message.text.split()
        user_id = int(user_id)
        amount = int(amount)
        current = get_credits(user_id)
        new_amount = max(0, current - amount)
        set_credits(user_id, new_amount)
        bot.send_message(
            OWNER_ID,
            f"✅ Removed {amount} credits from {user_id}\n"
            f"New balance: {new_amount}"
        )
    except:
        bot.send_message(OWNER_ID, "Usage: /removecredit user_id amount")

@bot.message_handler(commands=['broadcast'])
def broadcast_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    if len(message.text.split()) < 2:
        bot.send_message(OWNER_ID, "Usage: /broadcast message")
        return
    
    users = load_all_users()
    msg = message.text.split(' ', 1)[1]
    success = 0
    
    for user_id in users:
        try:
            bot.send_message(user_id, f"📢 <b>Announcement:</b>\n\n{msg}")
            success += 1
            time.sleep(0.1)
        except:
            continue
    
    bot.send_message(OWNER_ID, f"📣 Broadcast sent to {success}/{len(users)} users")

@bot.message_handler(commands=['users'])
def users_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    users = load_all_users()
    total_users = len(users)
    
    # Send initial message with total count
    bot.send_message(message.chat.id, f"📊 <b>Total Users:</b> {total_users}\n"
                                    f"────────────────────")
    
    # Process in batches of 50 users
    for i in range(0, len(users), 50):
        batch = users[i:i+50]
        user_list = []
        
        for idx, user_id in enumerate(batch, 1):
            try:
                chat = bot.get_chat(user_id)
                name = html.escape(chat.first_name or "No Name")
                username = html.escape(f"@{chat.username}" if chat.username else "No Username")
                user_list.append(
                    f"{i+idx}. <code>{user_id}</code>\n"
                    f"   👤 Name: {name}\n"
                    f"   🔗 Username: {username}\n"
                    f"   ━━━━━━━━━━━━━━━━"
                )
            except Exception as e:
                user_list.append(
                    f"{i+idx}. <code>{user_id}</code>\n"
                    f"   ❌ Error: {html.escape(str(e))}\n"
                    f"   ━━━━━━━━━━━━━━━━"
                )
        
        # Prepare batch message
        batch_msg = "\n".join(user_list)
        batch_header = f"📋 Users {i+1} to {min(i+50, total_users)}:\n\n"
        
        # Send message (split long messages to avoid Telegram limit)
        for part in [batch_msg[j:j+4000] for j in range(0, len(batch_msg), 4000)]:
            bot.send_message(message.chat.id, batch_header + part, parse_mode="HTML")
            time.sleep(0.5)  # Flood control
        
        time.sleep(1)  # Delay between batches

@bot.message_handler(commands=['makecode'])
def make_code_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    try:
        parts = message.text.split()
        amount = int(parts[1])
        uses = int(parts[2]) if len(parts) > 2 else 1
        
        codes = load_redeem_codes()
        code = generate_code()
        codes[code] = {
            "amount": amount,
            "uses": uses,
            "created_at": int(time.time()),
            "used_by": []
        }
        
        save_redeem_codes(codes)
        
        bot.send_message(
            OWNER_ID,
            f"🎟️ <b>New Redeem Code Created</b>\n\n"
            f"Code: <code>{code}</code>\n"
            f"Amount: {amount} credits\n"
            f"Uses: {uses}\n"
            f"Total codes active: {len(codes)}"
        )
    except:
        bot.send_message(OWNER_ID, "Usage: /makecode amount [uses]")

@bot.message_handler(commands=['redeem'])
def redeem_cmd(message):
    user_id = message.chat.id
    if len(message.text.split()) < 2:
        bot.send_message(user_id, "Usage: /redeem CODE")
        return
    
    code = message.text.split()[1].upper().strip()
    
    try:
        codes = load_redeem_codes()
        if code not in codes or codes[code]["uses"] <= 0:
            bot.send_message(user_id, "❌ Invalid or expired code")
            return
            
        if str(user_id) in codes[code]["used_by"]:
            bot.send_message(user_id, "❌ You've already redeemed this code")
            return
            
        amount = codes[code]["amount"]
        add_credits(user_id, amount)
        codes[code]["uses"] -= 1
        codes[code]["used_by"].append(str(user_id))
        
        save_redeem_codes(codes)
        
        bot.send_message(
            user_id,
            f"🎉 You redeemed {amount} credits!\n"
            f"New balance: {get_credits(user_id)}"
        )
        bot.send_message(
            OWNER_ID,
            f"🔔 Code redeemed: {code}\n"
            f"User: {user_id}\n"
            f"Amount: {amount}\n"
            f"Remaining uses: {codes[code]['uses']}"
        )
    except Exception as e:
        bot.send_message(user_id, f"❌ Error redeeming code: {str(e)}")

@bot.message_handler(commands=['chkcredit'])
def check_credit_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    try:
        user_id = int(message.text.split()[1])
        credits = get_credits(user_id)
        data = load_credits()
        ref_count = len(data.get("referrals", {}).get(str(user_id), []))
        vip_status = "✅ VIP" if is_vip_user(user_id) else "❌ Not VIP"
        
        bot.send_message(
            OWNER_ID,
            f"📊 User Info\n\n"
            f"🆔 User ID: {user_id}\n"
            f"💰 Credits: {credits}\n"
            f"👥 Referrals: {ref_count}\n"
            f"🌟 VIP Status: {vip_status}"
        )
    except:
        bot.send_message(OWNER_ID, "Usage: /chkcredit user_id")

@bot.message_handler(commands=['addvip'])
def add_vip_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    try:
        user_id = int(message.text.split()[1])
        add_vip_user(user_id)
        bot.send_message(OWNER_ID, f"✅ {user_id} has been added to VIP users list")
        try:
            bot.send_message(
                user_id,
                "🎉 Congratulations! You've been granted VIP status!\n\n"
                "🌟 <b>VIP Benefits:</b>\n"
                "- Unlimited RC searches\n"
                "- No need to join channels\n"
                "- Priority support"
            )
        except:
            pass
    except:
        bot.send_message(OWNER_ID, "Usage: /addvip user_id")

@bot.message_handler(commands=['removevip'])
def remove_vip_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    try:
        user_id = int(message.text.split()[1])
        remove_vip_user(user_id)
        bot.send_message(OWNER_ID, f"✅ {user_id} has been removed from VIP users list")
        try:
            bot.send_message(
                user_id,
                "ℹ️ Your VIP status has been removed\n\n"
                "You'll now need to:\n"
                "- Join all required channels\n"
                "- Use credits for searches"
            )
        except:
            pass
    except:
        bot.send_message(OWNER_ID, "Usage: /removevip user_id")

@bot.message_handler(commands=['listvip'])
def list_vip_cmd(message):
    if message.chat.id != OWNER_ID:
        return
    
    data = load_vip_users()
    if not data["vip_users"]:
        bot.send_message(OWNER_ID, "❌ No VIP users found")
        return
    
    msg = "🌟 <b>VIP Users List</b> 🌟\n\n"
    for idx, user_id in enumerate(data["vip_users"], 1):
        try:
            chat = bot.get_chat(int(user_id))
            name = html.escape(chat.first_name or "No Name")
            username = html.escape(f"@{chat.username}" if chat.username else "No Username")
            msg += (
                f"{idx}. <code>{user_id}</code>\n"
                f"   👤 {name}\n"
                f"   🔗 {username}\n\n"
            )
        except Exception as e:
            msg += f"{idx}. <code>{user_id}</code> (Error: {str(e)})\n\n"
    
    msg += f"Total VIP users: {len(data['vip_users'])}"
    bot.send_message(OWNER_ID, msg, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == "🔍 Search RC")
def search_rc(message):
    bot.send_message(
        message.chat.id,
        "🔍 <b>Enter RC Number:</b>\n"
        "Example: <code>MH20EE7601</code>"
    )

@bot.message_handler(func=lambda m: m.text == "ℹ️ About Bot")
def about_bot(message):
    bot.send_message(
        message.chat.id,
        "🤖 <b>RC Info Bot</b>\n\n"
        "🔍 Search vehicle details by RC number\n\n"
        "📢 <b>User Commands:</b>\n"
        "/start - Start bot\n"
        "/referral - Get referral link\n"
        "/mycredit - Check credits\n"
        "/redeem - Redeem code\n\n"
        "🌟 <b>VIP Features:</b>\n"
        "- Unlimited searches\n"
        "- No channel requirements\n\n"
        "👑 <b>Owner Commands:</b>\n"
        "/addcredit - Add credits\n"
        "/removecredit - Remove credits\n"
        "/broadcast - Send message to all\n"
        "/users - List all users\n"
        "/makecode - Create redeem code\n"
        "/chkcredit - Check user credits\n"
        "/addvip - Add VIP user\n"
        "/removevip - Remove VIP user\n"
        "/listvip - List VIP users"
    )

@bot.message_handler(func=lambda m: m.text == "👤 My Credit")
def my_credit_btn(message):
    my_credit(message)

@bot.message_handler(func=lambda m: m.text == "💳 Buy Credit")
def buy_credit(message):
    bot.send_message(
        message.chat.id,
        "💳 <b>Buy Credits</b>\n\n"
        "Contact @snxrajput to purchase credits\n\n"
        "Or use /referral to earn free credits!"
    )

@bot.message_handler(func=lambda m: True)
def handle_rc_search(message):
    if message.text.startswith('/') or message.text in ["🔍 Search RC", "ℹ️ About Bot", "👤 My Credit", "💳 Buy Credit"]:
        return
    
    user_id = message.chat.id
    rc_number = message.text.strip().upper()

    # Skip channel check for VIP users and owner
    if not is_vip_user(user_id) and not all_channels_joined(user_id):
        join_markup = types.InlineKeyboardMarkup()
        buttons = [types.InlineKeyboardButton("Join", url=f"https://t.me/{channel[1:]}") for channel in CHANNELS]
        join_markup.row(*buttons)
        join_markup.add(types.InlineKeyboardButton("✅ Verify Join", callback_data="verify_join"))
        bot.send_message(user_id, "⚠️ Please join all channels first", reply_markup=join_markup)
        return

    # Skip credit check for VIP users and owner
    if not is_vip_user(user_id) and user_id != OWNER_ID:
        credits = get_credits(user_id)
        if credits <= 0:
            bot.send_message(user_id, "❌ You have 0 credits left\nUse /referral to earn more")
            return
        add_credits(user_id, -1)

    bot.send_message(user_id, f"🔍 <b>Searching for:</b> <code>{html.escape(rc_number)}</code>...")
    
    try:
        response = requests.get(API_URL.format(rc_number), timeout=10)
        if response.status_code == 200:
            data = response.json()
            result = "🚗 <b>Vehicle Details</b>\n\n"
            
            emoji_map = {
                "owner": "👤",
                "vehicle": "🚘", 
                "registration": "📝",
                "insurance": "🛡️",
                "fitness": "✅",
                "pollution": "🌿",
                "permit": "📋",
                "tax": "💰",
                "status": "ℹ️",
                "model": "🛠️",
                "year": "📅",
                "chassis": "🔧",
                "engine": "⚙️"
            }
            
            for key, value in data.items():
                key_lower = str(key).lower()
                emoji = emoji_map.get(key_lower, "🔹")
                
                if isinstance(value, dict):
                    nested_result = ""
                    for k, v in value.items():
                        k_lower = str(k).lower()
                        nested_emoji = emoji_map.get(k_lower, "▪️")
                        nested_result += f"{nested_emoji} <b>{html.escape(str(k))}:</b> <code>{html.escape(str(v))}</code>\n"
                    result += f"{emoji} <b>{html.escape(str(key))}:</b>\n{nested_result}\n"
                else:
                    result += f"{emoji} <b>{html.escape(str(key))}:</b> <code>{html.escape(str(value))}</code>\n\n"
            
            bot.send_message(user_id, result)
        else:
            if not is_vip_user(user_id) and user_id != OWNER_ID:
                add_credits(user_id, 1)  # Refund
            bot.send_message(user_id, "❌ <b>No data found for this RC number</b>")
    except Exception as e:
        if not is_vip_user(user_id) and user_id != OWNER_ID:
            add_credits(user_id, 1)  # Refund
        bot.send_message(user_id, f"⚠️ <b>Error:</b> <code>{html.escape(str(e))}</code>")

# ======== RUN BOT ========
if __name__ == "__main__":
    ensure_files()
    print("🤖 Bot is running with VIP features...")
    bot.infinity_polling()