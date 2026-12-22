
import os
import logging
import httpx

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")
API = "https://api.alquran.cloud/v1"
CACHE = {}


async def get_surah(number):
    if number not in CACHE:
        url = f"{API}/surah/{number}/editions/quran-uthmani,uz.sodik,ar.alafasy"

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url)
            response.raise_for_status()
            result = response.json()

        if result.get("code") != 200:
            raise ValueError("Qur'on ma'lumotini olishda xato.")

        CACHE[number] = result["data"]

    return CACHE[number]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[
        InlineKeyboardButton("📖 Barcha suralar", callback_data="list_1")
    ]]

    await update.message.reply_text(
        "Assalomu alaykum! 🤲\n"
        "Qur'on yodlash botiga xush kelibsiz!\n\n"
        "Barcha 114 ta surani tanlashingiz mumkin.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_list(query, page):
    start_num = (page - 1) * 10 + 1
    end_num = min(start_num + 9, 114)

    keyboard = []

    for number in range(start_num, end_num + 1):
        keyboard.append([
            InlineKeyboardButton(
                f"📖 {number}-sura",
                callback_data=f"sura_{number}"
            )
        ])

    nav = []

    if page > 1:
        nav.append(InlineKeyboardButton(
            "⬅️ Oldingi", callback_data=f"list_{page-1}"
        ))

    if end_num < 114:
        nav.append(InlineKeyboardButton(
            "Keyingi ➡️", callback_data=f"list_{page+1}"
        ))

    if nav:
        keyboard.append(nav)

    await query.edit_message_text(
        f"Qur'on suralari ({start_num}–{end_num}):",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def show_ayah(query, context):
    number = context.user_data["surah"]
    index = context.user_data["ayah"]

    data = await get_surah(number)

    arabic = data[0]
    uzbek = data[1]
    audio = data[2]

    verses = arabic["ayahs"]

    if index >= len(verses):
        await query.edit_message_text(
            "🎉 Barakalla! Sura tugadi!",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "📖 Suralar", callback_data="list_1"
                )
            ]])
        )
        return

    ayah = verses[index]
    translation = uzbek["ayahs"][index]

    keyboard = [
        [
            InlineKeyboardButton("🔁 Takrorlash", callback_data="repeat"),
            InlineKeyboardButton("➡️ Keyingi", callback_data="next")
        ],
        [
            InlineKeyboardButton(
                "🎧 Shu oyatni tinglash",
                callback_data="audio_ayah"
            )
        ],
        [
            InlineKeyboardButton(
                "🔊 Butun surani tinglash",
                callback_data="audio_surah"
            )
        ],
        [
            InlineKeyboardButton("📖 Suralar", callback_data="list_1")
        ]
    ]

    await query.edit_message_text(
        f"📖 {arabic['name']}\n"
        f"Oyat: {index + 1}/{len(verses)}\n\n"
        f"{ayah['text']}\n\n"
        f"🇺🇿 {translation['text']}",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    try:
        if query.data.startswith("list_"):
            page = int(query.data.split("_")[1])
            await show_list(query, page)
            return

        if query.data.startswith("sura_"):
            number = int(query.data.split("_")[1])
            context.user_data["surah"] = number
            context.user_data["ayah"] = 0
            await show_ayah(query, context)
            return

        if query.data == "next":
            context.user_data["ayah"] += 1
            await show_ayah(query, context)
            return

        if query.data == "repeat":
            await show_ayah(query, context)
            return

        if query.data == "audio_ayah":
            number = context.user_data["surah"]
            index = context.user_data["ayah"]

            data = await get_surah(number)
            audio_url = data[2]["ayahs"][index]["audio"]

            await context.bot.send_audio(
                chat_id=query.message.chat_id,
                audio=audio_url,
                title=f"{number}-sura, {index + 1}-oyat",
                performer="Mishary Rashid Alafasy"
            )
            return

        if query.data == "audio_surah":
            number = context.user_data["surah"]

            data = await get_surah(number)
            surah_name = data[0]["name"]

            audio_url = (
                "https://cdn.islamic.network/quran/audio-surah/"
                f"128/ar.alafasy/{number}.mp3"
            )

            await context.bot.send_audio(
                chat_id=query.message.chat_id,
                audio=audio_url,
                title=f"{surah_name} - butun sura",
                performer="Mishary Rashid Alafasy"
            )
            return

    except Exception:
        logging.exception("Xatolik yuz berdi")
        await query.message.reply_text(
            "Audio yoki ma'lumotni yuborishda xatolik yuz berdi. "
            "Iltimos, qayta urinib ko'ring."
        )


def main():
    if not TOKEN:
        raise ValueError("Bot tokeni topilmadi!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    logging.info("Qur'on yodlash boti ishga tushmoqda...")
    app.run_polling()


if __name__ == "__main__":
    main()
