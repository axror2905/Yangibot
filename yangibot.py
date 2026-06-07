import random
import time
import pandas as pd
import sqlite3
import asyncio

from aiogram.types import BotCommand
from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
    PollAnswer
)
from aiogram.filters import Command
from aiogram.exceptions import TelegramNetworkError

from PIL import Image, ImageDraw, ImageFont
quiz_timers = {}
# ===== TOKEN =====
TOKEN = "8709670598:AAEvHmNJJiD9Ayb9LGRPEMKD4Kpl9Kn3-mI"
bot = Bot(TOKEN)
dp = Dispatcher()
# ===== DATABASE =====
conn = sqlite3.connect("stats.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS results (
    user_id INTEGER,
    name TEXT,
    fan TEXT,
    score INTEGER,
    time INTEGER
)
""")

conn.commit()

# ===== KANAL =====
CHANNEL = "@premyera_k1nolar_01"

# ===== ADMIN =====
ADMINS = [
    6149468647,
    6260675024,
    8227211719
]
users = set()

QUIZ_TIME = 20

ALLOWED_GROUPS = [
    -1003795506033,
    -1002410393697,
    -5081695408,
    -1003778442721,
    -1003831162993,
    -1003855206274,
    -1001959866427,
    -1002451422240,
    -1003676240725,
]

# ===== EXCEL =====
def load_tests_from_excel(file):
    import pandas as pd

    df = pd.read_excel(file)

    fans = {}
    current_fan = None  # 🔥 oxirgi fan eslab qoladi
    for _, row in df.iterrows():
        try:
            fan = str(row.iloc[0]).strip()

            # agar fan bo‘sh bo‘lsa → oldingi fan ishlatiladi
            if fan != "nan":
                current_fan = fan

            if not current_fan:
                continue

            savol = str(row.iloc[1]).strip()
            togri = str(row.iloc[2]).strip()
            not1 = str(row.iloc[3]).strip()
            not2 = str(row.iloc[4]).strip()
            not3 = str(row.iloc[5]).strip()

            if savol == "nan":
                continue

            if current_fan not in fans:
                fans[current_fan] = []

            fans[current_fan].append({
                "q": savol,
                "options": [togri, not1, not2, not3],
                "correct": 0
            })

        except Exception as e:
            print("Qator xato:", e)

    return fans

# ===== FANS =====
import os

FANS = {}

files = [
    "PEDAGOGIK MAHORAT-100TA TEST!!!.xlsx"
]

for file in files:
    try:
        data = load_tests_from_excel(file)
        FANS.update(data)
    except Exception as e:
        print(f"{file} xato:", e)

# 👇 QO‘SHASIZ
print("FANS:", FANS)
print("FANLAR:", list(FANS.keys()))
# ===== GLOBAL =====
quiz_state = {}
results = {}
participants = {}
usernames = {}

poll_to_chat = {}
correct_answers = {}
quiz_tasks = {}
ALLOWED_USERS = set()

# ===== OBUNA TEKSHIRISH =====
async def check_sub(user_id):
    return True

def get_sub_keyboard():
    return None

# ===== GURUH TEKSHIRISH =====
ALLOWED_GROUPS = [
    -1003831162993,
    -1003795506033,
    -1002410393697,
    -1001959866427,
    -5081695408,
    -1003778442721,
    -1003855206274,
    -1002451422240,
    -1003676240725,
]

async def is_user_allowed(user_id):
    for group_id in ALLOWED_GROUPS:
        try:
            member = await bot.get_chat_member(group_id, user_id)

            status = str(member.status)  # 🔥 MUHIM

            print("CHECK:", user_id, group_id, status)

            if status in ["member", "administrator", "creator", "restricted"]:
                return True

        except:
            continue

    return False
# ===== RASM =====
def create_certificate(name, score, total, fan):
    img = Image.open("certificate.png")
    draw = ImageDraw.Draw(img)

    # 🔤 FONT
    font_name = ImageFont.truetype("Roboto-Bold.ttf", 50)
    font_small = ImageFont.truetype("Roboto-Regular.ttf", 50)
    font_score = ImageFont.truetype("Roboto-Bold.ttf", 30)

    w, h = img.size

    # 👤 ISM (MARKAZ)
    bbox = draw.textbbox((0, 0), name, font=font_name)
    text_width = bbox[2] - bbox[0]
    draw.text(((w - text_width)//2, 200), name, fill=(212,175,55), font=font_name)

    # 📊 BALL
    draw.text((55, 410), f"{score} / {total}", fill="black", font=font_score)

    # 📚 FAN
    draw.text((55, 520), fan, fill="black", font=font_small)

    # 🔥 FAYL NOMI (ENG MUHIM)
    safe_name = name.replace(" ", "_")
    file_name = f"cert_{safe_name}.png"

    img.save(file_name)

    return file_name

# ===== YUBORISH =====
async def send_certificate(user_id, name, score, total, fan):
    cert = create_certificate(name, score, total, fan)

    await bot.send_photo(
        user_id,
        photo=FSInputFile(cert),
        caption="🎓 Sizning sertifikatingiz!"
    )
# ===== START =====
@dp.message(Command("start"))
async def start_test(message: Message):

    chat_id = message.chat.id
    user_id = message.from_user.id
    user = message.from_user
    chat_type = message.chat.type

    # ===== GROUP TEKSHIRISH =====
    if chat_type in ["group", "supergroup"]:

        # 🔥 admin bo‘lsa hamma joyda ishlaydi
        if user_id in ADMINS:
            pass

        # 🔒 oddiy userlarga faqat ruxsat berilgan guruh
        elif chat_id not in ALLOWED_GROUPS:
            await message.answer(
                "❌ Bu guruhda bot ishlamaydi!\n\n"
                "Adminga yozing: @AXROR_2905"
            )
            return

    # ===== PRIVATE TEKSHIRISH =====
    if chat_type == "private":
        if not await is_user_allowed(user_id):
            await message.answer(
                "❌ Sizga ruxsat yo‘q!\n\n"
                "Botdn foydalanish uchun adminga yozing\n"
                "@AXROR_2905"
            )
            return

    # 🆕 yangi user tekshirish
    if user_id not in users:
        users.add(user_id)

        name = user.first_name
        user_link = f'<a href="tg://user?id={user_id}">{name}</a>'

        text = (
            "🆕 Yangi foydalanuvchi qo‘shildi:\n"
            f"👤 ID: {user_id}\n"
            f"📛 Foydalanuvchi: {user_link}"
        )

        for admin in ADMINS:
            try:
                await bot.send_message(
                    admin,
                    text,
                    parse_mode="HTML"
                )

            except Exception as e:
                print("ADMIN XATO:", admin, e)

    # test blok
    state = quiz_state.get(chat_id)

    if state and state.get("running"):
        await message.answer("⚠️ Test davom etyapti!")
        return


    # 🔥 fanlar chiqarish (ICHIDA!)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📚 Pedagogik mahorat",
                    callback_data="fan|Pedagogik mahorat"
                )
            ]
        ]
    )
    await message.answer(
    "╔═══❖ •ೋ° 📚 °ೋ• ❖═══╗\n"
    "      🎓 TEST BOTIGA XUSH KELIBSIZ\n"
    "╚═══❖ •ೋ° 🌟 °ೋ• ❖═══╝\n\n"

    "🤖 BOT HAQIDA\n"
    "Ushbu bot orqali turli fanlardan quiz test ishlashingiz mumkin.\n\n"

    "📖 QANDAY ISHLATILADI?\n"
    "1️⃣ /start bosing\n"
    "2️⃣ Fan tanlang\n"
    "3️⃣ Test ishlang\n"
    "4️⃣ Natijani ko‘ring\n\n"

    "⚠️ QOIDALAR\n"
    "• Admin aytgan guruhlardan chiqib ketmang\n"
    "• Guruhdan chiqib ketgan foydalanuvchilarga bot ishlamaydi\n"
    "• Test ishlash vaqtida tartibni saqlang\n\n"

    "🎯 SHUNGA O'XSHASH\n"
    "✅ TESTLARNI TAYORLAB BERAMAN\n"
    "✅ ADMIN @AXROR_2905\n"
    "🍀 Hammaga omad tilaymiz!\n\n"

    "📚 Fan tanlang:",

    reply_markup=keyboard
)
# ===== STOP =====
@dp.message(Command("stop"))
async def stop_quiz(message: Message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    chat_type = message.chat.type

    # 🔒 FAQAT GROUPDA ADMIN TEKSHIRILADI
    if chat_type in ["group", "supergroup"]:
        if user_id not in ADMINS:
            await message.answer("❗ Faqat admin to‘xtata oladi")
            return

    state = quiz_state.get(chat_id)

    if not state or not state.get("running"):
        await message.answer("❗ Aktiv test yo‘q")
        return

    state["running"] = False

    task = quiz_tasks.get(chat_id)
    if task:
        task.cancel()
        quiz_tasks.pop(chat_id, None)

    await message.answer("🛑 Test to‘xtatildi")

    await asyncio.sleep(1)
    await show_results(chat_id)


# ===== FAN TANLASH =====
@dp.callback_query(F.data.startswith("fan|"))
async def select_fan(call: CallbackQuery):

    ALLOWED_USERS.add(call.from_user.id)

    chat_id = call.message.chat.id
    user_id = call.from_user.id
    chat_type = call.message.chat.type

    # ===== GROUP TEKSHIRISH =====
    if chat_type in ["group", "supergroup"]:

        # 🔥 admin bo‘lsa hamma joyda ishlaydi
        if user_id in ADMINS:
            pass

        # 🔒 oddiy userlarga cheklov
        elif chat_id not in ALLOWED_GROUPS:
            await call.answer(
                "❌ Bu guruhda ruxsat yo‘q!\n@AXROR_2905",
                show_alert=True
            )
            return

    # ===== PRIVATE TEKSHIRISH =====
    if chat_type == "private":
        if user_id not in ALLOWED_USERS:
            await call.answer("❌ Avval guruhda test ishlang!", show_alert=True)
            return


    await call.answer()

    fan = call.data.split("|")[1]

    state = quiz_state.get(chat_id)
    if state and state.get("running"):
        await call.message.answer("⚠️ Test davom etyapti!")
        return

    # 🔥 IMTIHON (ARALASH 50 TA)

    # 📚 ODDIY FAN
    else:
        questions = random.sample(FANS[fan], len(FANS[fan]))

    quiz_state[chat_id] = {
        "fan": fan,
        "index": 0,
        "questions": questions,
        "running": True
    }

    results[chat_id] = {}
    participants[chat_id] = set()

    await call.message.answer(f"📚 {fan} boshlandi!")

    task = asyncio.create_task(run_quiz(chat_id))
    quiz_tasks[chat_id] = task


# ===== QUIZ =====
async def run_quiz(chat_id):
    try:
        state = quiz_state.get(chat_id)

        if not state or not state.get("running"):
            return

        questions = state["questions"]
        total = len(questions)

        # ===== TEST TUGADI =====
        if state["index"] >= total:
            state["running"] = False
            await show_results(chat_id)
            return

        q = questions[state["index"]]

        # 🔥 uzun savol fix
        question_text = q["q"][:250]

        state["answered"] = False

        options = [o[:100] for o in q["options"]]
        correct_answer = options[q["correct"]]

        random.shuffle(options)
        correct_id = options.index(correct_answer)

        msg = None

        # ===== RETRY =====
        for retry in range(3):

            try:

                # chat type olish
                chat = await bot.get_chat(chat_id)

                # ===== PRIVATE =====
                if chat.type == "private":

                    msg = await bot.send_poll(
                        chat_id,
                        f"📝 Savol {state['index']+1}/{total}\n\n{question_text}",
                        options,
                        type="quiz",
                        correct_option_id=correct_id,
                        is_anonymous=False
                    )

                # ===== GROUP =====
                else:

                    msg = await bot.send_poll(
                        chat_id,
                        f"📝 Savol {state['index']+1}/{total}\n\n{question_text}",
                        options,
                        type="quiz",
                        correct_option_id=correct_id,
                        is_anonymous=False,
                        open_period=QUIZ_TIME
                    )

                break

            except Exception as e:
                print("❌ Xato:", e)
                await asyncio.sleep(1)

        # ===== AGAR YUBORILMASA =====
        if msg is None:

            await bot.send_message(
                chat_id,
                "❗ Xatolik, keyingi savol..."
            )

            state["index"] += 1
            await run_quiz(chat_id)
            return

        # ===== MAPPING =====
        poll_to_chat[msg.poll.id] = chat_id
        correct_answers[msg.poll.id] = correct_id

        # ===== FAQAT GROUP TIMER =====
        if chat.type != "private":

            old = quiz_timers.get(chat_id)

            if old:
                old.cancel()

            task = asyncio.create_task(
                private_poll_timeout(chat_id)
            )

            quiz_timers[chat_id] = task

    except Exception as e:
        print("🔥 RUN_QUIZ XATO:", e)

# ===== JAVOB =====
@dp.poll_answer()
async def handle_poll_answer(poll_answer: PollAnswer):

    poll_id = poll_answer.poll_id
    user_id = poll_answer.user.id

    if not poll_answer.option_ids:
        return

    selected = poll_answer.option_ids[0]

    chat_id = poll_to_chat.get(poll_id)

    if chat_id is None:
        return

    state = quiz_state.get(chat_id)

    if not state or not state["running"]:
        return

    participants.setdefault(chat_id, set()).add(user_id)

    results.setdefault(chat_id, {})
    results[chat_id].setdefault(user_id, 0)

    usernames[user_id] = poll_answer.user.full_name

    if selected == correct_answers[poll_id]:
        results[chat_id][user_id] += 1

    # 👇👇👇 HAMMASI ICHIDA BO‘LADI
    chat = await bot.get_chat(chat_id)


    # 🔥 PRIVATE
    if chat.type == "private":
        state["answered"] = True

        old = quiz_timers.get(chat_id)
        if old:
            old.cancel()

        state["index"] += 1
        await run_quiz(chat_id)

    # 🔥 GROUP
    else:
        pass

# ===== NATIJA =====
async def show_results(chat_id):
    if chat_id not in results or not results[chat_id]:
        await bot.send_message(chat_id, "❗ Natija yo‘q")
        return

    text = "🏆 Natijalar:\n\n"

    sorted_res = sorted(results[chat_id].items(), key=lambda x: x[1], reverse=True)

    for i, (uid, score) in enumerate(sorted_res, 1):
        name = usernames.get(uid, f"user_{uid}")
        text += f"{i}. {name} — {score}\n"

    # 🔥 NATIJA XABARI
    msg = await bot.send_message(chat_id, text)

    # ===== DATABASEGA SAQLASH =====
    import time

    for uid, score in results[chat_id].items():
        try:
            user = await bot.get_chat(uid)
            cursor.execute("""
            INSERT INTO results (user_id, name, fan, score, time)
            VALUES (?, ?, ?, ?, ?)
            """, (
                user.id,
                user.full_name,
                quiz_state[chat_id]["fan"],
                score,
                int(time.time())
            ))

            conn.commit()

        except Exception as e:
            print("Saqlashda xato:", e)

async def private_poll_timeout(chat_id):
    await asyncio.sleep(QUIZ_TIME)

    state = quiz_state.get(chat_id)

    if not state or not state.get("running"):
        return

    # 🔥 agar user javob bergan bo‘lsa — to‘xtaydi
    if state.get("answered"):
        return

    # keyingi savol
    state["index"] += 1
    await run_quiz(chat_id)
    # 🔥 NATIJA BORLIGINI TEKSHIR
    if chat_id not in results or not results[chat_id]:
        return

    # 🔥 ENG MUHIM QISM (SHUNI QO‘SHASIZ)
    sorted_res = sorted(
        results[chat_id].items(),
        key=lambda x: x[1],
        reverse=True
    )

    chat = await bot.get_chat(chat_id)
    fan = state.get("fan", "")
    total = len(state["questions"])

    # 📱 PRIVATE → hammaga sertifikat
    if chat.type == "private":
        for uid, score in sorted_res:
            name = usernames.get(uid, f"user_{uid}")
            await send_certificate(uid, name, score, total, fan)

    # 👥 GROUP → faqat 1-o‘rin
    else:
        uid, score = sorted_res[0]
        name = usernames.get(uid, f"user_{uid}")

        from aiogram.types import FSInputFile
        photo = FSInputFile(create_certificate(name, score, total, fan))

        await bot.send_photo(
            chat_id,
            photo=photo,
            caption=f"🥇 {name}\n📊 {score}/{total}\n📚 {fan}\n🎓 Sertifikat"
        )
# ===== STOP =====
@dp.message(Command("stop"))
async def stop_quiz(message: Message):
    chat_id = message.chat.id

    state = quiz_state.get(chat_id)

    if not state or not state.get("running"):
        await message.answer("❗ Aktiv test yo‘q")
        return

    state["running"] = False

    task = quiz_tasks.get(chat_id)
    if task:
        task.cancel()
        quiz_tasks.pop(chat_id, None)

    await message.answer("🛑 Test to‘xtatildi")

    await asyncio.sleep(1)

    # 🔥 BEVOSITA CHAQIRISH
    await show_results(chat_id)

@dp.message(Command("fan_stat"))
async def fan_stat(message: Message):
    if message.from_user.id not in ADMINS:
        return

    # 🔥 fanlarni olish
    cursor.execute("SELECT fan FROM results")
    all_data = cursor.fetchall()

    if not all_data:
        await message.answer("❗ Natijalar yo‘q")
        return

    fans = list(set([row[0] for row in all_data]))

    text = "📊 FANLAR BO‘YICHA NATIJALAR:\n\n"

    for fan in fans:

        # 👥 nechta odam ishlagan
        cursor.execute("""
        SELECT COUNT(DISTINCT user_id)
        FROM results
        WHERE fan=?
        """, (fan,))
        users_count = cursor.fetchone()[0]

        # 🏆 TOP natijalar
        cursor.execute("""
        SELECT user_id, name, MAX(score)
        FROM results
        WHERE fan=?
        GROUP BY user_id
        ORDER BY MAX(score) DESC
        LIMIT 10
        """, (fan,))

        rows = cursor.fetchall()

        test_count = len(FANS.get(fan, []))

        text += f"📚 {fan}\n"
        text += f"📝 {test_count} ta test bor\n"
        text += f"👥 {users_count} ta odam ishladi\n\n"
        text += "🏆 Natijalar:\n"

        for i, (user_id, name, score) in enumerate(rows, start=1):
            link = f"<a href='tg://user?id={user_id}'>{name}</a>"
            text += f"{i}. {link} — {score}\n"

        text += "\n--------------------\n\n"
        # 🔥 uzun bo‘lsa bo‘lib yuboradi
        if len(text) > 3500:
            await message.answer(text, parse_mode="HTML")
            text = ""

    if text:
        await message.answer(text, parse_mode="HTML")


async def main():
    await bot.set_my_commands([
        BotCommand(command="start", description="🚀 Test boshlash"),
        BotCommand(command="stop", description="🛑 Testni to‘xtatish"),
        BotCommand(command="fan_stat", description="📊 Statistika"),
    ])

    print("🤖 Bot ishga tushdi")
    await dp.start_polling(bot)
# ===== RUN =====
async def main():
    print("🤖 Bot ishga tushdi")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
