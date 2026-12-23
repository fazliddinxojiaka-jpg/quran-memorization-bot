import os
import logging
import unicodedata
import httpx

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN")
API = "https://api.alquran.cloud/v1"
CACHE = {}

# O'zbekiston musulmonlari idorasi saytida berilgan o'zbekcha talaffuzlar.
# Kalit — sura raqami; har bir element — alohida oyat.
OFFICIAL_TRANSLITERATION = {
    105: [
        "A lam taro kayfa fa’ala Robbuka bias'haabil fiyl.",
        "A lam yaj’al kaydahum fii tazliyl.",
        "Va arsala ’alayhim toyron abaabiyl.",
        "Tarmiyhim bihijaarotim min sijjiyl.",
        "Faja’alahum ka’asfim ma’kul.",
    ],
    106: [
        "Li iylaafi quroysh.",
        "Iylaafihim rihlatash-shitaai vas-soyf.",
        "Falya’buduu Robba haazal bayt.",
        "Allazii at’amahum min ju’iv-va aamanahum min xovf.",
    ],
    107: [
        "A roaytallazii yukazzibu bid-diyn.",
        "Fazaalikallazii yadu’’ul yatiym.",
        "Va laa yaxuzzu ’alaa to’aamil miskiyn.",
        "Favaylul-lil-musolliyn.",
        "Allaziynahum ’an solaatihim saahun.",
        "Allaziyna hum yurooun.",
        "Va yamna’uunal ma’uun.",
    ],
    108: [
        "Innaa a’toynaakal kavsar.",
        "Fasolli lirobbika vanhar.",
        "Inna shaani-aka huval abtar.",
    ],
    109: [
        "Qul yaa ayyuhal kafirun.",
        "Laa ’abudu maa ta’budun.",
        "Va laa antum ’abiduna maa ’abud.",
        "Va laa ana ’abidum maa ’abattum.",
        "Va laa antum ’abiduna maa ’abud.",
        "Lakum diynukum va liya diyn.",
    ],
    110: [
        "Izaa jaa-a-nasrulloohi val-fath.",
        "Va roaytan-nasa yadxuluuna fii-diynillaahi afvaaja.",
        "Fasabbih bihamdi Robbika vastag‘firhu, innahu kaana tavvaaba.",
    ],
    111: [
        "Tabbat yadaa abii lahabiv-va tabb.",
        "Maa ag‘naa ’anhu maaluhu va maa kasab.",
        "Sayaslaa naaron zaata lahab.",
        "Vamroatuhu hammaalatal xatob.",
        "Fii jiydiha hablummim-masad.",
    ],
    112: [
        "Qul huvallohu ahad.",
        "Allohus-somad.",
        "Lam yalid va lam yulad.",
        "Va lam yakullahu kufuvan ahad.",
    ],
    113: [
        "Qul a’uuzu birobbil falaq.",
        "Min sharri maa xolaq.",
        "Va min sharri g‘oosiqin izaa vaqob.",
        "Va min sharrin naffasaati fil ’uqodi.",
        "Va min sharri haasidin izaa hasad.",
    ],
    114: [
        "Qul a’uuzu birrobin-naas.",
        "Malikin-naas.",
        "Ilaahin-naas.",
        "Min sharril-vasvaasil xonnaas.",
        "Allazii yuvasvisu fii suduurin-naas.",
        "Minal jinnati van-naas.",
    ],
}

# Suralarning o'zbekcha nomlari
NAMES = [
    "Fotiha", "Baqara", "Oli Imron", "Niso", "Moida",
    "An'om", "A'rof", "Anfol", "Tavba", "Yunus",
    "Hud", "Yusuf", "Ra'd", "Ibrohim", "Hijr",
    "Nahl", "Isro", "Kahf", "Maryam", "Toha",
    "Anbiyo", "Haj", "Mo'minun", "Nur", "Furqon",
    "Shuaro", "Naml", "Qasas", "Ankabut", "Rum",
    "Luqmon", "Sajda", "Ahzob", "Saba", "Fotir",
    "Yosin", "Soffat", "Sod", "Zumar", "G'ofir",
    "Fussilat", "Shuro", "Zuxruf", "Duxon", "Josiya",
    "Ahqof", "Muhammad", "Fath", "Hujurot", "Qof",
    "Zoriyot", "Tur", "Najm", "Qamar", "Rahmon",
    "Voqea", "Hadid", "Mujodala", "Hashr", "Mumtahana",
    "Saff", "Juma", "Munofiqun", "Tag'obun", "Taloq",
    "Tahrim", "Mulk", "Qalam", "Haqqa", "Ma'orij",
    "Nuh", "Jin", "Muzzammil", "Muddassir", "Qiyomat",
    "Inson", "Mursalot", "Naba", "Noziot", "Abasa",
    "Takvir", "Infitor", "Mutaffifin", "Inshiqoq", "Buruj",
    "Toriq", "A'la", "G'oshiya", "Fajr", "Balad",
    "Shams", "Layl", "Zuho", "Sharh", "Tin",
    "Alaq", "Qadr", "Bayyina", "Zalzala", "Odiyat",
    "Qoria", "Takosur", "Asr", "Humaza", "Fil",
    "Quraysh", "Mo'un", "Kavsar", "Kofirun", "Nasr",
    "Masad", "Ixlos", "Falaq", "Nos"
]


def clean(text):
    text = text.lower().replace("ʻ", "'").replace("’", "'")
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


async def get_surah(number):
    if number not in CACHE:
        async with httpx.AsyncClient(timeout=40) as client:
            response = await client.get(f"{API}/surah/{number}")
            response.raise_for_status()
            data = response.json()

        if data.get("code") != 200:
            raise ValueError("Qur'on ma'lumotini olishda xato.")

        CACHE[number] = data["data"]

    return CACHE[number]


def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Suralar ro'yxati", callback_data="page:0")],
        [InlineKeyboardButton("🔎 Sura nomidan izlash", callback_data="search")]
    ])


def list_keyboard(page=0):
    start = page * 8
    end = min(start + 8, 114)
    rows = []

    for i in range(start, end):
        rows.append([
            InlineKeyboardButton(
                f"{i + 1}. {NAMES[i]}",
                callback_data=f"surah:{i + 1}"
            )
        ])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ Oldingi", callback_data=f"page:{page-1}"))
    if end < 114:
        nav.append(InlineKeyboardButton("Keyingi ➡️", callback_data=f"page:{page+1}"))

    if nav:
        rows.append(nav)

    rows.append([InlineKeyboardButton("🏠 Bosh sahifa", callback_data="home")])
    return InlineKeyboardMarkup(rows)


def short_keyboard(number):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔊 Sura audiosi", callback_data=f"audio:surah:{number}")],
        [InlineKeyboardButton("🔁 Takrorlash", callback_data=f"repeat:surah:{number}")],
        [InlineKeyboardButton("📚 Suralar ro'yxati", callback_data="page:0")]
    ])


def ayah_keyboard(number, index, total):
    rows = [
        [InlineKeyboardButton("🔊 Oyat audiosi", callback_data=f"audio:ayah:{number}:{index}")],
        [InlineKeyboardButton("🔁 Takrorlash", callback_data=f"repeat:ayah:{number}:{index}")]
    ]

    if index + 1 < total:
        rows.append([
            InlineKeyboardButton("Keyingi oyat ➡️", callback_data=f"next:{number}:{index+1}")
        ])

    rows.append([InlineKeyboardButton("📚 Suralar ro'yxati", callback_data="page:0")])
    return InlineKeyboardMarkup(rows)


async def show_surah(message, number, context):
    surah = await get_surah(number)
    ayahs = surah["ayahs"]
    name = NAMES[number - 1]

    if len(ayahs) <= 10:
        lines = [f"📖 {number}-sura: {name}\n"]
        transliteration = OFFICIAL_TRANSLITERATION.get(number)

        if transliteration and len(transliteration) == len(ayahs):
            for index, line in enumerate(transliteration, start=1):
                lines.append(f"{index}. {line}")
            lines.append("\nManba: O‘zbekiston musulmonlari idorasi — muslim.uz")
        else:
            lines.append("Bu suraning o'zbekcha lotin talaffuzi rasmiy manbadan hali tekshirilmagan.")
            lines.append("Hozircha audio orqali tinglashingiz mumkin.")

        lines.append(f"\nJami {len(ayahs)} oyat.")

        await message.reply_text(
            "\n".join(lines),
            reply_markup=short_keyboard(number)
        )
    else:
        context.user_data["current_surah"] = number
        await show_ayah(message, number, 0, context)


async def show_ayah(message, number, index, context):
    surah = await get_surah(number)
    ayahs = surah["ayahs"]
    ayah = ayahs[index]

    context.user_data["current_surah"] = number
    context.user_data["current_index"] = index

    verified = OFFICIAL_TRANSLITERATION.get(number)
    if verified and len(verified) == len(ayahs):
        verse_text = verified[index]
    else:
        verse_text = "Bu oyatning o'zbekcha lotin talaffuzi rasmiy manbadan hali tekshirilmagan.\nAudio orqali tinglashingiz mumkin."

    text = (
        f"📖 {number}-sura: {NAMES[number - 1]}\n"
        f"🔢 {index + 1}/{len(ayahs)}-oyat\n\n"
        f"{verse_text}"
    )

    await message.reply_text(
        text,
        reply_markup=ayah_keyboard(number, index, len(ayahs))
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["searching"] = False
    await update.message.reply_text(
        "Assalomu alaykum! 📖\n"
        "Qur'on yodlash botiga xush kelibsiz.\n\n"
        "Suralarni tanlang yoki nomi orqali izlang.",
        reply_markup=main_keyboard()
    )


async def search_start(query, context):
    context.user_data["searching"] = True
    await query.message.reply_text(
        "🔎 Sura nomini yozing. Masalan: Ixlos"
    )


async def search_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("searching"):
        return

    context.user_data["searching"] = False
    word = clean(update.message.text.strip())

    found = [
        i for i, name in enumerate(NAMES, start=1)
        if word in clean(name)
    ]

    if not found:
        await update.message.reply_text(
            "Bunday sura topilmadi. Nomini qayta tekshirib yozing.",
            reply_markup=main_keyboard()
        )
        return

    rows = []
    for number in found:
        rows.append([
            InlineKeyboardButton(
                f"{number}. {NAMES[number - 1]}",
                callback_data=f"surah:{number}"
            )
        ])

    await update.message.reply_text(
        "Topilgan suralar:",
        reply_markup=InlineKeyboardMarkup(rows)
    )


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    try:
        if data == "home":
            await query.message.reply_text(
                "Bosh sahifa:",
                reply_markup=main_keyboard()
            )

        elif data == "search":
            await search_start(query, context)

        elif data.startswith("page:"):
            page = int(data.split(":")[1])
            await query.message.reply_text(
                "📚 Suralar ro'yxati:",
                reply_markup=list_keyboard(page)
            )

        elif data.startswith("surah:"):
            number = int(data.split(":")[1])
            await show_surah(query.message, number, context)

        elif data.startswith("next:"):
            _, number, index = data.split(":")
            await show_ayah(
                query.message, int(number), int(index), context
            )

        elif data.startswith("audio:surah:"):
            number = int(data.split(":")[2])
            url = (
                "https://cdn.islamic.network/quran/audio-surah/"
                f"128/ar.alafasy/{number}.mp3"
            )
            await query.message.reply_audio(
                audio=url,
                title=f"{NAMES[number - 1]} - Mishary Alafasy"
            )

        elif data.startswith("audio:ayah:") or data.startswith("repeat:ayah:"):
            _, _, number, index = data.split(":")
            number = int(number)
            index = int(index)

            surah = await get_surah(number)
            ayah = surah["ayahs"][index]
            audio_number = ayah["number"]

            url = (
                "https://cdn.islamic.network/quran/audio/"
                f"128/ar.alafasy/{audio_number}.mp3"
            )

            await query.message.reply_audio(
                audio=url,
                title=f"{NAMES[number - 1]} - {index + 1}-oyat"
            )

        elif data.startswith("repeat:surah:"):
            number = int(data.split(":")[2])
            url = (
                "https://cdn.islamic.network/quran/audio-surah/"
                f"128/ar.alafasy/{number}.mp3"
            )
            await query.message.reply_audio(
                audio=url,
                title=f"{NAMES[number - 1]} - Mishary Alafasy"
            )

    except Exception:
        logging.exception("Xatolik yuz berdi")
        await query.message.reply_text(
            "Ma'lumotni olishda xatolik bo'ldi. "
            "Birozdan keyin qayta urinib ko'ring."
        )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN yoki TELEGRAM_BOT_TOKEN topilmadi.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callbacks))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_text))

    print("Bot ishga tushdi!")
    app.run_polling()


if __name__ == "__main__":
    main()
