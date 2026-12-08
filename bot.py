import asyncio
import os
import random
import string
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, LabeledPrice, PreCheckoutQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.filters import Command, CommandStart, CommandObject
from aiohttp import web
import supabase

# --- НАСТРОЙКИ ---
BOT_TOKEN = '9042539456:AAEZKFh3hffivcK-3H91NwJ3l3dLnGiZxrg'
WEBAPP_URL = 'https://ildilon99-dot.github.io/rocket-stars/'
ADMIN_ID = 5729062630

SUPABASE_URL = "https://amlwmkyyhbvicapfdhnz.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFtbHdta3l5aGJ2aWNhcGZkaG56Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY3NDY0MTcsImV4cCI6MjExMjMyMjQxN30.GD50lyxSETeIR07S-npqX8188z2WBWjc57yjFLoGeCg"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
supabase_client = supabase.create_client(SUPABASE_URL, SUPABASE_KEY)

user_states = {}

# --- ФУНКЦИИ БАЗЫ ДАННЫХ ---
def get_balance(user_id):
    try:
        res = supabase_client.table('users').select('balance').eq('user_id', user_id).execute()
        if res.data:
            return res.data[0]['balance']
        else:
            # Если нет, создаем с 0
            supabase_client.table('users').insert({'user_id': user_id, 'balance': 0}).execute()
            return 0
    except Exception as e:
        print(f"Ошибка БД (get): {e}")
        return 0

def update_balance(user_id, amount):
    try:
        # Проверяем, есть ли пользователь
        res = supabase_client.table('users').select('balance').eq('user_id', user_id).execute()
        if res.data:
            new_bal = res.data[0]['balance'] + amount
            supabase_client.table('users').update({'balance': new_bal}).eq('user_id', user_id).execute()
        else:
            supabase_client.table('users').insert({'user_id': user_id, 'balance': amount}).execute()
    except Exception as e:
        print(f"Ошибка БД (update): {e}")

# --- БОТ ---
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

# --- АДМИНКА ---
@dp.message(Command("add"))
async def admin_add(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        args = message.text.split()
        if len(args) != 3:
            await message.answer("❌ Использование: /add [user_id] [сумма]\nПример: /add 123456789 1000")
            return
        
        target_id = int(args[1])
        amount = int(args[2])
        update_balance(target_id, amount)
        await message.answer(f"✅ Пользователю {target_id} начислено {amount} монет!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

@dp.message(Command("createpromo"))
async def admin_create_promo(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        args = message.text.split()
        if len(args) != 3:
            await message.answer("❌ Использование: /createpromo [награда] [кол-во активаций]")
            return
        
        reward = int(args[1])
        uses = int(args[2])
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        
        supabase_client.table('promos').insert({'code': code, 'reward': reward, 'uses_left': uses}).execute()
        await message.answer(f"✅ Промокод создан!\nКод: `{code}`\nНаграда: {reward}\nАктиваций: {uses}")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")

# --- API ДЛЯ ИГРЫ (Mini App) ---
async def handle_api(request):
    headers = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type'}
    if request.method == 'OPTIONS':
        return web.Response(headers=headers)
    try:
        data = await request.json()
        action = data.get('action')
        user_id = data.get('user_id')
        
        if action == 'get_balance':
            bal = get_balance(user_id)
            return web.json_response({'balance': bal}, headers=headers)
            
        elif action == 'start_bet':
            bet = data.get('bet')
            bal = get_balance(user_id)
            if bal >= bet:
                update_balance(user_id, -bet)
                return web.json_response({'success': True, 'new_balance': bal - bet}, headers=headers)
            return web.json_response({'success': False, 'error': 'Мало монет'}, headers=headers)
            
        elif action == 'win_bet':
            win = data.get('win')
            update_balance(user_id, win)
            return web.json_response({'success': True}, headers=headers)
            
        elif action == 'check_promo':
            code = data.get('code', '').upper()
            res = supabase_client.table('promos').select('*').eq('code', code).execute()
            
            if not res.data:
                return web.json_response({'success': False, 'msg': 'Такого кода нет'}, headers=headers)
            
            promo = res.data[0]
            if promo['uses_left'] <= 0:
                return web.json_response({'success': False, 'msg': 'Код больше не работает'}, headers=headers)
                
            # Проверяем, использовал ли юзер
            res_used = supabase_client.table('used_promos').select('*').eq('user_id', user_id).eq('code', code).execute()
            if res_used.data:
                return web.json_response({'success': False, 'msg': 'Вы уже вводили этот код'}, headers=headers)
                
            # Активируем
            supabase_client.table('promos').update({'uses_left': promo['uses_left'] - 1}).eq('code', code).execute()
            supabase_client.table('used_promos').insert({'user_id': user_id, 'code': code}).execute()
            update_balance(user_id, promo['reward'])
            
            return web.json_response({'success': True, 'msg': f'+{promo["reward"]} монет'}, headers=headers)
            
        return web.json_response({'status': 'ok'}, headers=headers)
    except Exception as e:
        return web.json_response({'error': str(e)}, status=500, headers=headers)

async def main():
    app = web.Application()
    app.router.add_post('/api', handle_api)
    app.router.add_get('/', lambda r: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print("Сервер запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
