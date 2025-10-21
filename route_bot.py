import os
import pandas as pd
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# --- Load CSV ---
data = pd.read_csv("routes.csv", dtype=str).fillna("")
for col in data.columns:
    data[col] = data[col].astype(str).str.strip()

# Normalize route names
data['Route'] = data['Route'].str.upper()
ROUTES = sorted(data["Route"].unique())
print("📋 Routes found:", ROUTES)

# --- /start command ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton(route, callback_data=f"route_{route}")] for route in ROUTES]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("🚚 Please select a route:", reply_markup=reply_markup)

# --- Route Selected ---
async def route_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    route_name = query.data.replace("route_", "").strip().upper()
    route_data = data[data['Route'] == route_name]

    if route_data.empty:
        await query.message.reply_text(f"⚠️ No data found for route: {route_name}")
        return

    # Header
    await query.message.reply_text(f"📦 *Route: {route_name}*", parse_mode="Markdown")

    # Send each stop
    for _, row in route_data.iterrows():
        address = row["Address"]
        location = row["Location"]
        contact = str(row["Contact"]).strip()
        comment = str(row["Comment"]).strip()

        msg = f"🏠 *{address}*"
        if comment:
            msg += f"\n💬 _{comment}_"
        if contact:
            msg += f"\n📞 `{contact}`"

        # Buttons
        buttons = []
        if location.startswith("http"):
            buttons.append(InlineKeyboardButton("📍 View Location", url=location))
        if contact:
            whatsapp_url = f"https://wa.me/94{contact.lstrip('0')}"
            buttons.append(InlineKeyboardButton("💬 WhatsApp", url=whatsapp_url))

        markup = InlineKeyboardMarkup([buttons]) if buttons else None
        await query.message.reply_text(msg, parse_mode="Markdown", reply_markup=markup)

    # Back button
    back_markup = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Back to Routes", callback_data="back_to_routes")]])
    await query.message.reply_text("🔙 Select another route:", reply_markup=back_markup)

# --- Back to Routes ---
async def back_to_routes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton(route, callback_data=f"route_{route}")] for route in ROUTES]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.reply_text("🚚 Please select a route:", reply_markup=reply_markup)

# --- Main ---
def main():
    TOKEN = os.getenv("BOT_TOKEN")
    if not TOKEN:
        print("❌ BOT_TOKEN not set! Please add it in Render Environment Variables.")
        return

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(route_selected, pattern="^route_"))
    app.add_handler(CallbackQueryHandler(back_to_routes, pattern="^back_to_routes$"))

    print("✅ Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
