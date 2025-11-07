import telebot
import csv
import datetime
import schedule
import time
import threading
import logging
from requests.exceptions import ReadTimeout, ConnectionError

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(message)s'
)
logger = logging.getLogger(__name__)

BOT_TOKEN = "8515943297:AAHkgfRMy7uj2tQAu99HGu68nNQIMo7dNBs"
CHAT_ID = "3028919192"
DAILY_CHECK_TIME = "09:00"
COLLEAGUES_FILE = "colleagues_birthdays.csv"

bot = telebot.TeleBot(BOT_TOKEN)

def load_colleagues():
    """Загружает данные о коллегах из CSV файла"""
    colleagues = []
    try:
        with open(COLLEAGUES_FILE, encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get('Имя', '').strip()
                birthday = row.get('День рождения', '').strip()
                if name and birthday:
                    parts = birthday.split('.')
                    if len(parts) >= 2:
                        birthday = parts[0] + '.' + parts[1]
                    colleagues.append({'name': name, 'birthday': birthday})
        logger.info("✓ Loaded %d colleagues", len(colleagues))
    except FileNotFoundError:
        logger.error("✗ File not found: %s", COLLEAGUES_FILE)
    except Exception as e:
        logger.error("✗ Error: %s", str(e))
    return colleagues

def get_today_bd():
    """Возвращает список именинников на сегодня"""
    today = datetime.date.today().strftime("%d.%m")
    result = [c['name'] for c in load_colleagues() if c['birthday'] == today]
    return result

def notify_birthdays():
    """Отправляет уведомление о днях рождения"""
    try:
        bd_list = get_today_bd()
        if bd_list:
            text = "🎉 Birthdays today: " + ", ".join(bd_list)
            bot.send_message(CHAT_ID, text, timeout=10)
            logger.info("✓ Notification sent for: %s", ", ".join(bd_list))
        else:
            logger.info("No birthdays today")
    except Exception as e:
        logger.error("✗ Notification error: %s", str(e))

@bot.message_handler(commands=['start'])
def cmd_start(message):
    try:
        bot.send_message(message.chat.id, "✓ Bot is working!", timeout=10)
    except:
        pass

@bot.message_handler(commands=['today'])
def cmd_today(message):
    try:
        bd = get_today_bd()
        text = "Today: " + ", ".join(bd) if bd else "No birthdays today"
        bot.send_message(message.chat.id, text, timeout=10)
    except:
        pass

@bot.message_handler(commands=['help'])
def cmd_help(message):
    try:
        text = "Commands:\n/start - check bot\n/today - birthdays\n/help - this help"
        bot.send_message(message.chat.id, text, timeout=10)
    except:
        pass

def scheduler():
    """Планировщик задач"""
    schedule.every().day.at(DAILY_CHECK_TIME).do(notify_birthdays)
    logger.info("✓ Scheduler: check at %s daily", DAILY_CHECK_TIME)
    while True:
        try:
            schedule.run_pending()
        except Exception as e:
            logger.error("✗ Scheduler error: %s", str(e))
        time.sleep(60)

def bot_polling():
    """Polling с автоматическим переподключением"""
    retry_delay = 5
    max_retry_delay = 60

    while True:
        try:
            logger.info("✓ Starting bot polling...")
            bot.polling(
                none_stop=True, 
                timeout=20,
                long_polling_timeout=20,
                skip_pending=True
            )
        except ReadTimeout:
            logger.warning("⚠ Timeout, reconnecting in %ds...", retry_delay)
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, max_retry_delay)
        except ConnectionError:
            logger.warning("⚠ Connection lost, reconnecting in %ds...", retry_delay)
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, max_retry_delay)
        except Exception as e:
            logger.error("✗ Polling error: %s, reconnecting...", str(e))
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, max_retry_delay)
        else:
            retry_delay = 5

print("=" * 50)
print("BIRTHDAY BOT STARTING")
print("=" * 50)

colleagues = load_colleagues()
if not colleagues:
    print("⚠ WARNING: No colleagues loaded!")
    print("Please check colleagues_birthdays.csv file")
else:
    print(f"✓ Loaded {len(colleagues)} colleagues")

threading.Thread(target=scheduler, daemon=True).start()
threading.Thread(target=bot_polling, daemon=True).start()

print("✓ Bot is running")
print("Press Ctrl+C to stop")
print("=" * 50)

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("\nBot stopped")
