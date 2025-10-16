import sqlite3
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    filters,
    ContextTypes,
)

# 🔑 Token va admin ID
BOT_TOKEN = "8375736834:AAGumubDySsc6BHNEUU5iGQlZ_2eTtizkig"
ADMIN_ID = 8186656011
DB_FILE = "users.db"

# Bosqichlar
ASK_NAME, WAIT_PHOTO, ASK_PRODUCT_NAME, ASK_PRODUCT_INFO, ASK_CONTACT = range(5)


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        name TEXT,
        username TEXT
    )""")
    conn.commit()
    conn.close()


# /start komandasi
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    exists = c.fetchone()
    conn.close()

    cancel_keyboard = ReplyKeyboardMarkup([["❌ Bekor qilish"]], resize_keyboard=True)

    if exists:
        await update.message.reply_text(
            "✅ Siz allaqachon ro‘yxatdan o‘tgansiz.\n"
            "Buyurtma yuborish uchun rasm yoki matn kiriting.",
            reply_markup=cancel_keyboard,
        )
        return WAIT_PHOTO
    else:
        await update.message.reply_text(
            "👋 Salom! Ro‘yxatdan o‘tish uchun ismingizni kiriting:",
            reply_markup=cancel_keyboard,
        )
        return ASK_NAME


# 1️⃣ Ism olish
async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    name = update.message.text.strip()

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO users (user_id, name, username) VALUES (?, ?, ?)",
        (user.id, name, user.username),
    )
    conn.commit()
    conn.close()

    await update.message.reply_text(
        f"✅ Rahmat, {name}! Endi buyurtma uchun rasm yuboring yoki matn kiriting."
    )
    return WAIT_PHOTO


# 2️⃣ Rasm yuborilganda
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    context.user_data["photo_id"] = photo.file_id
    await update.message.reply_text("📦 Mahsulot nomini yozing (masalan: iPhone 13 Pro):")
    return ASK_PRODUCT_NAME


# Matn orqali boshlash (rasmsiz)
async def handle_text_start_as_product(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["photo_id"] = None
    context.user_data["product_name"] = update.message.text.strip()
    await update.message.reply_text("📝 Mahsulot haqida batafsil ma’lumot yozing:")
    return ASK_PRODUCT_INFO


# 3️⃣ Mahsulot nomini olish
async def ask_product_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["product_name"] = update.message.text.strip()
    await update.message.reply_text(
        "📝 Endi mahsulot haqida batafsil ma’lumot yozing (rang, xotira, holati va h.k.):"
    )
    return ASK_PRODUCT_INFO


# 4️⃣ Mahsulot ma’lumoti
async def ask_product_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["product_info"] = update.message.text.strip()

    user = update.message.from_user
    suggested_buttons = []
    if user.username:
        suggested_buttons.append([f"@{user.username}"])
    suggested_buttons.append(["Manzil yozaman"])
    suggested_buttons.append(["skip"])

    reply_markup = ReplyKeyboardMarkup(
        suggested_buttons + [["❌ Bekor qilish"]],
        one_time_keyboard=True,
        resize_keyboard=True,
    )

    await update.message.reply_text(
        "📇 Iltimos, o‘zingizning Telegram manzilingiz (@username) kiriting yoki 'skip' ni tanlang:",
        reply_markup=reply_markup,
    )
    return ASK_CONTACT


# 5️⃣ Kontaktni olish va adminga yuborish
async def ask_contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.message.from_user
    contact_text = update.message.text.strip()

    if contact_text == "Manzil yozaman":
        await update.message.reply_text(
            "Iltimos, @belgidan keyin o‘z Telegram username’ingizni yozing (masalan: @otabek):",
            reply_markup=ReplyKeyboardRemove(),
        )
        return ASK_CONTACT

    if contact_text.lower() == "skip":
        contact_text = None

    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT name, username FROM users WHERE user_id = ?", (user.id,))
    row = c.fetchone()
    conn.close()

    saved_name = row[0] if row else None
    saved_username = row[1] if row and row[1] else None

    telegram_name = (user.first_name or "") + (" " + user.last_name if user.last_name else "")
    telegram_name = telegram_name.strip()
    final_name = saved_name if saved_name else telegram_name or "Noma'lum foydalanuvchi"

    # 🔧 faqat username formatida
    if contact_text:
        if not contact_text.startswith("@"):
            contact_text = "@" + contact_text
        contact_display = contact_text
    else:
        contact_display = (
            f"@{saved_username}" if saved_username else f"[Profilga kirish](tg://user?id={user.id})"
        )

    chat_type = "🧍 Shaxsiy chat" if update.message.chat.type == "private" else "👥 Guruh"
    time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    product_name = context.user_data.get("product_name", "-")
    product_info = context.user_data.get("product_info", "-")
    photo_id = context.user_data.get("photo_id")

    msg = (
        f"🆕 *Yangi buyurtma!*\n"
        f"👤 Ism: {final_name}\n"
        f"🔗 Telegram: {contact_display}\n"
        f"🕒 Vaqt: {time_now}\n"
        f"📍 Manba: {chat_type}\n"
        f"📦 Mahsulot nomi: {product_name}\n"
        f"📝 Mahsulot haqida: {product_info}"
    )

    try:
        if photo_id:
            await context.bot.send_photo(
                chat_id=ADMIN_ID, photo=photo_id, caption=msg, parse_mode="Markdown"
            )
        else:
            await context.bot.send_message(chat_id=ADMIN_ID, text=msg, parse_mode="Markdown")
    except Exception as e:
        print(f"Xabar yuborishda xato: {e}")

    cancel_keyboard = ReplyKeyboardMarkup([["❌ Bekor qilish"]], resize_keyboard=True)

    await update.message.reply_text(
        "✅ Rahmat! Buyurtmangiz qabul qilindi.\nYana buyurtma yuborishingiz mumkin.",
        reply_markup=cancel_keyboard,
    )
    return WAIT_PHOTO  # foydalanuvchi yana yangi buyurtma bera oladi


# ❌ Bekor qilish
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❌ Jarayon bekor qilindi.\nYangi buyurtma yuborish uchun /start buyrug‘ini bosing.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


def main():
    init_db()
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)],
            WAIT_PHOTO: [
                MessageHandler(filters.PHOTO, handle_photo),
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_start_as_product),
            ],
            ASK_PRODUCT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_product_name)],
            ASK_PRODUCT_INFO: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_product_info)],
            ASK_CONTACT: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_contact)],
        },
        fallbacks=[MessageHandler(filters.Regex("❌ Bekor qilish"), cancel)],
        allow_reentry=True,
    )

    app.add_handler(conv)

    print("🤖 ZakazBot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()
