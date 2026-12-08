import asyncio
import sqlite3
import os
import random
import string
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, LabeledPrice, PreCheckoutQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command, CommandStart, CommandObject
from aiohttp import web

# --- НАСТРОЙКИ ---
BOT_TOKEN = '9042539456:AAEZKFh3hffivcK-3H91NwJ3l3dLnGiZxrg'
WEBAPP_URL = 'https://ildilon99-dot.github.io/rocket-stars/'
ADMIN_ID = 5729062630

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_states = {}

# --- БАЗА ДАННЫХ ---
def init_db():
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 100)''')
    c.execute('''CREATE TABLE IF NOT EXISTS promos (code TEXT PRIMARY KEY, reward INTEGER, uses_left INTEGER)''')
    c.execute('''CREATE TABLE IF NOT EXISTS used_promos (user_id INTEGER, code TEXT)''')
    conn.commit()
    conn.close()

def get_balance(user_id):
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    row = c.fetchone()
    if not row:
        c.execute("INSERT INTO users (user_id, balance) VALUES (?, 100)", (user_id,))
        conn.commit()
        balance = 100
    else:
        balance = row[0]
    conn.close()
    return balance

def update_balance(user_id, amount):
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

init_db()

# --- КОМАНДЫ БОТА ---
@dp.message(CommandStart(deep_link=True))
async def cmd_start_deeplink(message: Message, command: CommandObject):
    if command.args == "topup":
        user_states[message.from_user.id] = "waiting_for_amount"
        await message.answer("💰 Введите сумму в звездах, на которую хотите пополнить баланс (например, 100):")
        return
    await cmd_start(message)

@dp.message(CommandStart())
async def cmd_start(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Играть", web_app=WebAppInfo(url=WEBAPP_URL))],
        [InlineKeyboardButton(text="⭐ Пополнить баланс", callback_data="buy_stars")]
    ])
    await message.answer("Добро пожаловать в Rocket Stars! 🚀", reply_markup=keyboard)

# --- АДМИНКА: СОЗДАНИЕ ПРОМОКОДА ---
@dp.message(Command("createpromo"))
async def admin_create_promo(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        args = message.text.split()
        if len(args) != 3:
            await message.answer("❌ Использование: /createpromo [награда] [кол-во активаций]\nПример: /createpromo 500 10")
            return
        
        reward = int(args[1])
        uses = int(args[2])
        
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        conn = sqlite3.connect('game.db')
        c = conn.cursor()
        c.execute("INSERT INTO promos (code, reward, uses_left) VALUES (?, ?, ?)", (code, reward, uses))
        conn.commit()
        conn.close()
        
        await message.answer(f"✅ Промокод создан!\n\nКод: `{code}`\nНаграда: {reward} монет\nАктиваций: {uses}")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

# --- ОПЛАТА ---
@dp.callback_query(F.data == "buy_stars")
async def process_buy_stars(callback):
    user_states[callback.from_user.id] = "waiting_for_amount"
    await callback.message.answer("💰 Введите сумму в звездах (например, 100):")
    await callback.answer()

@dp.message(F.text.regexp(r'^\d+$'))
async def handle_amount(message: Message):
    if user_states.get(message.from_user.id) == "waiting_for_amount":
        amount = int(message.text)
        if amount < 1 or amount > 10000:
            await message.answer("❌ Введите сумму от 1 до 10000 звезд.")
            return
        user_states[message.from_user.id] = None
        await bot.send_invoice(
            chat_id=message.from_user.id,
            title="Пополнение Rocket Stars",
            description=f"Покупка {amount} игровых монет",
            payload=f"topup_{amount}",
            currency="XTR",
            prices=[LabeledPrice(label="Монеты", amount=amount)]
        )

@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    await query.answer(ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    amount = message.successful_payment.total_amount
    update_balance(message.from_user.id, amount)
    await message.answer(f"✅ Оплачено {amount} ⭐! Баланс пополнен.")

# --- API ДЛЯ ИГРЫ (ПРОВЕРКА ПРОМОКОДОВ И СТАВОК) ---
async def handle_api(request):
    headers = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type'}
    if request.method == 'OPTIONS':
        return web.Response(headers=headers)
    try:
        data = await request.json()
        action = data.get('action')
        user_id = data.get('user_id')
        
        if action == 'get_balance':
            return web.json_response({'balance': get_balance(user_id)}, headers=headers)
            
        elif action == 'check_promo':
            code = data.get('code', '').upper()
            conn = sqlite3.connect('game.db')
            c = conn.cursor()
            
            c.execute("SELECT reward, uses_left FROM promos WHERE code = ?", (code,))
            promo = c.fetchone()
            
            if not promo:
                conn.close()
                return web.json_response({'success': False, 'msg': 'Такого кода нет'}, headers=headers)
                
            reward, uses_left = promo
            
            if uses_left <= 0:
                conn.close()
                return web.json_response({'success': False, 'msg': 'Этот код больше не работает'}, headers=headers)
                
            c.execute("SELECT 1 FROM used_promos WHERE user_id = ? AND code = ?", (user_id, code))
            if c.fetchone():
                conn.close()
                return web.json_response({'success': False, 'msg': 'Вы уже вводили этот промокод'}, headers=headers)
                
            # Активируем
            c.execute("UPDATE promos SET uses_left = uses_left - 1 WHERE code = ?", (code,))
            c.execute("INSERT INTO used_promos (user_id, code) VALUES (?, ?)", (user_id, code))
            c.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (reward, user_id))
            
            if c.rowcount == 0:
                c.execute("INSERT INTO users (user_id, balance) VALUES (?, ?)", (user_id, 100 + reward))
                
            conn.commit()
            conn.close()
            return web.json_response({'success': True, 'msg': f'+{reward} звёзд на ваш баланс'}, headers=headers)
            
        elif action == 'start_bet':
            bet_amount = data.get('bet')
            current_bal = get_balance(user_id)
            if current_bal >= bet_amount:
                update_balance(user_id, -bet_amount)
                return web.json_response({'success': True, 'new_balance': current_bal - bet_amount}, headers=headers)
            return web.json_response({'success': False, 'error': 'Недостаточно средств'}, headers=headers)

        elif action == 'win_bet':
            win_amount = data.get('win')
            update_balance(user_id, win_amount)
            return web.json_response({'success': True}, headers=headers)
            
        return web.json_response({'status': 'ok'}, headers=headers)
    except Exception as e:
        return web.json_response({'error': str(e)}, status=500, headers=headers)

# --- ВЕБ-СЕРВЕР ---
async def main():
    app = web.Application()
    app.router.add_post('/api', handle_api)
    app.router.add_get('/', lambda r: web.Response(text="OK"))
    
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    
    print(f"✅ Сервер API запущен на порту {port}")
    print("✅ Бот запущен. Ожидание сообщений...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
