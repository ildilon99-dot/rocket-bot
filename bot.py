import asyncio
import sqlite3
import os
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

# --- БОТ ---
@dp.message(CommandStart())
async def cmd_start(message: Message):
    if message.from_user.username:
        save_username(message.from_user.id, message.from_user.username)
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Играть", web_app=WebAppInfo(url=WEBAPP_URL))],
        [InlineKeyboardButton(text="⭐ Пополнить баланс", callback_data="buy_stars")]
    ])
    await message.answer("Добро пожаловать в Rocket Stars! 🚀", reply_markup=keyboard)

@dp.message(Command("add"))
async def admin_add(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        args = message.text.split()
        username = args[1].replace("@", "")
        amount = int(args[2])
        
        conn = sqlite3.connect('game.db')
        c = conn.cursor()
        c.execute("SELECT user_id FROM users WHERE LOWER(username) = ?", (username.lower(),))
        row = c.fetchone()
        
        if row:
            update_balance(row[0], amount)
            await message.answer(f"✅ Начислено {amount} монет @{username}")
        else:
            await message.answer(f"❌ Игрок @{username} не найден. Пусть он нажмет /start.")
        conn.close()
    except:
        await message.answer("❌ Ошибка. Используйте: /add @ник 1000")

@dp.callback_query(F.data == "buy_stars")
async def process_buy_stars(callback):
    await callback.message.answer("💰 Введите сумму в звездах (например, 100):")
    await callback.answer()

@dp.message(F.text.regexp(r'^\d+$'))
async def handle_amount(message: Message):
    amount = int(message.text)
    if amount < 1 or amount > 10000:
        await message.answer("❌ Введите сумму от 1 до 10000.")
        return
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

# --- ВЕБ-СЕРВЕР (чтобы Render не ругался) ---
async def handle_api(request):
    # Заглушка для проверки, что сервер жив
    return web.Response(text="OK", headers={'Access-Control-Allow-Origin': '*'})

async def main():
    app = web.Application()
    app.router.add_route('*', '/{tail:.*}', handle_api)
    runner = web.AppRunner(app)
    await runner.setup()
    
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    
    print(f"Сервер запущен на порту {port}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
