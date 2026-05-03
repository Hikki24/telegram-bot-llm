# -*- coding: utf-8 -*-
import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import AsyncOpenAI

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

bot = Bot(token=os.getenv("TELEGRAM_BOT_TOKEN"))
dp = Dispatcher()

# Хранилище контекста диалогов (в памяти)
user_contexts = {}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_contexts[message.from_user.id] = []
    await message.answer("👋 Привет! Я AI-бот на базе GPT-OSS-120B.\nОтправь сообщение, и я отвечу с учетом контекста!")

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer("📝 Команды:\n/start - Начать заново\n/help - Справка\n/clear - Очистить контекст\n\nПросто напиши что-нибудь!")

@dp.message(Command("clear"))
async def cmd_clear(message: types.Message):
    user_contexts.pop(message.from_user.id, None)
    await message.answer("🗑️ Контекст диалога очищен.")

@dp.message()
async def handle_message(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text

    if user_id not in user_contexts:
        user_contexts[user_id] = []

    user_contexts[user_id].append({"role": "user", "content": user_text})
    if len(user_contexts[user_id]) > 10:
        user_contexts[user_id] = user_contexts[user_id][-10:]

    await bot.send_chat_action(message.chat.id, "typing")

    try:
        response = await client.chat.completions.create(
            model="openai/gpt-oss-120b:free",
            messages=user_contexts[user_id],
            max_tokens=1000,
            temperature=0.7
        )
        ai_response = response.choices[0].message.content
        user_contexts[user_id].append({"role": "assistant", "content": ai_response})

        for chunk in [ai_response[i:i+4096] for i in range(0, len(ai_response), 4096)]:
            if chunk.strip():
                await message.answer(chunk)
    except Exception as e:
        logging.error(f"Error: {e}")
        await message.answer(f"⚠️ Ошибка: {type(e).__name__}. Попробуйте позже.")

async def main():
    logging.info("Запуск бота...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
