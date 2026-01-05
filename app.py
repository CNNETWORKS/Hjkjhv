import base64
import logging
import aiohttp
from io import BytesIO
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)
from telegram.error import BadRequest

# ================== CONFIG ==================
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"   # <-- SET ENV VAR ON RENDER

FORCE_CHANNEL = "@cnnetworkofficial"
JOIN_URL = "https://t.me/cnnetworkofficial"

DEEPSWAPPER_API = "https://api.deepswapper.com/swap"

SECURITY_PAYLOAD = {
    "token": "0.ufDEMbVMT7mc9_XLsFDSK5CQqdj9Cx_Zjww0DevIvXN5M4fXQr3B9YtPdGkKAHjXBK6UC9rFcEbZbzCfkxxgmdTYV8iPzTby0C03dTKv5V9uXFYfwIVlqwNbIsfOK_rLRHIPB31bQ0ijSTEd-lLbllf3MkEcpkEZFFmmq8HMAuRuliCXFEdCwEB1HoYSJtvJEmDIVsooU3gYdrCm5yOJ8_lZ4DiHCSvy7P8-YxwJKkapJNCMUCFIfJbWDkDzvh8DGPyTRoHbURX8kClfImmPrGcqlfd7kkoNRcudS25IbNf1CGBsh8V96MtEhnTZvOpZfnp5dpV7MfgwOgvx7hUazUaC_wxQE63Aa0uOPuGvJ70BNrmeZIIrY9roD1Koj316L4g2BZ_LLZZF11wcrNNon8UXB0iVudiNCJyDQCxLUmblXUpt4IUvRoiOqXBNtWtLqY0su0ieVB0jjyDf_-zs7wc8WQ_jqp-NsTxgKOgvZYWV6Elz_lf4cNxGHZJ5BdcyLEoRBH3cksvwoncmYOy5Ulco22QT-x2z06xVFBZYZMVulxAcmvQemKfSFKsNaDxwor35p-amn9Vevhyb-GzA_oIoaTmc0fVXSshax2rdFQHQms86fZ_jkTieRpyIuX0mI3C5jLGIiOXzWxNgax9eZeQstYjIh8BIdMiTIUHfyKVTgtoLbK0hjTUTP0xDlCLnOt5qHdwe_iTWedBsswAJWYdtIxw0YUfIU22GMYrJoekOrQErawNlU5yT-LhXquBQY3EBtEup4JMWLendSh68d6HqjN2T3sAfVw0nY5jg7_5LJwj5gqEk57devNN8GGhogJpfdGzYoNGja22IZIuDnPPmWTpGx4VcLOLknSHrzio.tXUN6eooS69z3QtBp-DY1g.d882822dfe05be2b36ed1950554e1bac753abfe304a289adc4289b3f0d517356",
    "type": "invisible",
    "id": "deepswapper"
}
# ============================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ---------- Force Join ----------
async def is_joined(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(
            FORCE_CHANNEL,
            update.effective_user.id
        )
        return member.status in ("member", "administrator", "creator")
    except BadRequest:
        return False

def join_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Join Channel 🚀", url=JOIN_URL)]
    ])

# ---------- /start ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_joined(update, context):
        await update.message.reply_text(
            "⚠️ You must join our channel to use this bot!\n"
            "Join now and start swapping faces for free 🎭\n\n"
            "BY @cnnetworkofficial",
            reply_markup=join_keyboard()
        )
        return

    context.user_data.clear()

    await update.message.reply_text(
        "👋 Welcome!\n\n"
        "📸 Send the **source face photo** to begin.\n\n"
        "BY @cnnetworkofficial"
    )

# ---------- Photo Handler ----------
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_joined(update, context):
        await update.message.reply_text(
            "⚠️ You must join our channel to use this bot!",
            reply_markup=join_keyboard()
        )
        return

    photo = update.message.photo[-1]
    file = await photo.get_file()

    buffer = BytesIO()
    await file.download_to_memory(buffer)
    image_b64 = base64.b64encode(buffer.getvalue()).decode()

    # Step 1: Save source
    if "source" not in context.user_data:
        context.user_data["source"] = image_b64
        await update.message.reply_text(
            "✅ Source face saved! 👤\n"
            "Now send the target photo.\n\n"
            "BY @cnnetworkofficial"
        )
        return

    # Step 2: Swap
    payload = {
        **SECURITY_PAYLOAD,
        "source": context.user_data["source"],
        "target": image_b64
    }

    await update.message.reply_text(
        "⏳ Processing face swap...\n\nBY @cnnetworkofficial"
    )

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(DEEPSWAPPER_API, json=payload, timeout=120) as resp:
                if resp.status != 200:
                    raise Exception("API Error")

                data = await resp.json()

        if "result" not in data:
            raise Exception("Invalid response")

        result_image = base64.b64decode(data["result"])

        await update.message.reply_photo(
            photo=result_image,
            caption="✅ Face swap complete! 🎉\n\nBY @cnnetworkofficial"
        )

        context.user_data.clear()

    except Exception as e:
        logging.error(e)
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Face swap failed.\n"
            "Please try clear, front-facing images.\n\n"
            "BY @cnnetworkofficial"
        )

# ---------- Main ----------
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))

    logging.info("🤖 Face Swap Bot running (Polling)")
    app.run_polling()

if __name__ == "__main__":
    main()