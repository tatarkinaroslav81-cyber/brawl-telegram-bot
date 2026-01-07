import asyncio
import aiohttp
import json
import os
from datetime import date
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor

BOT_TOKEN = os.getenv("BOT_TOKEN")
BRAWL_API_KEY = os.getenv("BRAWL_API_KEY")
PLAYER_TAG = os.getenv("PLAYER_TAG")
OWNER_ID = int(os.getenv("OWNER_ID"))
DATA_FILE = "data.json"
UPDATE_INTERVAL = 60

bot = Bot(BOT_TOKEN)
dp = Dispatcher(bot)

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

async def get_player():
    url = f"https://api.brawlstars.com/v1/players/{PLAYER_TAG}"
    headers = {"Authorization": f"Bearer {BRAWL_API_KEY}"}
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as r:
            return await r.json()

async def auto_update():
    while True:
        data = load_data()
        today = str(date.today())
        player = await get_player()

        trophies = player["trophies"]
        wins = (
            player["3vs3Victories"]
            + player["soloVictories"]
            + player["duoVictories"]
        )

        if today not in data:
            data[today] = {
                "start_trophies": trophies,
                "start_wins": wins,
                "last_trophies": trophies
            }

        last = data[today]["last_trophies"]
        diff = trophies - last

        if diff != 0:
            await bot.send_message(
                OWNER_ID,
                f"🎮 <b>Бой завершён</b>\n"
                f"🏆 Трофеи: <b>{diff:+}</b>\n"
                f"📊 Сейчас: <b>{trophies}</b>",
                parse_mode="HTML"
            )
            data[today]["last_trophies"] = trophies

        save_data(data)
        await asyncio.sleep(UPDATE_INTERVAL)

@dp.message_handler(commands=["stats"])
async def stats(message: types.Message):
    if message.from_user.id != OWNER_ID:
        return

    data = load_data()
    today = str(date.today())
    player = await get_player()

    trophies = player["trophies"]
    wins = (
        player["3vs3Victories"]
        + player["soloVictories"]
        + player["duoVictories"]
    )

    start = data[today]
    trophies_today = trophies - start["start_trophies"]
    wins_today = wins - start["start_wins"]

    battles = abs(trophies_today) // 8 + wins_today
    losses = max(battles - wins_today, 0)

    winrate = round(
        (wins_today / (wins_today + losses) * 100), 1
    ) if wins_today + losses > 0 else 0

    await message.answer(
        f"📊 <b>Статистика за сегодня</b>\n\n"
        f"🏆 Общие трофеи: <b>{trophies}</b>\n"
        f"📈 Кубков за сегодня: <b>{trophies_today:+}</b>\n"
        f"✅ Победы: <b>{wins_today}</b>\n"
        f"❌ Поражения: <b>{losses}</b>\n"
        f"🔥 Winrate: <b>{winrate}%</b>",
        parse_mode="HTML"
    )

async def on_startup(dp):
    asyncio.create_task(auto_update())

if __name__ == "__main__":
    executor.start_polling(dp, on_startup=on_startup)
