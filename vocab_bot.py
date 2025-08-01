import asyncio
import os
import requests
from telegram import Bot
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# Load env vars from .env
load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROUP_ID = os.getenv("GROUP_ID")  # Must be like -100xxxxxxxxxx
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")

bot = Bot(token=TELEGRAM_TOKEN)

# Ask Perplexity AI to generate 50 vocab words
def get_vocab_list():
    url = "https://api.perplexity.ai/chat/completions"
    headers = {
        "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "llama-3-sonar-small-32k-online",  # ✅ Correct Perplexity model
        "messages": [{
            "role": "user",
            "content": "Generate 50 advanced English vocabulary words for SSC CGL, IBPS PO, and other Indian govt exams in table format: Word, Synonym, Antonym, and Usage."
        }]
    }

    response = requests.post(url, headers=headers, json=data)
    if response.status_code == 200:
        try:
            return response.json()["choices"][0]["message"]["content"]
        except:
            return None
    else:
        print("❌ Perplexity API Error:", response.text)
        return None

# Format markdown-style table into individual vocab messages
def format_vocab_table_response(raw_text):
    lines = raw_text.strip().split("\n")
    formatted_entries = []

    for line in lines[2:]:  # Skip table header
        parts = [p.strip() for p in line.split("|")[1:-1]]
        if len(parts) == 4:
            word, synonym, antonym, usage = parts
            msg = f"📘 *Word:* {word}\n🔁 *Synonym:* {synonym}\n⛔ *Antonym:* {antonym}\n✍️ *Usage:* {usage}"
            formatted_entries.append(msg)
    return formatted_entries

# Send messages to Telegram group, 1 per minute
async def send_vocab():
    print("📤 Fetching vocab from Perplexity...")
    vocab_text = get_vocab_list()
    if not vocab_text:
        await bot.send_message(chat_id=GROUP_ID, text="❌ Failed to load vocab list from AI.")
        return

    vocab_items = format_vocab_table_response(vocab_text)
    for i, item in enumerate(vocab_items[:50]):
        try:
            await bot.send_message(chat_id=GROUP_ID, text=item, parse_mode="Markdown")
            print(f"✅ Sent word {i+1}")
        except Exception as e:
            print("Telegram Error:", e)
        await asyncio.sleep(60)  # wait 1 minute before next

# Run the scheduler to start daily at 8 AM IST
async def start_bot():
    scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(send_vocab, CronTrigger(hour=8, minute=0))
    scheduler.start()
    print("🚀 Bot is running. Will send vocab daily at 8:00 AM IST.")
    while True:
        await asyncio.sleep(3600)

if __name__ == "__main__":
    asyncio.run(start_bot())
