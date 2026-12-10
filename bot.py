import asyncio
import os
import random
import string
import aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, LabeledPrice, PreCheckoutQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command, CommandStart, CommandObject
from aiohttp import web

# --- НАСТРОЙКИ ---
BOT_TOKEN = '9042539456:AAE1QnrHsCEk2Ead21aY5-RlQ544b6N9ib8'
WEBAPP_URL = 'https://ildilon99-dot.github.io/rocket-stars/'
ADMIN_ID = 5729062630

SUPABASE_URL = "https://amlwmkyyhbvicapfdhnz.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFtbHdta3l5aGJ2aWNhcGZkaG56Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY3NDY0MTcsImV4cCI6MjExMjMyMjQxN30.GD50lyxSETeIR07S-npqX8188z2WBWjc57yjFLoGeCg"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
user_states = {}

# --- ЗАПРОСЫ К БАЗЕ ---
async def sb_request(method, table, payload=None, params=None):
    url = f"{SUPABASE_URL}/rest/v1/{table}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=representation"
    }
    async with aiohttp.ClientSession() as session:
        try:
            if method == "GET":
                async with session.get(url, headers=headers, params=params) as resp:
                    return await resp.json() if resp.status == 200 else []
            elif method == "POST":
                async with session.post(url, headers=headers, json=payload) as resp:
                    return await resp.json() if resp.status in [200, 201] else {"error": await resp.text()}
            elif method == "PATCH":
                async with session.patch(url, headers=headers, json=payload, params=params) as resp:
                    return await resp.json()
        except Exception as e:
            print(f"Ошибка БД: {e}")
            return []

async def get_balance(user_id):
    res = await sb_request("GET", "users", params={"user_id": f"eq.{user_id}"})
    if res and isinstance(res, list) and len(res) > 0:
        return res[0].get('balance', 0)
    return 0

async def update_balance(user_id, amount):
    res = await sb_request("GET", "users", params={"user_id": f"eq.{user_id}"})
    if res and isinstance(res, list) and len(res) > 0:
        new_bal = res[0].get('balance', 0) + amount
        await sb_request("PATCH", "users", payload={"balance": new_bal}, params={"user_id": f"eq.{user_id}"})
    else:
        await sb_request("POST", "users", payload={"user_id": user_id, "balance": amount})

# --- БОТ ---
@dp.message(CommandStart(deep_link=True))
async def cmd_start_deeplink(message: Message, command: CommandObject):
    if command.args and command.args.startswith("withdraw_"):
        item_name = command.args.replace("withdraw_", "")
        username = message.from_user.username or "NoUsername"
        await sb_request("POST", "withdraw_requests", payload={
            "user_id": message.from_user.id,
            "username": username,
            "item_name": item_name,
            "status": "pending"
        })
        await message.answer(f"✅ Заявка на вывод {item_name} создана! Ожидайте, админ выдаст подарок.")
        return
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
    await update_balance(message.from_user.id, amount)
    
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    await sb_request("POST", "promos", payload={'code': code, 'reward': amount, 'uses_left': 1})
    
    await message.answer(f"✅ Оплачено {amount} ⭐!\nВаш промокод: `{code}` (введите в игре)")

@dp.message(Command("admin"))
async def admin_panel(message: Message):
    if message.from_user.id != ADMIN_ID: return
    res = await sb_request("GET", "withdraw_requests", params={"status": "eq.pending"})
    if not res:
        await message.answer("✅ Нет активных заявок.")
        return
    for req in res:
        text = f"📦 Заявка\n👤 @{req['username']}\n🎁 {req['item_name']}"
        await message.answer(text)

@dp.message(Command("createpromo"))
async def admin_create_promo(message: Message):
    if message.from_user.id != ADMIN_ID: return
    try:
        args = message.text.split()
        if len(args) != 3:
            await message.answer("❌ Использование: /createpromo [награда] [кол-во]")
            return
        reward = int(args[1])
        uses = int(args[2])
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        res = await sb_request("POST", "promos", payload={'code': code, 'reward': reward, 'uses_left': uses})
        await message.answer(f"✅ Промокод создан!\nКод: `{code}`\nНаграда: {reward}\nАктиваций: {uses}")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

# --- API ДЛЯ ИГРЫ ---
async def handle_api(request):
    headers = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type'}
    if request.method == 'OPTIONS': return web.Response(headers=headers)
    try:
        data = await request.json()
        action = data.get('action')
        user_id = data.get('user_id')
        
        if action == 'get_balance':
            return web.json_response({'balance': await get_balance(user_id)}, headers=headers)
        elif action == 'start_bet':
            bet = data.get('bet')
            bal = await get_balance(user_id)
            if bal >= bet:
                await update_balance(user_id, -bet)
                return web.json_response({'success': True, 'new_balance': bal - bet}, headers=headers)
            return web.json_response({'success': False, 'error': 'Мало монет'}, headers=headers)
        elif action == 'win_bet':
            await update_balance(user_id, data.get('win'))
            return web.json_response({'success': True}, headers=headers)
        elif action == 'check_promo':
            code = data.get('code', '').upper()
            res = await sb_request("GET", "promos", params={"code": f"eq.{code}"})
            if not res: return web.json_response({'success': False, 'msg': 'Нет кода'}, headers=headers)
            
            promo = res[0]
            if promo['uses_left'] <= 0: return web.json_response({'success': False, 'msg': 'Код не работает'}, headers=headers)
            
            used = await sb_request("GET", "used_promos", params={"user_id": f"eq.{user_id}", "code": f"eq.{code}"})
            if used and len(used) > 0:
                return web.json_response({'success': False, 'msg': 'Вы уже вводили этот код'}, headers=headers)

            await sb_request("PATCH", "promos", payload={'uses_left': promo['uses_left'] - 1}, params={"code": f"eq.{code}"})
            await sb_request("POST", "used_promos", payload={'user_id': user_id, 'code': code})
            await update_balance(user_id, promo['reward'])
            
            return web.json_response({'success': True, 'reward': promo['reward'], 'msg': f'+{promo["reward"]} монет'}, headers=headers)
            
        return web.json_response({'status': 'ok'}, headers=headers)
    except Exception as e:
        return web.json_response({'error': str(e)}, status=500, headers=headers)

# --- ПИНГ ДЛЯ RENDER ---
async def keep_alive():
    while True:
        await asyncio.sleep(600)
        try:
            async with aiohttp.ClientSession() as session:
                await session.get("https://rocket-bot-l4m9.onrender.com")
        except:
            pass

async def main():
    app = web.Application()
    app.router.add_post('/api', handle_api)
    app.router.add_get('/', lambda r: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    
    asyncio.create_task(keep_alive())
    
    print("Сервер запущен! Пинг включен.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
