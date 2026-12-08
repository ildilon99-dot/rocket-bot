import asyncio
import sqlite3
import os
import json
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
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 100, username TEXT)''')
    conn.commit()
    conn.close()

def get_user_id_by_username(username):
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE LOWER(username) = ?", (username.lower(),))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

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

def save_username(user_id, username):
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute("UPDATE users SET username = ? WHERE user_id = ?", (username, user_id))
    if c.rowcount == 0:
        c.execute("INSERT INTO users (user_id, balance, username) VALUES (?, 100, ?)", (user_id, username))
    conn.commit()
    conn.close()

init_db()

# --- АДМИН-КОМАНДА ---
@dp.message(Command("add"))
async def admin_add(message: Message):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        args = message.text.split()
        if len(args) != 3:
            await message.answer("❌ Использование: /add @username 1000")
            return

        username = args[1].replace("@", "")
        amount = int(args[2])

        target_id = get_user_id_by_username(username)
        if not target_id:
            await message.answer(f"❌ Игрок @{username} не найден. Пусть он нажмет /start в боте.")
            return

        update_balance(target_id, amount)
        await message.answer(f"✅ Игроку @{username} начислено {amount} монет!")
        
        try:
            await bot.send_message(target_id, f"🎁 Админ начислил вам {amount} монет!")
        except:
            pass

    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

# --- ОСТАЛЬНОЙ КОД БОТА ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    if message.from_user.username:
        save_username(message.from_user.id, message.from_user.username)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Играть", web_app=WebAppInfo(url=WEBAPP_URL))],
        [InlineKeyboardButton(text="⭐ Пополнить баланс", callback_data="buy_stars")]
    ])
    await message.answer("Добро пожаловать в Rocket Stars! 🚀", reply_markup=keyboard)

@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    amount = message.successful_payment.total_amount
    update_balance(message.from_user.id, amount)
    await message.answer(f"✅ Оплачено {amount} ⭐! Баланс пополнен.")

# --- API ---
async def handle_api(request):
    headers = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type'}
    if request.method == 'OPTIONS': return web.Response(headers=headers)
    
    try:
        data = await request.json()
        action = data.get('action')
        user_id = data.get('user_id')
        
        if action == 'get_balance':
            return web.json_response({'balance': get_balance(user_id)}, headers=headers)
        elif action == 'start_bet':
            bet = data.get('bet')
            bal = get_balance(user_id)
            if bal >= bet:
                update_balance(user_id, -bet)
                return web.json_response({'success': True, 'new_balance': bal - bet}, headers=headers)
            return web.json_response({'success': False, 'error': 'Мало монет'}, headers=headers)
        elif action == 'win_bet':
            update_balance(user_id, data.get('win'))
            return web.json_response({'success': True}, headers=headers)
            
        return web.json_response({'status': 'ok'}, headers=headers)
    except Exception as e:
        return web.json_response({'error': str(e)}, status=500, headers=headers)

async def main():
    app = web.Application()
    app.router.add_post('/api', handle_api)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
