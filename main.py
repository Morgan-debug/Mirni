import asyncio
import logging
import random
import string
from datetime import datetime

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery,
    Message,
    BotCommand,
    BotCommandScopeDefault,
    BotCommandScopeChat,
    InputMediaPhoto,
)

# ============================================
# ⚙️  НАСТРОЙКИ
# ============================================
API_TOKEN = "8949128817:AAGGrx0RXXRemJrBIEniwdRerXMeGjJJqrc"

# Основные супер-админы (ты)
MAIN_ADMINS = [893809510] 

# Логотип
MAIN_LOGO = "https://i.postimg.cc/7YQdBF8n/i-(1).jpg"

# ============================================
# ИНИЦИАЛИЗАЦИЯ
# ============================================
logging.basicConfig(level=logging.INFO)
storage = MemoryStorage()
bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=storage)

user_data = {}
deals = {}

# --- FSM ---
class DealStates(StatesGroup):
    choose_currency = State()
    choose_paymethod = State()
    enter_amount = State()
    enter_description = State()

class ReqStates(StatesGroup):
    add_card = State()
    add_ton = State()
    add_usdt = State()
    add_stars = State()
    add_btc = State()

class AdminStates(StatesGroup):
    waiting_for_mail_text = State()

# ============================================
# ГЕНЕРАЦИЯ И ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================
def generate_deal_code():
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))

def get_user_info(user_id):
    data = user_data.get(user_id, {})
    return {
        "username": data.get("username", "Неизвестный"),
        "rating": data.get("rating", 0),
        "deals": data.get("deals", 0),
        "deals_history": data.get("deals_history", []),
        "ref_count": data.get("ref_count", 0),
        "ref_earned": data.get("ref_earned", 0.0),
        "card": data.get("card", None),
        "ton": data.get("ton", None),
        "usdt": data.get("usdt", None),
        "stars": data.get("stars", None),
        "btc": data.get("btc", None),
    }

def has_requisites(user_id):
    data = user_data.get(user_id, {})
    return bool(data.get("card") or data.get("ton") or data.get("usdt") or data.get("stars") or data.get("btc"))

def is_admin(user_id):
    if user_id in MAIN_ADMINS:
        return True
    return user_data.get(user_id, {}).get("is_bot_admin", False)

# ============================================
# УНИВЕРСАЛЬНАЯ ФУНКЦИЯ ОТПРАВКИ МЕНЮ
# ============================================
async def send_menu_with_logo(message_or_callback, text: str, keyboard=None, parse_mode="HTML"):
    try:
        if isinstance(message_or_callback, CallbackQuery):
            try:
                await message_or_callback.message.edit_media(
                    InputMediaPhoto(media=MAIN_LOGO, caption=text, parse_mode=parse_mode),
                    reply_markup=keyboard
                )
            except:
                await message_or_callback.message.delete()
                await message_or_callback.message.answer_photo(
                    photo=MAIN_LOGO, caption=text, reply_markup=keyboard, parse_mode=parse_mode
                )
        else:
            await message_or_callback.answer_photo(
                photo=MAIN_LOGO, caption=text, reply_markup=keyboard, parse_mode=parse_mode
            )
    except:
        if isinstance(message_or_callback, CallbackQuery):
            await message_or_callback.message.edit_text(text, reply_markup=keyboard, parse_mode=parse_mode)
        else:
            await message_or_callback.answer(text, reply_markup=keyboard, parse_mode=parse_mode)

# ============================================
# КЛАВИАТУРЫ
# ============================================
def get_main_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💰 Создать сделку", callback_data="create_deal"), InlineKeyboardButton(text="🖤 Мои сделки", callback_data="my_deals")],
            [InlineKeyboardButton(text="⭐ Рефералы", callback_data="referral"), InlineKeyboardButton(text="📋 Профиль", callback_data="profile")],
            [InlineKeyboardButton(text="💳 Реквизиты", callback_data="requisites")],
            [InlineKeyboardButton(text="🆘 Поддержка", url="https://t.me/Binansesupport")],
            [InlineKeyboardButton(text="🖥 О сервисе", callback_data="about_service")],
        ]
    )

def get_back_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )

def get_admin_panel():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton(text="➕ Накрутка сделок (+5)", callback_data="admin_add_deals")],
            [InlineKeyboardButton(text="⭐ Накрутка рейтинга (+1)", callback_data="admin_add_ret")],
            [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_mail")],
            [InlineKeyboardButton(text="⬅ Назад в меню", callback_data="back_main")]
        ]
    )

# ============================================
# ЕДИНЫЙ ОБРАБОТЧИК /start
# ============================================
@dp.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject):
    user_id = message.from_user.id
    args = command.args

    if args:
        if args.isdigit() and int(args) != user_id:
            ref_owner = int(args)
            if ref_owner not in user_data:
                user_data[ref_owner] = {"ref_count": 0, "ref_earned": 0.0}
            if user_id not in user_data:
                user_data[user_id] = {"ref_count": 0}
            user_data[ref_owner]["ref_count"] += 1
            await bot.send_message(ref_owner, f"👋 У вас новый реферал!\n➕ Всего рефералов: {user_data[ref_owner]['ref_count']}")

        elif args.startswith("deal_"):
            deal_code = args.replace("deal_", "")
            
            if deal_code not in deals:
                await message.answer("❌ Сделка не найдена.")
                return
            
            deal = deals[deal_code]
            if deal["status"] != "waiting":
                await message.answer("❌ Эта сделка уже завершена или неактивна.")
                return
            
            if deal["seller_id"] == user_id:
                await message.answer("❌ Вы не можете купить у самого себя.")
                return

            deal["buyer_id"] = user_id
            deal["status"] = "paid"
            
            # Сообщение продавцу
            await bot.send_message(
                deal["seller_id"],
                f"🔔 <b>К вашей сделке присоединились!</b>\n\n"
                f"🔒 Сделка #{deal_code}\n"
                f"📊 Статус: участники собраны\n"
                f"🛒 Покупатель: {user_id}\n"
                f"🔥 Продавец: {deal['seller_id']}\n"
                f"💰 Сумма: {deal['amount']} {deal['currency']}"
            )

            buyer_text = (
                f"> 🔒 <b>Вы вошли в сделку #{deal_code}</b>\n"
                f"> 📊 Статус: участники собраны\n"
                f"> 🪙 Вы: 🛒 Покупатель\n\n"
                f"> 🛒 Покупатель: {user_id}\n"
                f"> 🔥 Продавец: {deal['seller_id']}\n"
                f"> 🇷🇺 Валюта: {deal['currency']}\n"
                f"> 💰 Сумма: {deal['amount']}\n"
                f"> 📦 Описание: {deal['description']}"
            )
            
            keyboard = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="💳 Оплатить", callback_data=f"paynow_{deal_code}")],
                    [InlineKeyboardButton(text="🗑 Отменить сделку", callback_data=f"cancel_deal_{deal_code}")],
                    [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
                ]
            )
            await message.answer(buyer_text, reply_markup=keyboard, parse_mode="HTML")
            return

    if user_id not in user_data:
        user_data[user_id] = {
            "username": message.from_user.username or "Пользователь",
            "rating": 0,
            "deals": 0,
            "deals_history": [],
            "ref_count": 0,
            "ref_earned": 0.0,
            "card": None, "ton": None, "usdt": None, "stars": None, "btc": None,
            "is_bot_admin": False
        }

    welcome_text = (
        "🚀 <b>Добро пожаловать!</b>\n\n"
        "🤝 <b>Binance</b> — специализированный сервис по обеспечению безопасности вне биржевых сделок.\n"
        "✨ Автоматизированный алгоритм исполнения.\n"
        "⚡ Скорость и автоматизация.\n"
        "💰 Удобный и быстрый вывод средств.\n\n"
        "🟧 Комиссия сервиса: <b>3%</b>\n"
        "🟧 Режим работы: <b>24/7</b>\n"
        "🟧 Техническая поддержка: <b>@Binansesupport</b>\n\n"
        "⬇️ <b>Выберите нужный раздел ниже:</b>"
    )

    await send_menu_with_logo(message, welcome_text, get_main_menu())

# ============================================
# КОМАНДА /buy
# ============================================
@dp.message(Command("buy"))
async def buy_deal(message: Message, command: CommandObject):
    if not is_admin(message.from_user.id):
        return

    args = command.args
    if not args:
        await message.answer("❌ Используйте: /buy #КОД_СДЕЛКИ (например: /buy #a1b2c3d4)")
        return

    deal_code = args.replace("#", "").strip().lower()

    if deal_code not in deals:
        await message.answer("❌ Сделка с таким номером не найдена.")
        return

    deal = deals[deal_code]
    if deal["status"] != "waiting":
        await message.answer("❌ Эта сделка уже завершена или неактивна.")
        return

    if deal["seller_id"] == message.from_user.id:
        await message.answer("❌ Вы не можете купить у самого себя.")
        return

    deal["buyer_id"] = message.from_user.id
    deal["status"] = "paid"

    await bot.send_message(
        deal["seller_id"],
        f"🔔 <b>Покупатель присоединился через /buy!</b>\n\n"
        f"🔒 Сделка #{deal_code}\n"
        f"📊 Статус: участники собраны\n"
        f"🛒 Покупатель: {message.from_user.id}\n"
        f"🔥 Продавец: {deal['seller_id']}\n"
        f"💰 Сумма: {deal['amount']} {deal['currency']}"
    )

    buyer_text = (
        f"> 🔒 <b>Вы перешли к сделке #{deal_code}</b>\n"
        f"> 📊 Статус: участники собраны\n"
        f"> 🪙 Вы: 🛒 Покупатель\n\n"
        f"> 🛒 Покупатель: {message.from_user.id}\n"
        f"> 🔥 Продавец: {deal['seller_id']}\n"
        f"> 🇷🇺 Валюта: {deal['currency']}\n"
        f"> 💰 Сумма: {deal['amount']}\n"
        f"> 📦 Описание: {deal['description']}"
    )
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Оплатить", callback_data=f"paynow_{deal_code}")],
            [InlineKeyboardButton(text="🗑 Отменить сделку", callback_data=f"cancel_deal_{deal_code}")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await message.answer(buyer_text, reply_markup=keyboard, parse_mode="HTML")

# ============================================
# НАЗАД
# ============================================
@dp.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery):
    text = "Выберите нужный раздел ниже:"
    await send_menu_with_logo(callback, text, get_main_menu())

# ============================================
# О СЕРВИСЕ
# ============================================
@dp.callback_query(F.data == "about_service")
async def about_service(callback: CallbackQuery):
    text = (
        "ℹ️ О сервисе Binance\n\n"
        "1️⃣ Автоматические сделки с NFT и подарками\n"
        "2️⃣ Полная защита обеих сторон\n"
        "3️⃣ Реферальная программа — 50% от комиссии\n"
        "4️⃣ Передача товаров через менеджера: @Binansesupport\n\n"
        "💰 Нужен баланс? Нажмите кнопку ниже."
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💰 Баланс", callback_data="balance")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

# ============================================
# БАЛАНС
# ============================================
@dp.callback_query(F.data == "balance")
async def balance_menu(callback: CallbackQuery):
    text = (
        "💵 Ваш баланс:\n\n"
        "🤍 Ваш баланс пока пуст\n"
        "📈 Завершённых сделок: 0\n\n"
        "⚠️ Для вывода средств необходимо минимум 1 завершённых сделок"
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Пополнить", callback_data="topup")],
            [InlineKeyboardButton(text="🔄 Обмен валют", callback_data="exchange_start")],
            [InlineKeyboardButton(text="💸 Вывод средств", callback_data="withdraw")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

@dp.callback_query(F.data == "topup")
async def topup(callback: CallbackQuery):
    text = "💳 Пополнение\n\nВыберите способ пополнения:\n\n💡 После оплаты баланс обновится автоматически"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🤖 CryptoBot", callback_data="not_working")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="balance")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

@dp.callback_query(F.data == "withdraw")
async def withdraw(callback: CallbackQuery):
    text = "❌ Вывод средств\n\nДанный раздел временно недоступен."
    await send_menu_with_logo(callback, text, get_back_menu())

@dp.callback_query(F.data == "not_working")
async def not_working(callback: CallbackQuery):
    await callback.answer("⛔ Данная функция временно не работает.", show_alert=True)

# ============================================
# РЕФЕРАЛЫ
# ============================================
@dp.callback_query(F.data == "referral")
async def referral_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    bot_user = await bot.get_me()
    ref_link = f"https://t.me/{bot_user.username}?start={user_id}"
    info = get_user_info(user_id)

    text = (
        "📊 Реферальная программа\n\n"
        f"Ваша ссылка: <code>{ref_link}</code>\n"
        f"👥 Рефералов: {info['ref_count']}\n"
        f"💰 Заработано: {info['ref_earned']} TON\n\n"
        f"📢 Бонус: 50% от комиссии с каждой сделки реферала!"
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔗 Скопировать ссылку", callback_data="copy_ref")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

@dp.callback_query(F.data == "copy_ref")
async def copy_ref(callback: CallbackQuery):
    await callback.answer("Ссылка скопирована! (Для копирования нажмите на код выше)", show_alert=True)

# ============================================
# ПРОФИЛЬ
# ============================================
@dp.callback_query(F.data == "profile")
async def profile_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    info = get_user_info(user_id)
    
    hist = "\n".join(info["deals_history"][-5:]) if info["deals_history"] else "Нет истории"

    text = (
        f"👤 Ваш профиль\n\n"
        f"⭐ Рейтинг: {info['rating']} ★\n"
        f"✅ Успешных сделок: {info['deals']}\n"
        f"💳 Карта: {info['card'] or 'Не указана'}\n"
        f"💎 TON: {info['ton'] or 'Не указан'}\n"
        f"🪙 USDT (TRC20): {info['usdt'] or 'Не указан'}\n"
        f"🌟 Stars: {info['stars'] or 'Не указаны'}\n"
        f"🟠 BTC: {info['btc'] or 'Не указан'}\n\n"
        f"📜 Последние сделки:\n{hist}"
    )
    await send_menu_with_logo(callback, text, get_back_menu())

# ============================================
# РЕКВИЗИТЫ
# ============================================
@dp.callback_query(F.data == "requisites")
async def requisites_menu(callback: CallbackQuery):
    text = (
        "💼 Мои реквизиты\n\n"
        "💎 TON-кошелёк: —\n"
        "💳 Карта: —\n"
        "⭐ Stars: —\n"
        "🪙 USDT (TRC20): —\n"
        "🟠 BTC: —"
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💎 TON-кошелёк", callback_data="add_ton")],
            [InlineKeyboardButton(text="💳 Карта", callback_data="add_card")],
            [InlineKeyboardButton(text="⭐ Stars", callback_data="add_stars")],
            [InlineKeyboardButton(text="🪙 USDT (TRC20)", callback_data="add_usdt")],
            [InlineKeyboardButton(text="🟠 BTC", callback_data="add_btc")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

@dp.callback_query(F.data.startswith("add_"))
async def add_req_start(callback: CallbackQuery, state: FSMContext):
    typ = callback.data.replace("add_", "")
    text_map = {"card": "💳 Введите номер карты:", "ton": "💎 Введите TON-кошелёк:", "usdt": "🪙 Введите USDT (TRC20):", "stars": "⭐ Введите Stars (юзернейм):", "btc": "🟠 Введите BTC:"}
    state_map = {"card": ReqStates.add_card, "ton": ReqStates.add_ton, "usdt": ReqStates.add_usdt, "stars": ReqStates.add_stars, "btc": ReqStates.add_btc}
    await send_menu_with_logo(callback, text_map[typ], get_back_menu())
    await state.set_state(state_map[typ])

@dp.message(ReqStates.add_card)
async def save_card(message: Message, state: FSMContext):
    user_data[message.from_user.id]["card"] = message.text
    await message.answer(f"✅ Сохранено!\nКарта: {message.text}", reply_markup=get_back_menu())
    await state.clear()

@dp.message(ReqStates.add_ton)
async def save_ton(message: Message, state: FSMContext):
    user_data[message.from_user.id]["ton"] = message.text
    await message.answer(f"✅ Сохранено!\nTON: {message.text}", reply_markup=get_back_menu())
    await state.clear()

@dp.message(ReqStates.add_usdt)
async def save_usdt(message: Message, state: FSMContext):
    user_data[message.from_user.id]["usdt"] = message.text
    await message.answer(f"✅ Сохранено!\nUSDT: {message.text}", reply_markup=get_back_menu())
    await state.clear()

@dp.message(ReqStates.add_stars)
async def save_stars(message: Message, state: FSMContext):
    user_data[message.from_user.id]["stars"] = message.text
    await message.answer(f"✅ Сохранено!\nStars: {message.text}", reply_markup=get_back_menu())
    await state.clear()

@dp.message(ReqStates.add_btc)
async def save_btc(message: Message, state: FSMContext):
    user_data[message.from_user.id]["btc"] = message.text
    await message.answer(f"✅ Сохранено!\nBTC: {message.text}", reply_markup=get_back_menu())
    await state.clear()

# ============================================
# ОБМЕН ВАЛЮТ
# ============================================
@dp.callback_query(F.data == "exchange_start")
async def exchange_start(callback: CallbackQuery):
    text = "🔄 Обмен валют\n\nВыберите валюту, с которой будет обмен:"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🇷🇺 RUB", callback_data="ex_rub"), InlineKeyboardButton(text="🇺🇦 UAH", callback_data="ex_uah")],
            [InlineKeyboardButton(text="🇰🇿 KZT", callback_data="ex_kzt"), InlineKeyboardButton(text="🇧🇾 BYN", callback_data="ex_byn")],
            [InlineKeyboardButton(text="⭐ STARS", callback_data="ex_stars")],
            [InlineKeyboardButton(text="🪙 USDT", callback_data="ex_usdt")],
            [InlineKeyboardButton(text="🟠 BTC", callback_data="ex_btc")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="balance")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

@dp.callback_query(F.data.startswith("ex_"))
async def exchange_select(callback: CallbackQuery):
    cur = callback.data.replace("ex_", "").upper()
    text = (
        f"⚠️ Недостаточно средств\n\n"
        f"💵 Доступно: 0.000000 {cur}\n\n"
        f"💰 Пополните баланс, чтобы начать обмен."
    )
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Пополнить", callback_data="topup")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="exchange_start")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)

# ============================================
# МОИ СДЕЛКИ
# ============================================
@dp.callback_query(F.data == "my_deals")
async def my_deals_menu(callback: CallbackQuery):
    user_id = callback.from_user.id
    my_list = []
    for code, deal in deals.items():
        if deal["seller_id"] == user_id or deal.get("buyer_id") == user_id:
            status_emoji = "🟡" if deal["status"] == "waiting" else ("🔵" if deal["status"] == "paid" else "🟢" if deal["status"] == "completed" else "🔴")
            my_list.append(f"{status_emoji} #{code} - {deal['amount']} {deal['currency']}")
    
    if not my_list:
        text = "📂 Мои сделки\n\nУ вас пока нет сделок."
    else:
        text = f"📂 Мои сделки\n\n" + "\n".join(my_list[-10:])
    
    await send_menu_with_logo(callback, text, get_back_menu())

# ============================================
# СОЗДАНИЕ СДЕЛКИ (БЕЗ ВЫБОРА РОЛИ)
# ============================================
@dp.callback_query(F.data == "create_deal")
async def create_deal_start(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    
    if not has_requisites(user_id):
        error_text = (
            "❌ <b>Сделку нельзя создать!</b>\n\n"
            "Причина: у вас не добавлены реквизиты для получения оплаты.\n\n"
            "➡️ Перейдите в раздел <b>«💳 Реквизиты»</b> и добавьте хотя бы один способ оплаты (Карту, TON, USDT, Stars или BTC).\n\n"
            "После этого вы сможете создавать сделки."
        )
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="💳 Перейти к реквизитам", callback_data="requisites")],
                [InlineKeyboardButton(text="⬅ Назад в меню", callback_data="back_main")]
            ]
        )
        await send_menu_with_logo(callback, error_text, keyboard)
        return

    text = "💰 Выберите валюту для сделки:"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🇷🇺 RUB", callback_data="deal_rub"), InlineKeyboardButton(text="🪙 USDT", callback_data="deal_usdt")],
            [InlineKeyboardButton(text="🟠 BTC", callback_data="deal_btc"), InlineKeyboardButton(text="💎 TON", callback_data="deal_ton")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)
    await state.set_state(DealStates.choose_currency)

@dp.callback_query(F.data.startswith("deal_"))
async def create_deal_currency(callback: CallbackQuery, state: FSMContext):
    currency = callback.data.replace("deal_", "").upper()
    await state.update_data(currency=currency)
    text = "💳 Выберите способ получения оплаты:\n\nКуда вы хотите получить оплату?"
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Карта", callback_data="pay_card"), InlineKeyboardButton(text="⭐ Stars", callback_data="pay_stars")],
            [InlineKeyboardButton(text="🪙 Крипта", callback_data="pay_crypto")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await send_menu_with_logo(callback, text, keyboard)
    await state.set_state(DealStates.choose_paymethod)

@dp.callback_query(F.data.startswith("pay_"))
async def create_deal_paymethod(callback: CallbackQuery, state: FSMContext):
    await state.update_data(pay_method=callback.data)
    text = "💰 Введите сумму сделки:"
    await send_menu_with_logo(callback, text, get_back_menu())
    await state.set_state(DealStates.enter_amount)

@dp.message(DealStates.enter_amount)
async def create_deal_amount(message: Message, state: FSMContext):
    try:
        amount = float(message.text.replace(",", "."))
        if amount <= 0: raise ValueError
        await state.update_data(amount=amount)
        text = "📦 Опишите предмет сделки:\n\nНапример: ссылка на NFT, скриншот или текстовое описание товара."
        await message.answer(text, reply_markup=get_back_menu(), parse_mode="HTML")
        await state.set_state(DealStates.enter_description)
    except:
        await message.answer("❌ Введите корректную сумму.", reply_markup=get_back_menu())

@dp.message(DealStates.enter_description)
async def create_deal_description(message: Message, state: FSMContext):
    data = await state.get_data()
    deal_code = generate_deal_code()
    
    deals[deal_code] = {
        "seller_id": message.from_user.id,
        "buyer_id": None,
        "currency": data.get("currency", "RUB"),
        "amount": data.get("amount", 0),
        "description": message.text,
        "status": "waiting",
        "pay_method": data.get("pay_method", "pay_card"),
        "created_at": datetime.now()
    }

    if message.from_user.id not in user_data:
        user_data[message.from_user.id] = {}
    if "deals_history" not in user_data[message.from_user.id]:
        user_data[message.from_user.id]["deals_history"] = []
    user_data[message.from_user.id]["deals_history"].append(f"#{deal_code} - {data['amount']} {data['currency']}")

    bot_user = await bot.get_me()
    deal_link = f"https://t.me/{bot_user.username}?start=deal_{deal_code}"

    card_text = (
        f"> 🔒 <b>Сделка #{deal_code}</b>\n"
        f"> 📊 Статус: ожидает второго участника\n"
        f"> 🪙 Вы: 👑 Продавец\n\n"
        f"> 🛒 Покупатель: нет\n"
        f"> 🏆 Продавец: {message.from_user.id}\n"
        f"> 🇷🇺 Валюта: {data['currency']}\n"
        f"> 💰 Сумма: {data['amount']}\n"
        f"> 📦 Описание: {message.text}"
    )
    
    full_text = f"{card_text}\n\n🔗 Ссылка для второго участника:\n<code>{deal_link}</code>"
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗑 Отменить сделку", callback_data=f"cancel_deal_{deal_code}")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    
    await message.answer(full_text, reply_markup=keyboard, parse_mode="HTML")
    await state.clear()

# ============================================
# 🔥 ВХОД ПО ССЫЛКЕ (Покупатель)
# ============================================
@dp.message(Command("start"))
async def process_deal_link(message: Message, command: CommandObject):
    # Если это не переход по сделке — вызываем обычный старт
    if not command.args or not command.args.startswith("deal_"):
        await cmd_start(message, command)
        return

    user_id = message.from_user.id
    deal_code = command.args.replace("deal_", "")
    
    if deal_code not in deals:
        await message.answer("❌ Сделка не найдена.")
        return
    
    deal = deals[deal_code]
    if deal["status"] != "waiting":
        await message.answer("❌ Эта сделка уже завершена или неактивна.")
        return
    
    if deal["seller_id"] == user_id:
        await message.answer("❌ Вы не можете купить у самого себя.")
        return

    deal["buyer_id"] = user_id
    deal["status"] = "paid"
    
    # Уведомление продавцу
    await bot.send_message(
        deal["seller_id"],
        f"🔔 <b>К вашей сделке присоединились!</b>\n\n"
        f"🔒 Сделка #{deal_code}\n"
        f"📊 Статус: участники собраны\n"
        f"🛒 Покупатель: {user_id}\n"
        f"🔥 Продавец: {deal['seller_id']}\n"
        f"💰 Сумма: {deal['amount']} {deal['currency']}"
    )

    # Карточка для покупателя (второй участник)
    buyer_text = (
        f"> 🔒 <b>Вы вошли в сделку #{deal_code}</b>\n"
        f"> 📊 Статус: участники собраны\n"
        f"> 🪙 Вы: 🛒 Покупатель\n\n"
        f"> 🛒 Покупатель: {user_id}\n"
        f"> 🔥 Продавец: {deal['seller_id']}\n"
        f"> 🇷🇺 Валюта: {deal['currency']}\n"
        f"> 💰 Сумма: {deal['amount']}\n"
        f"> 📦 Описание: {deal['description']}\n\n"
        f"⬇️ <b>Нажмите кнопку «Оплатить», чтобы завершить сделку.</b>"
    )
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Оплатить", callback_data=f"paynow_{deal_code}")],
            [InlineKeyboardButton(text="🗑 Отменить сделку", callback_data=f"cancel_deal_{deal_code}")],
            [InlineKeyboardButton(text="⬅ Назад", callback_data="back_main")]
        ]
    )
    await message.answer(buyer_text, reply_markup=keyboard, parse_mode="HTML")
    return

# ============================================
# 🔥 ОБРАБОТЧИК ОПЛАТЫ (Только админ)
# ============================================
@dp.callback_query(F.data.startswith("paynow_"))
async def process_payment(callback: CallbackQuery):
    deal_code = callback.data.replace("paynow_", "")
    deal = deals.get(deal_code)
    
    if not deal:
        await callback.answer("❌ Ошибка: сделка не найдена.", show_alert=True)
        return

    # 🚫 ЕСЛИ НАЖАЛ НЕ АДМИН - БЛОКИРУЕМ
    if not is_admin(callback.from_user.id):
        await callback.answer(
            "❌ Недостаточно средств на балансе для оплаты этой сделки.\n\n"
            "Пожалуйста, пополните баланс или свяжитесь с поддержкой.",
            show_alert=True
        )
        return

    # Если нажал админ - продолжаем
    if deal["status"] != "paid":
        await callback.answer("❌ Ошибка: сделка недоступна.", show_alert=True)
        return

    # Меняем статус
    deal["status"] = "completed"
    
    seller_id = deal["seller_id"]
    buyer_id = deal["buyer_id"]

    if seller_id in user_data:
        user_data[seller_id]["deals"] += 1
        user_data[seller_id]["rating"] += 1
    if buyer_id in user_data:
        user_data[buyer_id]["deals"] += 1

    # Сообщение продавцу
    await bot.send_message(
        seller_id,
        f"⭐ <b>Статус сделки: покупатель успешно оплатил</b>\n\n"
        f"🎁 <b>Товар оплачен!</b>\n\n"
        f"📦 <b>Передайте подарок на аккаунт саппорта:</b>\n"
        f"👉 <b>@Binansesupport</b>\n\n"
        f"⚠️ <i>Не передавайте товар покупателю напрямую! Все передачи осуществляются через саппорт.</i>"
    )

    # Сообщение покупателю (завершение)
    try:
        await callback.message.edit_text(
            text=f"✅ <b>Сделка #{deal_code} завершена!</b>\n\n"
                 f"🎉 Спасибо за использование!\n\n"
                 f"🆘 Если возникли вопросы: @Binansesupport",
            reply_markup=get_back_menu(),
            parse_mode="HTML"
        )
    except:
        await callback.message.delete()
        await callback.message.answer(
            text=f"✅ <b>Сделка #{deal_code} завершена!</b>\n\n"
                 f"🎉 Спасибо за использование!\n\n"
                 f"🆘 Если возникли вопросы: @Binansesupport",
            reply_markup=get_back_menu(),
            parse_mode="HTML"
        )
    await callback.answer("Сделка завершена!")

@dp.callback_query(F.data.startswith("cancel_deal_"))
async def cancel_deal(callback: CallbackQuery):
    deal_code = callback.data.replace("cancel_deal_", "")
    deal = deals.get(deal_code)
    
    if not deal or deal["status"] == "completed":
        await callback.answer("❌ Сделка уже завершена.", show_alert=True)
        return

    deal["status"] = "cancelled"
    await callback.message.edit_text(text=f"❌ Сделка #{deal_code} отменена.", reply_markup=get_back_menu(), parse_mode="HTML")
    
    if deal["buyer_id"]:
        await bot.send_message(deal["buyer_id"], f"❌ Сделка #{deal_code} была отменена.")
    await callback.answer()

# ============================================
# 👑 ДИНАМИЧЕСКИЕ АДМИН-КОМАНДЫ (ВКЛЮЧАЯ /sms)
# ============================================
@dp.message(Command("add_admin"))
async def add_admin(message: Message, command: CommandObject):
    if message.from_user.id not in MAIN_ADMINS:
        return
    
    args = command.args
    if not args:
        await message.answer("❌ Используйте: /add_admin [ID_пользователя]")
        return
    
    try:
        new_admin_id = int(args.split()[0])
        if new_admin_id not in user_data:
            user_data[new_admin_id] = {"is_bot_admin": False}
        
        user_data[new_admin_id]["is_bot_admin"] = True
        await message.answer(f"✅ Пользователь с ID {new_admin_id} теперь может нажимать кнопку Оплатить и использовать /buy.")
    except:
        await message.answer("❌ Ошибка. Введите корректный ID.")

@dp.message(Command("remove_admin"))
async def remove_admin(message: Message, command: CommandObject):
    if message.from_user.id not in MAIN_ADMINS:
        return
    
    args = command.args
    if not args:
        await message.answer("❌ Используйте: /remove_admin [ID_пользователя]")
        return
    
    try:
        admin_id = int(args.split()[0])
        if admin_id in MAIN_ADMINS:
            await message.answer("⚠️ Вы не можете удалить самого себя или супер-админа.")
            return
        
        if admin_id in user_data:
            user_data[admin_id]["is_bot_admin"] = False
            await message.answer(f"✅ Пользователь с ID {admin_id} больше не является админом.")
        else:
            await message.answer("❌ Этот пользователь не найден в базе.")
    except:
        await message.answer("❌ Ошибка. Введите корректный ID.")

@dp.message(Command("list_admins"))
async def list_admins(message: Message):
    if message.from_user.id not in MAIN_ADMINS:
        return
    
    admins = []
    for uid, data in user_data.items():
        if data.get("is_bot_admin", False):
            admins.append(str(uid))
    
    if not admins:
        await message.answer("📋 Список добавленных админов пуст.")
    else:
        await message.answer(f"📋 <b>Список добавленных админов:</b>\n\n" + "\n".join(admins), parse_mode="HTML")

@dp.message(Command("sms"))
async def sms_to_user(message: Message, command: CommandObject):
    # Только админы могут пользоваться этой командой
    if not is_admin(message.from_user.id):
        return
    
    args = command.args
    if not args:
        await message.answer("❌ Используйте: /sms [ID_пользователя] [текст сообщения]")
        return
    
    parts = args.split(maxsplit=1)
    if len(parts) != 2:
        await message.answer("❌ Неверный формат. Используйте: /sms [ID_пользователя] [текст сообщения]")
        return
    
    target_id_str, text = parts
    if not target_id_str.isdigit():
        await message.answer("❌ ID пользователя должен быть числом.")
        return
    
    target_id = int(target_id_str)
    
    try:
        await bot.send_message(
            target_id,
            f"📨 <b>Сообщение от поддержки:</b>\n\n{text}",
            parse_mode="HTML"
        )
        await message.answer(f"✅ Сообщение успешно отправлено пользователю {target_id}.")
    except Exception:
        await message.answer(f"❌ Не удалось отправить сообщение пользователю {target_id}. Возможно, он не начинал диалог с ботом или ID неверный.")

# ============================================
# АДМИН ПАНЕЛЬ
# ============================================
@dp.message(Command("admin"))
async def admin_panel_command(message: Message):
    if message.from_user.id not in MAIN_ADMINS:
        return
    text = "🔐 <b>Админ-панель</b>\n\nВыберите действие:"
    await send_menu_with_logo(message, text, get_admin_panel())

@dp.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if callback.from_user.id not in MAIN_ADMINS: return
    text = (
        f"📊 <b>Статистика бота:</b>\n\n"
        f"👥 Всего пользователей: {len(user_data)}\n"
        f"🔒 Всего сделок: {len(deals)}\n"
        f"⭐ Твой рейтинг: {user_data.get(callback.from_user.id, {}).get('rating', 0)} ★\n"
        f"✅ Твои сделки: {user_data.get(callback.from_user.id, {}).get('deals', 0)}"
    )
    await send_menu_with_logo(callback, text, get_admin_panel())

@dp.callback_query(F.data == "admin_add_deals")
async def admin_add_deals(callback: CallbackQuery):
    if callback.from_user.id not in MAIN_ADMINS: return
    uid = callback.from_user.id
    if uid not in user_data: user_data[uid] = {"deals": 0}
    user_data[uid]["deals"] += 5
    await callback.answer(f"✅ Прибавлено 5 сделок! Теперь у вас: {user_data[uid]['deals']}", show_alert=True)

@dp.callback_query(F.data == "admin_add_ret")
async def admin_add_ret(callback: CallbackQuery):
    if callback.from_user.id not in MAIN_ADMINS: return
    uid = callback.from_user.id
    if uid not in user_data: user_data[uid] = {"rating": 0}
    user_data[uid]["rating"] += 1
    await callback.answer(f"✅ Прибавлен 1 рейтинг! Теперь у вас: {user_data[uid]['rating']} ★", show_alert=True)

@dp.callback_query(F.data == "admin_mail")
async def admin_mail_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in MAIN_ADMINS: return
    text = "📢 <b>Рассылка</b>\n\nВведите текст для рассылки всем пользователям:"
    await send_menu_with_logo(callback, text, get_back_menu())
    await state.set_state(AdminStates.waiting_for_mail_text)

@dp.message(AdminStates.waiting_for_mail_text)
async def admin_mail_send(message: Message, state: FSMContext):
    if message.from_user.id not in MAIN_ADMINS: return
    text = message.text
    count = 0
    for uid in user_data.keys():
        try:
            await bot.send_message(uid, f"📢 <b>Рассылка от администратора:</b>\n\n{text}", parse_mode="HTML")
            count += 1
            await asyncio.sleep(0.1)
        except:
            pass
    await message.answer(f"✅ Рассылка завершена!\n📨 Получили сообщение: {count} пользователей.", reply_markup=get_admin_panel())
    await state.clear()

# ============================================
# ТЕКСТОВЫЕ АДМИН-КОМАНДЫ
# ============================================
@dp.message(Command("set_deals"))
async def set_deals(message: Message, command: CommandObject):
    if message.from_user.id not in MAIN_ADMINS: return
    args = command.args
    if not args:
        await message.answer("Используйте: /set_deals число")
        return
    try:
        add = int(args)
        uid = message.from_user.id
        if uid not in user_data: user_data[uid] = {"deals": 0}
        user_data[uid]["deals"] += add
        await message.answer(f"✅ Прибавлено {add} сделок. Теперь: {user_data[uid]['deals']}")
    except:
        await message.answer("❌ Ошибка.")

@dp.message(Command("set_ret"))
async def set_ret(message: Message, command: CommandObject):
    if message.from_user.id not in MAIN_ADMINS: return
    args = command.args
    if not args:
        await message.answer("Используйте: /set_ret число")
        return
    try:
        add = float(args.replace(",", "."))
        uid = message.from_user.id
        if uid not in user_data: user_data[uid] = {"rating": 0}
        user_data[uid]["rating"] += add
        await message.answer(f"✅ Прибавлено {add} звёзд. Теперь: {user_data[uid]['rating']}")
    except:
        await message.answer("❌ Ошибка.")

# ============================================
# БЛОКИРОВКА ТЕКСТА
# ============================================
@dp.message(F.text)
async def block_communication(message: Message):
    if message.from_user.id not in MAIN_ADMINS and not user_data.get(message.from_user.id, {}).get("is_bot_admin", False):
        return

# ============================================
# ЗАПУСК
# ============================================
async def set_commands():
    await bot.delete_my_commands(scope=BotCommandScopeDefault())
    await bot.set_my_commands([BotCommand(command="start", description="Главное меню")], scope=BotCommandScopeDefault())
    await bot.set_my_commands([
        BotCommand(command="start", description="Главное меню"),
        BotCommand(command="admin", description="Супер-админ панель"),
        BotCommand(command="set_deals", description="Накрутка сделок"),
        BotCommand(command="set_ret", description="Накрутка рейтинга"),
        BotCommand(command="add_admin", description="Добавить админа"),
        BotCommand(command="remove_admin", description="Удалить админа"),
        BotCommand(command="list_admins", description="Список админов"),
        BotCommand(command="sms", description="Отправить сообщение пользователю"),
    ], scope=BotCommandScopeChat(chat_id=893809510))

async def main():
    print("🚀 Бот запущен!")
    await set_commands()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())