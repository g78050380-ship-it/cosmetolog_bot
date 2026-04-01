import telebot
from telebot import types
import datetime
import json
import os
import calendar

# --- КОНФІГ ---
# ОБОВ'ЯЗКОВО ОНОВИ ТОКЕН ПЕРЕД РЕЛІЗОМ
API_TOKEN = '8589469236:AAHHQfAGWn8Kpvwmbm2TR6DT656C_Lm9RUc'
ADMIN_ID = 5493592842 
bot = telebot.TeleBot(API_TOKEN)

DATA_FILE = 'crm_data.json'
BAN_FILE = 'blacklist.json'
LINE = "------------------------------------------\n"

# --- БАЗА ДАНИХ ---
PROCEDURES = {
    "🫧 Чистка обличчя": 750, "🧪 Пілінг PRX-T33": 1200, 
    "💆‍♀️ Карбоксітерапія": 900, "💎 Мікродермабразія": 850, 
    "✨ Мезотерапія": 1100, "☁️ Масаж обличчя": 600,
    "🧬 Фракційна мезо": 1300, "🎭 Альгінатна маска": 400
}

TIME_SLOTS = {
    "🌅 РАНОК": ["09:00", "10:00", "11:00"],
    "☀️ ДЕНЬ": ["12:00", "13:00", "14:00", "15:00", "16:00"],
    "🌙 ВЕЧІР": ["17:00", "18:00", "19:00", "20:00"]
}

user_states = {}
active_sessions = {}

def load_data(file):
    if os.path.exists(file):
        with open(file, 'r', encoding='utf-8') as f:
            try:
                data = json.load(f)
                return data if data else {}
            except: return {}
    return {}

def save_data(file, data):
    with open(file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

crm_db = load_data(DATA_FILE)
blacklist = load_data(BAN_FILE)

# --- КЛАВІАТУРИ ---
def main_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    m.add("🗓 Записатися", "👤 Мій Профіль")
    m.add("📜 Прайс-лист", "🆘 Підтримка")
    return m

# --- ОБРОБНИКИ КОМАНД ---
@bot.message_handler(commands=['start'])
def start_cmd(message):
    cid = str(message.chat.id)
    if cid in blacklist: return
    
    welcome = (
        "✨ <b>Привіт! Я — твій привітний віртуальний помічник BeautyPortal!</b> 🌸\n" + LINE +
        "Я з радістю допоможу тобі обрати ідеальний догляд та записатися на процедури. 💖\n\n"
        "Обери потрібну дію в меню нижче 👇"
    )
    bot.send_message(message.chat.id, welcome, parse_mode='HTML', reply_markup=main_menu())

# --- ПРОЦЕС ЗАПИСУ ---
@bot.message_handler(func=lambda m: m.text == "🗓 Записатися")
def start_booking(message):
    msg = bot.send_message(message.chat.id, "✨ <b>Давайте знайомитись!</b> 🥰\nЯк мені до Вас звертатися?", parse_mode='HTML')
    bot.register_next_step_handler(msg, get_name)

def get_name(message):
    user_states[message.chat.id] = {"name": message.text, "procs": []}
    msg = bot.send_message(message.chat.id, f"🤩 <b>Дуже приємно познайомитись, {message.text}!</b> 💖\nВведіть Ваш номер телефону, щоб ми могли зв'язатися:", parse_mode='HTML')
    bot.register_next_step_handler(msg, save_phone)

def save_phone(message):
    user_states[message.chat.id]["phone"] = message.text
    now = datetime.datetime.now()
    bot.send_message(message.chat.id, "📅 <b>Чудово! Тепер оберіть бажану дату візиту:</b> 🗓", 
                     reply_markup=create_calendar(now.year, now.month), parse_mode='HTML')

def create_calendar(year, month):
    markup = types.InlineKeyboardMarkup(row_width=7)
    days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]
    markup.add(*[types.InlineKeyboardButton(d, callback_data="ignore") for d in days])
    for week in calendar.monthcalendar(year, month):
        row = []
        for day in week:
            if day == 0: row.append(types.InlineKeyboardButton(" ", callback_data="ignore"))
            else:
                date_str = f"{day:02d}.{month:02d}.{year}"
                row.append(types.InlineKeyboardButton(str(day), callback_data=f"date_{date_str}"))
        markup.add(*row)
    return markup

def render_procs_keyboard(cid):
    s = user_states.get(cid, {"procs": []})
    kb = types.InlineKeyboardMarkup(row_width=1)
    total_sum = 0
    for p, price in PROCEDURES.items():
        is_selected = p in s["procs"]
        mark = "✅ " if is_selected else ""
        if is_selected: total_sum += price
        kb.add(types.InlineKeyboardButton(f"{mark}{p} — {price}₴", callback_data=f"tgl_{p}"))
    kb.add(types.InlineKeyboardButton(f"🚀 ПІДТВЕРДИТИ ЗАПИС (Разом: {total_sum}₴) 💖", callback_data="conf_procs"))
    return kb

# --- ОБРОБКА CALLBACKS ---
@bot.callback_query_handler(func=lambda call: True)
def handle_calls(call):
    cid = call.message.chat.id
    
    if call.data.startswith("date_"):
        if cid not in user_states: user_states[cid] = {"procs": []}
        user_states[cid]["date"] = call.data.split("_")[1]
        kb = render_procs_keyboard(cid)
        bot.edit_message_text(f"🗓 Обрана дата: <b>{user_states[cid]['date']}</b>\n✨ Тепер оберіть послуги, які Вас цікавлять:", 
                             cid, call.message.message_id, reply_markup=kb, parse_mode='HTML')

    elif call.data.startswith("tgl_"):
        proc = call.data.replace("tgl_", "")
        if proc in user_states[cid]["procs"]: user_states[cid]["procs"].remove(proc)
        else: user_states[cid]["procs"].append(proc)
        kb = render_procs_keyboard(cid)
        bot.edit_message_reply_markup(cid, call.message.message_id, reply_markup=kb)

    elif call.data == "conf_procs":
        if not user_states[cid].get("procs"):
            bot.answer_callback_query(call.id, "❌ Будь ласка, оберіть хоча б одну послугу! 🥺")
            return
        kb = types.InlineKeyboardMarkup(row_width=1)
        for cat in TIME_SLOTS: kb.add(types.InlineKeyboardButton(cat, callback_data=f"cat_{cat}"))
        bot.edit_message_text("🕒 <b>Оберіть зручний час доби:</b> ☀️🌙", cid, call.message.message_id, reply_markup=kb, parse_mode='HTML')

    elif call.data.startswith("cat_"):
        cat = call.data.split("_")[1]
        kb = types.InlineKeyboardMarkup(row_width=3)
        btns = [types.InlineKeyboardButton(t, callback_data=f"finish_{t}") for t in TIME_SLOTS[cat]]
        kb.add(*btns)
        bot.edit_message_text(f"⏰ <b>Оберіть точний час ({cat}):</b> ⏳", cid, call.message.message_id, reply_markup=kb, parse_mode='HTML')

    elif call.data.startswith("finish_"):
        time = call.data.split("_")[1]
        s = user_states[cid]
        total = sum(PROCEDURES[p] for p in s["procs"])
        procs_list = ", ".join(s["procs"])
        
        client_confirm = (
            f"✅ <b>ВИ УСПІШНО ЗАПИСАНІ!</b> 🎉\n{LINE}"
            f"📅 Дата: <b>{s['date']}</b>\n"
            f"🕒 Час: <b>{time}</b>\n"
            f"💰 Сума: <b>{total} грн</b>\n"
            f"📝 Послуги: {procs_list}\n{LINE}"
            "👩‍⚕️ <i>Косметолог зв'яжеться з Вами найближчим часом для підтвердження візиту!</i> 📱✨\n\n"
            "З нетерпінням чекаємо на Вас! 💖"
        )
        
        # Адмін бачить хто записався з клікабельним посиланням (якщо є юзернейм)
        username = call.from_user.username
        user_link = f"@{username}" if username else f"<a href='tg://user?id={cid}'>Профіль</a>"
        
        admin_info = (
            f"🔔 <b>НОВИЙ ЗАПИС!</b>\n{LINE}"
            f"👤 <b>Клієнт:</b> {s['name']} ({user_link})\n"
            f"📞 <b>Телефон:</b> {s['phone']}\n"
            f"📅 <b>Дата:</b> {s['date']}\n"
            f"⏰ <b>Час:</b> {time}\n"
            f"🧾 <b>Послуги:</b> {procs_list}\n"
            f"💵 <b>До сплати:</b> {total}₴\n{LINE}"
        )
        
        cid_s = str(cid)
        if cid_s not in crm_db: crm_db[cid_s] = {"name": s['name'], "history": [], "total_spent": 0}
        crm_db[cid_s]["history"].append({"date": s['date'], "time": time, "sum": total, "procs": procs_list})
        crm_db[cid_s]["total_spent"] += total
        save_data(DATA_FILE, crm_db)
        
        bot.send_message(ADMIN_ID, admin_info, parse_mode='HTML')
        bot.edit_message_text(client_confirm, cid, call.message.message_id, parse_mode='HTML')

    # Приєднання підтримки
    elif call.data.startswith("chat_"):
        uid = int(call.data.split("_")[1])
        active_sessions[ADMIN_ID] = uid
        active_sessions[uid] = ADMIN_ID
        
        # Повідомлення клієнту з представленням
        bot.send_message(uid, "👨‍💻 <b>Розробник приєднався до чату!</b>\n👋 Вітаю, я @ivan_2_0, чим можу допомогти сьогодні? ✨", 
                         parse_mode='HTML', reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("❌ ЗАВЕРШИТИ ДІАЛОГ"))
        
        # Повідомлення адміну
        bot.send_message(ADMIN_ID, f"🚀 З'єднано з клієнтом {uid}! Можеш писати.", 
                         reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("❌ ЗАВЕРШИТИ ДІАЛОГ"))

    elif call.data == "my_records":
        u = crm_db.get(str(cid), {"history": []})
        if not u["history"]:
            bot.answer_callback_query(call.id, "У Вас ще немає записів! 🥺")
            return
        res = "📋 <b>ВАШІ ОСТАННІ ЗАПИСИ:</b> ✨\n" + LINE
        for r in u["history"][-5:]:
            res += f"🗓 {r['date']} | ⏰ {r['time']}\n💰 {r['sum']}₴\n{LINE}"
        bot.send_message(cid, res, parse_mode='HTML')

# --- ПРОФІЛЬ ТА ТЕКСТ (ПІДТРИМКА) ---
@bot.message_handler(func=lambda m: True)
def handle_text(message):
    cid = message.chat.id
    if str(cid) in blacklist: return

    if message.text == "👤 Мій Профіль":
        u = crm_db.get(str(cid), {"history": [], "total_spent": 0})
        txt = f"👤 <b>ПРОФІЛЬ: {u.get('name', 'Клієнт')}</b> 💖\n{LINE}💰 Загальні витрати: <b>{u['total_spent']} грн</b>\n📅 Кількість візитів: <b>{len(u['history'])}</b>\n{LINE}\nДякуємо, що обираєте нас! 🥰"
        kb = types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("📋 МОЇ ЗАПИСИ", callback_data="my_records"))
        bot.send_message(cid, txt, parse_mode='HTML', reply_markup=kb)
        return

    if message.text == "📜 Прайс-лист":
        p_txt = "📜 <b>НАШ ПРАЙС-ЛИСТ:</b> 🌸\n\n" + "\n".join([f"🔹 <b>{k}</b>: {v}₴" for k, v in PROCEDURES.items()])
        bot.send_message(cid, p_txt, parse_mode='HTML')
        return

    # Завершення діалогу підтримки
    if message.text == "❌ ЗАВЕРШИТИ ДІАЛОГ":
        partner = active_sessions.pop(cid, None)
        if partner: 
            active_sessions.pop(partner, None)
            bot.send_message(partner, "🔌 <b>Діалог завершено.</b>\nМи щиро сподіваємося, що змогли Вам допомогти! 🥰 Якщо виникнуть ще питання — завжди раді бачити Вас у підтримці! Бажаємо чудового дня! 🌸💖", parse_mode='HTML', reply_markup=main_menu())
        bot.send_message(cid, "🔌 Ви вийшли з чату підтримки.", reply_markup=main_menu())
        return

    # Якщо юзер або адмін у чаті
    if cid in active_sessions:
        partner_id = active_sessions[cid]
        prefix = "👨‍💻 <b>Розробник:</b>\n" if cid == ADMIN_ID else "👤 <b>Клієнт:</b>\n"
        bot.send_message(partner_id, f"{prefix}{message.text}", parse_mode='HTML')
        return

    # Логіка Підтримки з перевіркою часу
    if message.text == "🆘 Підтримка":
        now = datetime.datetime.now()
        # Перевірка: чи робочий час (від 09:00 до 22:59)
        if 9 <= now.hour < 23:
            msg = bot.send_message(cid, "📝 <b>Напишіть Ваше питання одним повідомленням:</b> 👇\n(Наш фахівець відповість Вам найближчим часом 🥰)", parse_mode='HTML')
            bot.register_next_step_handler(msg, send_ticket_to_admin)
        else:
            bot.send_message(cid, "🌙 <b>Зараз ми відпочиваємо!</b>\nНаша підтримка працює з 09:00 до 23:00. Будь ласка, напишіть нам в робочий час, і ми з радістю Вам допоможемо! 💖💤", parse_mode='HTML')

def send_ticket_to_admin(message):
    user_name = message.from_user.full_name
    username = message.from_user.username
    user_link = f"@{username}" if username else f"<a href='tg://user?id={message.chat.id}'>Профіль</a>"
    
    admin_text = f"📩 <b>НОВИЙ ТІКЕТ!</b>\nВід: {user_name} ({user_link})\n\n<b>Текст:</b>\n<i>{message.text}</i>"
    
    bot.send_message(ADMIN_ID, admin_text, parse_mode='HTML', 
        reply_markup=types.InlineKeyboardMarkup().add(types.InlineKeyboardButton("Приєднатися до чату", callback_data=f"chat_{message.chat.id}")))
    
    bot.send_message(message.chat.id, "✅ <b>Ваш запит відправлено!</b>\nОчікуйте на відповідь розробника. ⏳✨", parse_mode='HTML')

if __name__ == "__main__":
    print("Бот запущений...")
    bot.polling(none_stop=True)