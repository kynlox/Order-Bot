import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import BOT_TOKEN
from database import init_db
from handlers import order, start

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def on_startup(bot: Bot) -> None:
    await init_db()
    logger.info("БД инициализирована, бот запущен")


async def main() -> None:
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не задан. Скопируй .env.example → .env и впиши токен.")
        return

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.startup.register(on_startup)
    dp.include_router(order.router)
    dp.include_router(start.router)

    @dp.callback_query()
    async def unmatched_callback(callback: CallbackQuery) -> None:
        await callback.answer()

    @dp.message()
    async def fallback(message: Message, state: FSMContext) -> None:
        if await state.get_state() is not None:
            return
        await message.answer("Нажми /start, чтобы начать 🙂")

    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
