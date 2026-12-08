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

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

user_states = {}

# --- БАЗА ДАННЫХ ---
def init_db():
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 100)''')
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

# --- БОТ ---
@dp.message(CommandStart(deep_link=True))
async def cmd_start_deeplink(message: Message, command: CommandObject):
    # Если перешли по ссылке start=topup
    if command.args == "topup":
        user_states[message.from_user.id] = "waiting_for_amount"
        await message.answer("💰 Введите сумму в звездах, на которую хотите пополнить баланс (например, 100):")
        return
    
    # Если просто start
    await cmd_start(message)

@dp.message(CommandStart())
async def cmd_start(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Играть", web_app=WebAppInfo(url=WEBAPP_URL))],
        [InlineKeyboardButton(text="⭐ Пополнить баланс", callback_data="buy_stars")]
    ])
    await message.answer("Добро пожаловать в Rocket Stars! 🚀", reply_markup=keyboard)

@dp.callback_query(F.data == "buy_stars")
async def process_buy_stars(callback):
    user_states[callback.from_user.id] = "waiting_for_amount"
    await callback.message.answer("💰 Введите сумму в звездах, на которую хотите пополнить баланс (например, 100):")
    await callback.answer()

# Ловим введенную сумму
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
    payment = message.successful_payment
    amount = payment.total_amount
    update_balance(message.from_user.id, amount)
    await message.answer(f"✅ Успешно оплачено {amount} ⭐!\nБаланс пополнен на {amount} монет.")

# --- API ДЛЯ ИГРЫ ---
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
            
        elif action == 'create_invoice':
            amount = data.get('amount', 50)
            invoice_link = await bot.create_invoice_link(
                title="Пополнение Rocket Stars",
                description=f"Покупка {amount} монет",
                payload=f"topup_{amount}",
                currency="XTR",
                prices=[LabeledPrice(label="Монеты", amount=amount)]
            )
            return web.json_response({'invoice_url': invoice_link}, headers=headers)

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

async def main():
    app = web.Application()
    app.router.add_post('/api', handle_api)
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
