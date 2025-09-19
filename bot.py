# bot.py
import asyncio
import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage

# --- TOKEN va ADMIN ID ---
TOKEN = "7237181366:AAG1aQ8OzUNxgnTyZnOVdp-4So42rc4ba1s"
ADMIN_ID = 8042233514   # o'zingning Telegram ID'ingni shu yerga yoz

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# --- SQLite bazaga ulanish (thread-safe) ---
conn = sqlite3.connect("database.db", check_same_thread=False)
cursor = conn.cursor()

# --- Jadvallar (zarur ustunlar bilan) ---
cursor.execute("""CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    price INTEGER,
    duration TEXT,
    description TEXT,
    image TEXT
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS teachers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    info TEXT,
    course_id INTEGER,
    image TEXT
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER,
    name TEXT,
    days TEXT,
    time TEXT
)""")

cursor.execute("""CREATE TABLE IF NOT EXISTS registrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fullname TEXT,
    phone TEXT,
    course_id INTEGER,
    group_id INTEGER
)""")

conn.commit()

# --- FSM holatlar ---
class AddCourse(StatesGroup):
    name = State()
    price = State()
    duration = State()
    description = State()
    image = State()

class EditCourse(StatesGroup):
    price = State()
    duration = State()
    description = State()
    image = State()

class AddTeacher(StatesGroup):
    course_id = State()
    name = State()
    info = State()
    image = State()

class AddGroup(StatesGroup):
    course_id = State()
    name = State()
    days = State()
    time = State()

class Registration(StatesGroup):
    course_id = State()
    group_id = State()
    fullname = State()
    phone = State()

# --- /start komandasi ---
@dp.message(Command("start"))
async def start_command(message: Message):
    kb = [
        [types.KeyboardButton(text="📚 Kurslar")],
        [types.KeyboardButton(text="👨‍🏫 Ustozlar")],
        [types.KeyboardButton(text="📝 Ro‘yxatdan o‘tish")],
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
    await message.answer("Assalomu alaykum! 👋\nO‘quv markazi botiga xush kelibsiz!", reply_markup=keyboard)

# ----------------- ADMIN: kurs qo'shish (rasm bilan) -----------------
@dp.message(Command("addcourse"))
async def cmd_addcourse(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return await message.answer("❌ Sizda admin huquqi yo‘q.")
    await message.answer("📌 Kurs nomini kiriting:")
    await state.set_state(AddCourse.name)

@dp.message(AddCourse.name)
async def state_course_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("💰 Kurs narxini kiriting (raqam):")
    await state.set_state(AddCourse.price)

@dp.message(AddCourse.price)
async def state_course_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("⏱️ Kurs davomiyligini kiriting (masalan: 2 oy):")
    await state.set_state(AddCourse.duration)

@dp.message(AddCourse.duration)
async def state_course_duration(message: Message, state: FSMContext):
    await state.update_data(duration=message.text)
    await message.answer("📝 Kurs haqida qisqacha izoh yozing:")
    await state.set_state(AddCourse.description)

@dp.message(AddCourse.description)
async def state_course_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("📸 Kurs rasmi yuboring yoki /skip deb yozing (skip qilsangiz rasm bo‘lmaydi).")
    await state.set_state(AddCourse.image)

# rasm yuborilganda
@dp.message(AddCourse.image, F.photo)
async def state_course_image_photo(message: Message, state: FSMContext):
    img = message.photo[-1].file_id
    data = await state.get_data()
    cursor.execute(
        "INSERT INTO courses (name, price, duration, description, image) VALUES (?, ?, ?, ?, ?)",
        (data["name"], data["price"], data["duration"], data["description"], img)
    )
    conn.commit()
    await message.answer("✅ Kurs muvaffaqiyatli qo‘shildi!")
    await state.clear()

# /skip yozilganda
@dp.message(AddCourse.image, F.text == "/skip")
async def state_course_image_skip(message: Message, state: FSMContext):
    data = await state.get_data()
    cursor.execute(
        "INSERT INTO courses (name, price, duration, description, image) VALUES (?, ?, ?, ?, ?)",
        (data["name"], data["price"], data["duration"], data["description"], None)
    )
    conn.commit()
    await message.answer("✅ Kurs rasmi qo‘shilmasdan saqlandi!")
    await state.clear()

# ----------------- ADMIN: kurslarni ko'rish / delete / edit -----------------
@dp.message(Command("courses"))
async def admin_courses(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    cursor.execute("SELECT id, name, price, duration FROM courses")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Kurslar mavjud emas.")
    text = "📚 Kurslar:\n\n"
    for r in rows:
        text += f"{r[0]}. {r[1]} — {r[2]} so'm — {r[3]}\n"
    text += "\nKursni o‘chirish uchun: /deletecourse <id>\nTahrirlash uchun: /editcourse <id>"
    await message.answer(text)

@dp.message(Command("deletecourse"))
async def cmd_deletecourse(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("Foydalanish: /deletecourse <course_id>")
    cid = int(parts[1])
    cursor.execute("DELETE FROM courses WHERE id=?", (cid,))
    cursor.execute("DELETE FROM groups WHERE course_id=?", (cid,))
    cursor.execute("DELETE FROM teachers WHERE course_id=?", (cid,))
    conn.commit()
    await message.answer(f"✅ Kurs (id={cid}) va unga bog‘liq maʼlumotlar o‘chirildi.")

@dp.message(Command("editcourse"))
async def cmd_editcourse(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("Foydalanish: /editcourse <course_id>")
    cid = int(parts[1])
    cursor.execute("SELECT id FROM courses WHERE id=?", (cid,))
    if not cursor.fetchone():
        return await message.answer("❌ Bunday kurs topilmadi.")
    # start interactive edit
    await state.update_data(edit_course_id=cid)
    await message.answer("💰 Yangi narxni kiriting (raqam yoki /skip):")
    await state.set_state(EditCourse.price)

@dp.message(EditCourse.price)
async def edit_price(message: Message, state: FSMContext):
    if message.text == "/skip":
        await state.update_data(price=None)
    else:
        await state.update_data(price=message.text)
    await message.answer("⏱️ Yangi davomiylikni kiriting (masalan: 2 oy yoki /skip):")
    await state.set_state(EditCourse.duration)

@dp.message(EditCourse.duration)
async def edit_duration(message: Message, state: FSMContext):
    if message.text == "/skip":
        await state.update_data(duration=None)
    else:
        await state.update_data(duration=message.text)
    await message.answer("📝 Yangi tavsifni kiriting yoki /skip:")
    await state.set_state(EditCourse.description)

@dp.message(EditCourse.description)
async def edit_description(message: Message, state: FSMContext):
    if message.text == "/skip":
        await state.update_data(description=None)
    else:
        await state.update_data(description=message.text)
    await message.answer("📸 Yangilangan rasm yuboring yoki /skip:")
    await state.set_state(EditCourse.image)

@dp.message(EditCourse.image, F.photo)
async def edit_image_photo(message: Message, state: FSMContext):
    data = await state.get_data()
    cid = data.get("edit_course_id")
    img = message.photo[-1].file_id
    updates = []
    params = []
    if data.get("price") is not None:
        updates.append("price=?"); params.append(data["price"])
    if data.get("duration") is not None:
        updates.append("duration=?"); params.append(data["duration"])
    if data.get("description") is not None:
        updates.append("description=?"); params.append(data["description"])
    updates.append("image=?"); params.append(img)
    q = "UPDATE courses SET " + ", ".join(updates) + " WHERE id=?"
    params.append(cid)
    cursor.execute(q, tuple(params))
    conn.commit()
    await message.answer("✅ Kurs yangilandi!")
    await state.clear()

@dp.message(EditCourse.image, F.text == "/skip")
async def edit_image_skip(message: Message, state: FSMContext):
    data = await state.get_data()
    cid = data.get("edit_course_id")
    updates = []
    params = []
    if data.get("price") is not None:
        updates.append("price=?"); params.append(data["price"])
    if data.get("duration") is not None:
        updates.append("duration=?"); params.append(data["duration"])
    if data.get("description") is not None:
        updates.append("description=?"); params.append(data["description"])
    if updates:
        q = "UPDATE courses SET " + ", ".join(updates) + " WHERE id=?"
        params.append(cid)
        cursor.execute(q, tuple(params))
        conn.commit()
        await message.answer("✅ Kurs yangilandi!")
    else:
        await message.answer("⚠️ Hech narsa yangilanmadi.")
    await state.clear()

# ----------------- ADMIN: ustoz qo'shish (rasm bilan) -----------------
@dp.message(Command("addteacher"))
async def cmd_addteacher(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return await message.answer("❌ Siz admin emassiz.")
    cursor.execute("SELECT id, name FROM courses")
    courses = cursor.fetchall()
    if not courses:
        return await message.answer("❌ Avval kurs qo‘shing.")
    text = "📚 Kurslar:\n"
    for c in courses:
        text += f"{c[0]}. {c[1]}\n"
    text += "\nUstoz qaysi kursga tegishli? (ID kiriting)"
    await message.answer(text)
    await state.set_state(AddTeacher.course_id)

@dp.message(AddTeacher.course_id)
async def state_teacher_course(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Iltimos kurs ID raqamligini kiriting.")
    await state.update_data(course_id=int(message.text))
    await message.answer("👨‍🏫 Ustoz ismini kiriting:")
    await state.set_state(AddTeacher.name)

@dp.message(AddTeacher.name)
async def state_teacher_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("📝 Ustoz haqida ma'lumot kiriting:")
    await state.set_state(AddTeacher.info)

@dp.message(AddTeacher.info)
async def state_teacher_info(message: Message, state: FSMContext):
    await state.update_data(info=message.text)
    await message.answer("📸 Ustoz rasmi yuboring yoki /skip:")
    await state.set_state(AddTeacher.image)

@dp.message(AddTeacher.image, F.photo)
async def state_teacher_image_photo(message: Message, state: FSMContext):
    img = message.photo[-1].file_id
    data = await state.get_data()
    cursor.execute("INSERT INTO teachers (name, info, course_id, image) VALUES (?, ?, ?, ?)",
                   (data["name"], data["info"], data["course_id"], img))
    conn.commit()
    await message.answer("✅ Ustoz qo‘shildi!")
    await state.clear()

@dp.message(AddTeacher.image, F.text == "/skip")
async def state_teacher_image_skip(message: Message, state: FSMContext):
    data = await state.get_data()
    cursor.execute("INSERT INTO teachers (name, info, course_id, image) VALUES (?, ?, ?, ?)",
                   (data["name"], data["info"], data["course_id"], None))
    conn.commit()
    await message.answer("✅ Ustoz qo‘shildi (rasmsiz)!")
    await state.clear()

@dp.message(Command("teachers"))
async def admin_show_teachers(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    cursor.execute("SELECT t.id, t.name, c.name FROM teachers t LEFT JOIN courses c ON t.course_id=c.id")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Ustozlar mavjud emas.")
    text = "👨‍🏫 Ustozlar:\n\n"
    for r in rows:
        text += f"{r[0]}. {r[1]} (kurs: {r[2]})\n"
    text += "\nO‘chirish: /deleteteacher <id>"
    await message.answer(text)

@dp.message(Command("deleteteacher"))
async def cmd_deleteteacher(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("Foydalanish: /deleteteacher <teacher_id>")
    tid = int(parts[1])
    cursor.execute("DELETE FROM teachers WHERE id=?", (tid,))
    conn.commit()
    await message.answer(f"✅ Ustoz (id={tid}) o‘chirildi.")

# ----------------- ADMIN: guruh qo'shish / ko'rish / o'chirish -----------------
@dp.message(Command("addgroup"))
async def cmd_addgroup(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    cursor.execute("SELECT id, name FROM courses")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Avval kurs qo‘shing.")
    text = "📚 Kurslar:\n"
    for r in rows:
        text += f"{r[0]}. {r[1]}\n"
    text += "\nQaysi kursga guruh qo‘shmoqchisiz? (ID kiriting)"
    await message.answer(text)
    await state.set_state(AddGroup.course_id)

@dp.message(AddGroup.course_id)
async def state_group_course(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Iltimos kurs ID raqamligini kiriting.")
    await state.update_data(course_id=int(message.text))
    await message.answer("Guruh nomini kiriting (masalan: 1-guruh):")
    await state.set_state(AddGroup.name)

@dp.message(AddGroup.name)
async def state_group_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Kunlarini kiriting (masalan: Dush, Chors, Juma):")
    await state.set_state(AddGroup.days)

@dp.message(AddGroup.days)
async def state_group_days(message: Message, state: FSMContext):
    await state.update_data(days=message.text)
    await message.answer("Vaqtni kiriting (masalan: 14:00-16:00):")
    await state.set_state(AddGroup.time)

@dp.message(AddGroup.time)
async def state_group_time(message: Message, state: FSMContext):
    data = await state.get_data()
    cursor.execute("INSERT INTO groups (course_id, name, days, time) VALUES (?, ?, ?, ?)",
                   (data["course_id"], data["name"], data["days"], message.text))
    conn.commit()
    await message.answer("✅ Guruh qo‘shildi!")
    await state.clear()

@dp.message(Command("groups"))
async def cmd_groups(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    cursor.execute("SELECT g.id, c.name, g.name, g.days, g.time FROM groups g LEFT JOIN courses c ON g.course_id=c.id")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Guruhlar mavjud emas.")
    text = "🕒 Guruhlar:\n\n"
    for r in rows:
        text += f"{r[0]}. {r[1]} — {r[2]} ({r[3]}) {r[4]}\n"
    text += "\nGuruh o‘chirish: /deletegroup <id>"
    await message.answer(text)

@dp.message(Command("deletegroup"))
async def cmd_deletegroup(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("Foydalanish: /deletegroup <group_id>")
    gid = int(parts[1])
    cursor.execute("DELETE FROM groups WHERE id=?", (gid,))
    conn.commit()
    await message.answer(f"✅ Guruh (id={gid}) o‘chirildi.")

# ----------------- FOYDALANUVCHI: kurslar (rasm bilan) -----------------
@dp.message(F.text == "📚 Kurslar")
async def user_courses(message: Message):
    cursor.execute("SELECT id, name FROM courses")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Hozircha kurslar mavjud emas.")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=r[1], callback_data=f"course_{r[0]}")] for r in rows
    ])
    await message.answer("📚 Mavjud kurslar:", reply_markup=kb)

@dp.callback_query(F.data.startswith("course_"))
async def user_course_info(callback: types.CallbackQuery):
    cid = int(callback.data.split("_")[1])
    cursor.execute("SELECT name, price, duration, description, image FROM courses WHERE id=?", (cid,))
    c = cursor.fetchone()
    if not c:
        await callback.message.answer("❌ Kurs topilmadi.")
        await callback.answer()
        return
    name, price, duration, desc, img = c
    text = f"📚 <b>{name}</b>\n💰 Narx: {price} so'm\n⏱️ Davomiyligi: {duration}\n📝 {desc}"
    if img:
        await callback.message.answer_photo(photo=img, caption=text, parse_mode="HTML")
    else:
        await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()

# ----------------- FOYDALANUVCHI: ustozlar -----------------
@dp.message(F.text == "👨‍🏫 Ustozlar")
async def user_teachers(message: Message):
    cursor.execute("SELECT id, name FROM teachers")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Ustozlar mavjud emas.")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=r[1], callback_data=f"teacher_{r[0]}")] for r in rows
    ])
    await message.answer("👨‍🏫 Bizning ustozlar:", reply_markup=kb)

@dp.callback_query(F.data.startswith("teacher_"))
async def user_teacher_info(callback: types.CallbackQuery):
    tid = int(callback.data.split("_")[1])
    cursor.execute("SELECT name, info, image, course_id FROM teachers WHERE id=?", (tid,))
    t = cursor.fetchone()
    if not t:
        await callback.message.answer("❌ Ustoz topilmadi.")
        await callback.answer()
        return
    name, info, img, course_id = t
    cursor.execute("SELECT name FROM courses WHERE id=?", (course_id,))
    course = cursor.fetchone()
    course_name = course[0] if course else "—"
    text = f"👨‍🏫 <b>{name}</b>\n📚 Kurs: {course_name}\n📝 {info}"
    if img:
        await callback.message.answer_photo(photo=img, caption=text, parse_mode="HTML")
    else:
        await callback.message.answer(text, parse_mode="HTML")
    await callback.answer()

# ----------------- FOYDALANUVCHI: ro'yxatdan o'tish (kurs -> guruh -> ism -> tel) -----------------
@dp.message(F.text == "📝 Ro‘yxatdan o‘tish")
async def user_start_reg(message: Message):
    cursor.execute("SELECT id, name FROM courses")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Hozircha kurslar mavjud emas.")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=r[1], callback_data=f"regcourse_{r[0]}")] for r in rows
    ])
    await message.answer("📚 Qaysi kursga ro‘yxatdan o‘tmoqchisiz?", reply_markup=kb)

@dp.callback_query(F.data.startswith("regcourse_"))
async def user_choose_course(callback: types.CallbackQuery, state: FSMContext):
    cid = int(callback.data.split("_")[1])
    cursor.execute("SELECT id, name, days, time FROM groups WHERE course_id=?", (cid,))
    groups = cursor.fetchall()
    if not groups:
        await state.update_data(course_id=cid, group_id=None)
        await callback.message.answer("Guruhlar mavjud emas. Ismingizni kiriting:")
        await state.set_state(Registration.fullname)
        await callback.answer()
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"{g[1]} ({g[2]} {g[3]})", callback_data=f"reggroup_{g[0]}")] for g in groups
    ])
    await callback.message.answer("🕒 Qaysi guruhga yozilmoqchisiz? Tanlang:", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("reggroup_"))
async def user_choose_group(callback: types.CallbackQuery, state: FSMContext):
    gid = int(callback.data.split("_")[1])
    cursor.execute("SELECT course_id FROM groups WHERE id=?", (gid,))
    row = cursor.fetchone()
    if not row:
        await callback.answer("❌ Guruh topilmadi.")
        return
    cid = row[0]
    await state.update_data(course_id=cid, group_id=gid)
    await callback.message.answer("Ismingizni kiriting:")
    await state.set_state(Registration.fullname)
    await callback.answer()

@dp.message(Registration.fullname)
async def user_reg_name(message: Message, state: FSMContext):
    await state.update_data(fullname=message.text)
    await message.answer("📞 Telefon raqamingizni kiriting (misol: +998901234567):")
    await state.set_state(Registration.phone)

@dp.message(Registration.phone)
async def user_reg_phone(message: Message, state: FSMContext):
    data = await state.get_data()
    cursor.execute("INSERT INTO registrations (fullname, phone, course_id, group_id) VALUES (?, ?, ?, ?)",
                   (data.get("fullname"), message.text, data.get("course_id"), data.get("group_id")))
    conn.commit()
    cursor.execute("SELECT name FROM courses WHERE id=?", (data.get("course_id"),))
    course = cursor.fetchone()
    course_name = course[0] if course else "—"
    group_text = "—"
    if data.get("group_id"):
        cursor.execute("SELECT name, days, time FROM groups WHERE id=?", (data.get("group_id"),))
        g = cursor.fetchone()
        if g:
            group_text = f"{g[0]} ({g[1]} {g[2]})"
    await message.answer("✅ Siz muvaffaqiyatli ro‘yxatdan o‘tdingiz! Tez orada admin siz bilan bog‘lanadi.")
    try:
        await bot.send_message(ADMIN_ID,
            f"🆕 Yangi ro‘yxat:\nIsm: {data.get('fullname')}\nTel: {message.text}\nKurs: {course_name}\nGuruh: {group_text}"
        )
    except Exception:
        pass
    await state.clear()

# ----------------- ADMIN: ro'yxatlarni ko'rish -----------------
@dp.message(Command("registrations"))
async def admin_regs(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    cursor.execute("""
        SELECT r.id, r.fullname, r.phone, c.name, g.name
        FROM registrations r
        LEFT JOIN courses c ON r.course_id = c.id
        LEFT JOIN groups g ON r.group_id = g.id
        ORDER BY r.id DESC
    """)
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("❌ Ro‘yxatdan o‘tganlar yo‘q.")
    text = "📝 Ro‘yxatdan o‘tganlar:\n\n"
    for r in rows:
        gid_name = r[4] if r[4] else "—"
        text += f"{r[0]}. {r[1]} — {r[2]} | Kurs: {r[3]} | Guruh: {gid_name}\n"
    await message.answer(text)

# --- Botni ishga tushirish ---
async def main():
    print("Bot ishga tushdi...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
