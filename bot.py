import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")

SURA = {
    "fotiha": {
        "name": "Al-Fotiha",
        "verses": [
            "بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ",
            "الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ",
            "الرَّحْمَٰنِ الرَّحِيمِ",
            "مَالِكِ يَوْمِ الدِّينِ",
            "إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ",
            "اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ",
            "صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ"
        ]
    },
    "ixlos": {
        "name": "Al-Ixlos",
        "verses": [
            "قُلْ هُوَ اللَّهُ أَحَدٌ",
            "اللَّهُ الصَّمَدُ",
            "لَمْ يَلِدْ وَلَمْ يُولَدْ",
            "وَلَمْ يَكُن لَّهُ كُفُوًا أَحَدٌ"
        ]
    },
    "falaq": {
        "name": "Al-Falaq",
        "verses": [
            "قُلْ أَعُوذُ بِرَبِّ الْفَلَقِ",
            "مِن شَرِّ مَا خَلَقَ",
            "وَمِن شَرِّ غَاسِقٍ إِذَا وَقَبَ",
            "وَمِن شَرِّ النَّفَّاثَاتِ فِي الْعُقَدِ",
            "وَمِن شَرِّ حَاسِدٍ إِذَا حَسَدَ"
        ]
    },
    "nos": {
        "name": "An-Nos",
        "verses": [
            "قُلْ أَعُوذُ بِرَبِّ النَّاسِ",
            "مَلِكِ النَّاسِ",
            "إِلَٰهِ النَّاسِ",
            "مِن شَرِّ الْوَسْوَاسِ الْخَنَّاسِ",
            "الَّذِي يُوَسْوِسُ فِي صُدُورِ النَّاسِ",
            "مِنَ الْجِنَّةِ وَالنَّاسِ"
        ]
    }
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("📖 Suralar", callback_data="list")]
    ]

    await update.message.reply_text(
        "Assalomu alaykum! 🤲\n"
        "Qur'on yodlash botiga xush kelibsiz!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "list":
        keyboard = [
            [InlineKeyboardButton(v["name"], callback_data=k)]
            for k, v in SURA.items()
        ]

        await query.edit_message_text(
            "Yodlash uchun surani tanlang:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if query.data in SURA:
        context.user_data["sura"] = query.data
        context.user_data["verse"] = 0
        await show_verse(query, context)

    elif query.data == "next":
        context.user_data["verse"] += 1
        await show_verse(query, context)

    elif query.data == "repeat":
        await show_verse(query, context)


async def show_verse(query, context):
    key = context.user_data["sura"]
    index = context.user_data["verse"]
    verses = SURA[key]["verses"]

    if index >= len(verses):
        await query.edit_message_text(
            "🎉 Barakalla! Sura oyatlarini tugatdingiz!"
        )
        return

    keyboard = [
        [
            InlineKeyboardButton("🔁 Takrorlash", callback_data="repeat"),
            InlineKeyboardButton("➡️ Keyingi oyat", callback_data="next")
        ],
        [
            InlineKeyboardButton("📖 Suralar ro'yxati", callback_data="list")
        ]
    ]

    await query.edit_message_text(
        f"📖 {SURA[key]['name']}\n"
        f"Oyat {index + 1}/{len(verses)}\n\n"
        f"{verses[index]}\n\n"
        "Oyatni takrorlang va keyingisiga o'ting.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN yoki TELEGRAM_BOT_TOKEN topilmadi!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))

    logging.info("Qur'on yodlash boti ishga tushmoqda...")
    print("BOT ISHGA TUSHDI", flush=True)
    app.run_polling()


if __name__ == "__main__":
    main()
