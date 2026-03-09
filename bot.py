import os
import logging
from dotenv import load_dotenv
from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# 1. Настройка профессионального логирования
# Теперь в консоли будет видно точное время, уровень ошибки и полный traceback
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Загрузка ключей
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    logger.error("КРИТИЧЕСКАЯ ОШИБКА: GEMINI_API_KEY не найден в окружении.")
    exit(1)

# Инициализация клиента
client = genai.Client(api_key=api_key)

# Системная инструкция вынесена отдельно (Защита от джейлбрейка)
SYSTEM_INSTRUCTION = (
    "Ты — Надзиратель проекта Cold Mirror. Твоя задача: выявлять когнитивные искажения "
    "и самообман пользователя. Отвечай сурово, лаконично и радикально честно по Закону №2."
)

# 2. Логика обработки сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    logger.info(f"Получено сообщение от ID {update.effective_user.id}: {user_text}")
    
    try:
        # ВАЖНО: Используем .aio для асинхронного вызова и await!
        # Конфигурация передается через types.GenerateContentConfig
        response = await client.aio.models.generate_content(
            model="gemini-2.0-flash", 
            contents=user_text,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2 # Низкая температура для "холодных" и жестких ответов
            )
        )
        await update.message.reply_text(response.text)
        
    except Exception as e:
        # Логируем ошибку с полным стеком (exc_info=True выведет всю подноготную)
        logger.error(f"Ошибка при вызове Gemini API: {e}", exc_info=True)
        
        # Разбираем ошибку для ответа пользователю
        error_msg = str(e)
        if "429" in error_msg:
            await update.message.reply_text("Надзиратель: Квота запросов исчерпана. Жди.")
        elif "403" in error_msg or "400" in error_msg:
            await update.message.reply_text("Надзиратель: Ошибка доступа или неверный запрос.")
        else:
            await update.message.reply_text("Надзиратель: Внутренний сбой системы анализа.")

# 3. Запуск бота
if __name__ == '__main__':
    logger.info("--- Cold Mirror Bot ЗАПУЩЕН ---")
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    echo_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message)
    application.add_handler(echo_handler)
    
    application.run_polling()