import logging
import requests
import pytz
import nest_asyncio
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

# ==== НАСТРОЙКИ ====
TELEGRAM_BOT_TOKEN = '8344701632:AAFgSmc3689B5Y9Gu-eix-0RNaxQhzO0-ck'
CHAT_ID = '625186331'  # Вставь свой chat_id
API_KEY = 'e77f70bee2643bd136e3c50a'

# ==== НАСТРОЙКА ЛОГИРОВАНИЯ ====
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==== ВАЛЮТНЫЕ ПАРЫ ====
CURRENCY_PAIRS = [
    ('CNY', 'RUB'),
    ('JPY', 'RUB'),
    ('KRW', 'RUB'),
    ('EUR', 'RUB'),
    ('USD', 'RUB'),
    ('CNY', 'EUR'),
    ('JPY', 'EUR'),
    ('KRW', 'EUR')
]

# ==== ПОЛУЧЕНИЕ КУРСОВ ====
def get_rate(base: str, target: str):
    url = f'https://v6.exchangerate-api.com/v6/{API_KEY}/latest/{base}'

    try:
        response = requests.get(url)
        data = response.json()
        return data['conversion_rates'].get(target)
    except Exception as e:
        logger.warning(f'Ошибка при получении курса {base}-{target}: {e}')
        return None


def build_currency_message():
    message_lines = []
    today = datetime.now(pytz.timezone('Asia/Vladivostok')).strftime('%Y-%m-%d')
    message_lines.append(f'📅 Курсы валют на {today}:\n')

    for base, target in CURRENCY_PAIRS:
        rate = get_rate(base, target)

        if rate is None:
            line = f'{base}-{target}: данные недоступны'
        else:
            line = f'{base}-{target}: {rate:.4f}'
        message_lines.append(line)

    return "\n".join(message_lines)


# ==== ОБРАБОТЧИКИ ====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("📊 Получить курс сейчас", callback_data='get_rates')]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Привет! Нажми кнопку ниже, чтобы получить актуальные курсы валют.",
        reply_markup=reply_markup
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    message = build_currency_message()
    await query.message.reply_text(message)

async def send_daily_rates(app):
    try:
        message = build_currency_message()
        await app.bot.send_message(chat_id=CHAT_ID, text=message)
    except Exception as e:
        logger.error(f'Ошибка при отправке ежедневного сообщения: {e}')

# ==== ОСНОВНАЯ ФУНКЦИЯ ====
async def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler('start', start))
    app.add_handler(CallbackQueryHandler(button_handler))

    scheduler = AsyncIOScheduler(timezone=pytz.timezone('Asia/Vladivostok'))
    scheduler.add_job(send_daily_rates, trigger='cron', hour=9, minute=0, args=[app])
    scheduler.start()

    logger.info("Бот запущен. Ожидаем команды...")
    await app.run_polling()

# ==== ЗАПУСК ====
if __name__ == '__main__':
    import asyncio
    nest_asyncio.apply()
    loop = asyncio.get_event_loop()
    loop.create_task(main())
    loop.run_forever()
