#!/usr/bin/env python3
"""
Telegram Bot 24 – Event Planner (inline keyboard version)
---------------------------------------------------------
Flat-keyword meme auto-reply with automatic type detection:
text, emojis, stickers, photos, GIF/animations.
"""

import os, json
from pathlib import Path
from collections import defaultdict
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, ContextTypes,
    CommandHandler, ConversationHandler,
    CallbackQueryHandler, MessageHandler, filters
)
from dotenv import load_dotenv
load_dotenv()


# ── Config ────────────────────────────────────────────────────────────────────
TOKEN = os.environ.get("TELEGRAM_TOKEN")
MEME_FILE = Path(__file__).parent / "static" / "memes.json"

WEEK_DAYS = ["Lunedì","Martedì","Mercoledì","Giovedì","Venerdì","Sabato","Domenica"]
TIME_SLOTS = ["Mattino","Pomeriggio","Sera"]

(
    ASK_EVENT_DESCRIPTION, ASK_DAY_SELECTION, ASK_TIME_SELECTION,
    ASK_PARTICIPATE_DAY_SELECTION, ASK_PARTICIPATE_TIME_SELECTION,
    ASK_IMPORTANT_MESSAGE,
    ASK_MEME_ACTION, ASK_MEME_KEYWORD, ASK_MEME_DATA, ASK_MEME_DELETE
) = range(10)

event_data = {
    "description": "",
    "users": defaultdict(lambda: defaultdict(set)),
    "important": [],
}

# ── Helpers ───────────────────────────────────────────────────────────────────
def user_name(update: Update) -> str:
    return update.effective_user.first_name or update.effective_user.username or "Unknown"

def command_summary() -> str:
    return ("Comandi disponibili:\n"
            "/new_event - crea o sovrascrivi un nuovo evento\n"
            "/participate - partecipa all'evento attivo\n"
            "/important - lascia un messaggio importante\n"
            "/summarize - riepiloga disponibilità e messaggi importanti\n"
            "/memes - gestisci parole chiave e risposte automatiche")

def load_memes() -> dict:
    return json.loads(MEME_FILE.read_text()) if MEME_FILE.exists() else {}

def save_memes(memes: dict) -> None:
    MEME_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEME_FILE.write_text(json.dumps(memes, indent=2, ensure_ascii=False))

def day_keyboard():
    kb=[[InlineKeyboardButton(d,callback_data=f"day|{d}")] for d in WEEK_DAYS]
    kb.append([InlineKeyboardButton("✅ Fine",callback_data="finish")])
    return InlineKeyboardMarkup(kb)

def time_keyboard(user,day):
    c=event_data["users"][user][day]
    def lbl(s): return ("☑ " if s in c else "☐ ")+s
    kb=[[InlineKeyboardButton(lbl(s),callback_data=f"slot|{day}|{s}")] for s in TIME_SLOTS]
    kb.append([InlineKeyboardButton("↩ Torna ai Giorni",callback_data="back")])
    return InlineKeyboardMarkup(kb)

# ── Combined auto-reply (24 mention + meme keywords) ──────────────────────────
async def combined_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    if "24" in text:
        await update.message.reply_text("👋 Ciao! Ecco i comandi disponibili:\n" + command_summary())

    for keyword, m in load_memes().items():
        if keyword.lower() in text.lower():
            t, d = m.get("type","text"), m.get("data","")
            if t=="text":       await update.message.reply_text(d)
            elif t=="sticker":  await update.message.reply_sticker(d)
            elif t=="photo":    await update.message.reply_photo(d)
            elif t=="animation":await update.message.reply_animation(d)
            break

# ── Event planning handlers ───────────────────────────────────────────────────
async def new_event(update, context):
    event_data.update({"description":"","users":defaultdict(lambda:defaultdict(set)),"important":[]})
    context.user_data["mode"]="new_event"
    await update.message.reply_text("🎉 Nuovo evento creato!\nRiassumi cos'hai in mente:")
    return ASK_EVENT_DESCRIPTION

async def ask_day_selection(update, context):
    event_data["description"]=update.message.text
    u=user_name(update); event_data["users"][u]=defaultdict(set)
    await update.message.reply_text("Perfetto! Ora seleziona i giorni in cui sei libero:",reply_markup=day_keyboard())
    return ASK_DAY_SELECTION

async def participate(update, context):
    if not event_data["description"]:
        await update.message.reply_text("❌ Nessun evento attivo. Usa /new_event prima.")
        return ConversationHandler.END
    context.user_data["mode"]="participate"
    u=user_name(update)
    if u not in event_data["users"]: event_data["users"][u]=defaultdict(set)
    await update.message.reply_text(f"🗓 Evento: {event_data['description']}\nCiao {u}! Seleziona i giorni:",reply_markup=day_keyboard())
    return ASK_PARTICIPATE_DAY_SELECTION

async def day_time_callback(update, context):
    q=update.callback_query; await q.answer()
    u=user_name(update); mode=context.user_data.get("mode","participate")
    action,*data=q.data.split("|")
    if action=="day":
        day=data[0]
        await q.edit_message_text(f"Seleziona orari per {day}:",reply_markup=time_keyboard(u,day))
        return ASK_TIME_SELECTION if mode=="new_event" else ASK_PARTICIPATE_TIME_SELECTION
    elif action=="slot":
        d,s=data; c=event_data["users"][u][d]; c.symmetric_difference_update([s])
        await q.edit_message_reply_markup(reply_markup=time_keyboard(u,d))
        return ASK_TIME_SELECTION if mode=="new_event" else ASK_PARTICIPATE_TIME_SELECTION
    elif action=="back":
        await q.edit_message_text("Seleziona i giorni in cui sei libero:",reply_markup=day_keyboard())
        return ASK_DAY_SELECTION if mode=="new_event" else ASK_PARTICIPATE_DAY_SELECTION
    elif action=="finish":
        await q.edit_message_text("✅ Disponibilità salvata!")
        return ConversationHandler.END

# ── Important messages & summary ──────────────────────────────────────────────
async def important_start(update, context):
    await update.message.reply_text("✏️ Scrivi ora il tuo messaggio importante:")
    return ASK_IMPORTANT_MESSAGE

async def save_important(update, context):
    event_data["important"].append((user_name(update),update.message.text.strip()))
    await update.message.reply_text("📌 Messaggio importante salvato!")
    return ConversationHandler.END

async def summarize(update, context):
    if not event_data["description"]:
        await update.message.reply_text("❌ Nessun evento attivo.")
        return
    header=f"🗓 Evento: {event_data['description']}\n\n"
    overlap=defaultdict(set); lines=[]
    for u,days in event_data["users"].items():
        if not days: lines.append(f"{u}: Nessuna disponibilità")
        else:
            for d,s in days.items():
                for slot in sorted(s):
                    lines.append(f"{u}: {d} ({slot})"); overlap[(d,slot)].add(u)
    pblock="\n".join(lines) if lines else "Nessuno"
    omax=max((len(u) for u in overlap.values()),default=0)
    oblock="\n\n🔑 Massima sovrapposizione:\n"+ "\n".join(
        f"{d} ({s}) – {len(u)} persone: {', '.join(sorted(u))}"
        for (d,s),u in overlap.items() if len(u)==omax) if omax else "\n\n🔑 Nessuna disponibilità in comune."
    iblock="\n\n📜 Messaggi importanti:\n"+ "\n".join(f"{u}: {m}" for u,m in event_data["important"]) if event_data["important"] else "\n\n📜 Nessun messaggio importante."
    await update.message.reply_text(header+pblock+oblock+iblock)

# ── Meme management with auto type detection ──────────────────────────────────
async def memes_start(update, context):
    kb=[[InlineKeyboardButton("➕ Crea",callback_data="create"),
         InlineKeyboardButton("🗑 Elimina",callback_data="delete")]]
    await update.message.reply_text("Vuoi creare o eliminare un meme?",reply_markup=InlineKeyboardMarkup(kb))
    return ASK_MEME_ACTION

async def memes_action(update, context):
    q=update.callback_query; await q.answer()
    if q.data=="create":
        await q.edit_message_text("Scrivi la *parola o frase* che farà scattare questo meme:")
        return ASK_MEME_KEYWORD
    else:
        memes=load_memes()
        if not memes: await q.edit_message_text("❌ Nessun meme salvato."); return ConversationHandler.END
        kb=[[InlineKeyboardButton(k,callback_data=k)] for k in memes]
        await q.edit_message_text("Seleziona il meme da eliminare:",reply_markup=InlineKeyboardMarkup(kb))
        return ASK_MEME_DELETE

async def memes_keyword(update, context):
    context.user_data["meme_keyword"]=update.message.text.strip()
    await update.message.reply_text(
        "Perfetto! Ora invia direttamente il contenuto del meme:\n"
        "• testo/emoji\n• sticker\n• foto\n• GIF/animazione")
    return ASK_MEME_DATA

async def memes_data(update, context):
    kw=context.user_data["meme_keyword"]
    # Auto-detect type based on the message content
    if update.message.sticker:
        mtype, data = "sticker", update.message.sticker.file_id
    elif update.message.photo:
        mtype, data = "photo", update.message.photo[-1].file_id
    elif update.message.animation:
        mtype, data = "animation", update.message.animation.file_id
    else:
        mtype, data = "text", update.message.text.strip()
    memes=load_memes(); memes[kw]={"type":mtype,"data":data}; save_memes(memes)
    await update.message.reply_text(f"✅ Meme creato! (keyword: '{kw}', tipo: {mtype})")
    return ConversationHandler.END

async def memes_delete(update, context):
    q=update.callback_query; await q.answer()
    memes=load_memes()
    if q.data in memes:
        del memes[q.data]; save_memes(memes)
        await q.edit_message_text(f"🗑 Meme '{q.data}' eliminato.")
    else:
        await q.edit_message_text("❌ Meme non trovato.")
    return ConversationHandler.END

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    if not TOKEN: raise RuntimeError("TELEGRAM_TOKEN env var is missing.")
    app=ApplicationBuilder().token(TOKEN).build()

    # Conversations
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("new_event", new_event)],
        states={
            ASK_EVENT_DESCRIPTION:[MessageHandler(filters.TEXT & ~filters.COMMAND, ask_day_selection)],
            ASK_DAY_SELECTION:[CallbackQueryHandler(day_time_callback)],
            ASK_TIME_SELECTION:[CallbackQueryHandler(day_time_callback)],
        }, fallbacks=[]
    ))
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("participate", participate)],
        states={
            ASK_PARTICIPATE_DAY_SELECTION:[CallbackQueryHandler(day_time_callback)],
            ASK_PARTICIPATE_TIME_SELECTION:[CallbackQueryHandler(day_time_callback)],
        }, fallbacks=[]
    ))
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("important", important_start)],
        states={ASK_IMPORTANT_MESSAGE:[MessageHandler(filters.TEXT & ~filters.COMMAND, save_important)]},
        fallbacks=[]
    ))
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("memes", memes_start)],
        states={
            ASK_MEME_ACTION:[CallbackQueryHandler(memes_action)],
            ASK_MEME_KEYWORD:[MessageHandler(filters.TEXT & ~filters.COMMAND, memes_keyword)],
            ASK_MEME_DATA:[MessageHandler(filters.ALL & ~filters.COMMAND, memes_data)],
            ASK_MEME_DELETE:[CallbackQueryHandler(memes_delete)],
        }, fallbacks=[]
    ))

    app.add_handler(CommandHandler("summarize", summarize))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, combined_reply))

    app.run_polling()

if __name__ == "__main__":
    main()
