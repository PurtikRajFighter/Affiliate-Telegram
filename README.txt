AFFILIATE TELEGRAM BOT
══════════════════════════════════════════════════
Paste your Amazon affiliate link → scrape product data,
download images, generate captions, post to Telegram.

──────────────────────────────────────────────────
REQUIREMENTS
──────────────────────────────────────────────────
• Python 3.10 or higher
• pip (comes with Python)

──────────────────────────────────────────────────
SETUP  (run once after cloning)
──────────────────────────────────────────────────

1. Install Python 3.10+
   → https://www.python.org/downloads/
   On Windows: tick "Add Python to PATH" during install.

2. Open a terminal / command prompt inside the project folder.

3. Install dependencies:
   pip install -r requirements.txt

4. Create your .env file:
   macOS / Linux:   cp .env.example .env
   Windows:         copy .env.example .env

   Open .env and fill in:
      BOT_TOKEN=your_telegram_bot_token
      CHAT_ID=your_telegram_chat_id

──────────────────────────────────────────────────
HOW TO RUN  (Web UI — recommended)
──────────────────────────────────────────────────

   macOS / Linux:   python3 app.py
   Windows:         python app.py

Open your browser and go to:

   http://localhost:8080

Paste your Amazon affiliate link (e.g. https://amzn.to/xxxx)
and click Run. That's it.

The link you paste is used exactly as-is — your affiliate tag
is already in the link and will not be changed.

──────────────────────────────────────────────────
HOW TO RUN  (CLI — optional)
──────────────────────────────────────────────────

   macOS / Linux:   python3 main.py
   Windows:         python main.py

You will be prompted to enter your affiliate link.

──────────────────────────────────────────────────
HOW TO GET BOT TOKEN & CHAT ID
──────────────────────────────────────────────────

BOT TOKEN
  1. Open Telegram → search @BotFather → send /newbot
  2. Follow the prompts (give it a name + username ending in "bot")
  3. BotFather sends you a token like:
        5837291048:AAFxyz_abcDEFghiJKLmno
  4. Paste it as BOT_TOKEN= in your .env

CHAT ID
  For a channel:
    • Add your bot as Admin
    • Forward any message from the channel to @username_to_id_bot
    • Use the number it returns (e.g. -1001234567890) as CHAT_ID=

  For a group:
    • Add bot to the group
    • Visit: https://api.telegram.org/botYOUR_TOKEN/getUpdates
    • Find "chat":{"id": ...} in the JSON

  For personal use:
    • Search @userinfobot → /start → it shows your numeric ID

  Test your token:
    https://api.telegram.org/botYOUR_TOKEN/getMe
    → Should return {"ok":true,...}

──────────────────────────────────────────────────
OUTPUT FILES
──────────────────────────────────────────────────
  output/images/       → product_1.jpg, product_2.jpg ...
  output/captions/     → telegram.txt, instagram.txt,
                         whatsapp.txt, youtube.txt
  output/data.json     → raw scraped data

──────────────────────────────────────────────────
NOTES
──────────────────────────────────────────────────
• Short links (amzn.to) are resolved automatically.
• If Amazon blocks scraping, retry in a few minutes or
  use a different network.
• Never commit your .env file — it is excluded by .gitignore.
