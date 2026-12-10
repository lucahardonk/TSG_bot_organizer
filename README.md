# TSG Bot Organizer

A self-hosted Telegram group bot ("24") that finds the day and time slot when most friends are free, and replies to chosen keywords with a saved sticker, photo, GIF or text.

![Type: Personal project](https://img.shields.io/badge/Type-Personal%20project-blue)
![Status: In use](https://img.shields.io/badge/Status-In%20use-brightgreen)
![Category: Dev Ops](https://img.shields.io/badge/Category-Dev%20Ops-purple)
![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![python-telegram-bot 20.8](https://img.shields.io/badge/python--telegram--bot-20.8-26A5E4?logo=telegram&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

![TSG Bot Organizer poster: Telegram chat with availability checkboxes and the best meetup slot](project_poster.png)

## 📚 Contents

- [Project Description](#project-description)
- [How it works](#operation)
- [Technology and engineering decisions](#technology)
- [Project structure](#structure)
- [File guide](#files)
- [Installation and setup](#setup)
- [Authors and contributions](#authors)
- [Future work](#future)

<a id="project-description"></a>
## 🎯 Project Description

This project is about organising a very unorganised group of friends. Finding an evening when everyone is free used to take dozens of messages. The bot replaces that: everyone ticks their free slots, and the bot tells the group which slot works for the most people. It also stores the group's memes and posts them when someone writes a trigger word.

It is also a **self-hosting exercise**: the bot runs in Docker on my own **Proxmox server with mirrored (redundant) storage**, after an earlier deployment on a TrueNAS SCALE NAS. The goal was to learn how to keep a small piece of software running reliably and safely over the long term, and how to build custom Telegram bots.

<a id="operation"></a>
## ⚙️ How It Works

The bot's name is **24** (the "brother of 23"). Writing a message that contains `24` makes it reply with the list of commands.

| Command | What happens |
| --- | --- |
| `/new_event` | Creates a new event (overwriting the previous one), asks for a short description, then shows the day picker |
| `/participate` | Shows the active event and lets you pick your own availability |
| `/important` | Saves a note for everyone (e.g. "bring snacks") |
| `/summarize` | Lists everyone's availability, the slot(s) with the **maximum overlap** and who can make it, and all important notes |
| `/memes` | Create or delete a keyword-triggered reply |

**Picking availability:** the bot shows an inline keyboard with the days of the week (Lunedì–Domenica). Tapping a day opens three checkboxes, **Mattino / Pomeriggio / Sera** (morning / afternoon / evening). Each tap toggles ☐ / ☑ and the message updates in place. "✅ Fine" saves.

**Memes:** with `/memes` → "➕ Crea" you write a keyword and then send the reply content. The bot detects automatically whether it is a sticker, photo, GIF or text and saves it in `static/memes.json`. From then on, any message containing that keyword gets that reply.

<a id="technology"></a>
## 🛠️ Technology and Engineering Decisions

| Technology or component | Role in this build | What I personally did |
| --- | --- | --- |
| python-telegram-bot 20.8 | Async Telegram API, commands, inline keyboards | Wrote the conversation flows with `ConversationHandler` and `CallbackQueryHandler` |
| Python `defaultdict` / `set` | In-memory event state | Designed the `user → day → {slots}` structure used for the overlap count |
| JSON file (`static/memes.json`) | Persistent keyword → reply store | Stored Telegram `file_id`s so stickers, photos and GIFs can be re-sent without re-uploading |
| Docker + Docker Compose | Packaging and deployment | Wrote the `Dockerfile`, compose files and the volume mount that keeps memes across rebuilds |
| `.env` file | Bot token outside the code | Kept the token out of the image (`.env.example` shows the format) |
| Proxmox (mirrored storage), previously TrueNAS SCALE | Always-on home hosting | Built, moved and deployed the image on my own servers |

### 🔍 Engineering Spotlight: Finding the best slot

**Why I used it:** the whole point of the bot is to answer "when can most of us meet?" without anyone having to compare messages by hand.

**Implementation:**
- Each user's choice is stored as `event_data["users"][user][day] = {"Mattino", "Sera", ...}`. A tap on a checkbox is a `symmetric_difference_update`, so the same button adds or removes the slot.
- `/summarize` builds an `overlap[(day, slot)] → set(users)` map, takes the largest set size and prints **every** slot that reaches it, with the names of the people who are free.
- The memes live in a mounted volume (`./static:/app/static`), so they survive container rebuilds and can be edited by hand.

<a id="structure"></a>
## 🔧 Project Structure

```
Telegram group ──▶ python-telegram-bot (polling)
                     ├── /new_event, /participate ──▶ inline day/slot keyboard ──▶ event_data (in memory)
                     ├── /important ─────────────────▶ event_data["important"]
                     ├── /summarize ─────────────────▶ overlap count ──▶ report message
                     └── /memes + keyword messages ──▶ static/memes.json (Docker volume)
```

<a id="files"></a>
## 📁 File Guide

| File or folder | Why open it? |
| --- | --- |
| [`app.py`](app.py) | The whole bot: commands, keyboards, overlap logic and memes |
| [`static/memes.json`](static/memes.json) | Keyword → reply store (starts as `{}`) |
| [`Dockerfile`](Dockerfile) | Python 3.11-slim image that runs `app.py` |
| [`docker-compose.yaml`](docker-compose.yaml) | Local deployment with `.env` and the `static` volume |
| [`docker-nas.yaml`](docker-nas.yaml) | Compose file used for the NAS deployment |
| [`.env.example`](.env.example) | Template for the `TELEGRAM_TOKEN` variable |
| [`requirements.txt`](requirements.txt) | Python dependencies |
| `project_poster.png` | Project poster |

<a id="setup"></a>
## 🚀 Installation and Setup

**Requirements:** a Telegram bot token from [@BotFather](https://t.me/BotFather), and either Python 3.11 or Docker with Docker Compose.

1. **Prepare:** clone the repository and create the environment file.
   ```bash
   git clone https://github.com/lucahardonk/TSG_bot_organizer.git
   cd TSG_bot_organizer
   cp .env.example .env
   ```
2. **Configure:** put your token in `.env` (`TELEGRAM_TOKEN=...`) and set `BOT_PORT` (the compose file maps it to port 6000). Make sure `static/memes.json` exists and contains at least `{}`.
3. **Run:**
   - With Docker: `docker compose up --build -d`
   - Locally: `pip install -r requirements.txt`, `export TELEGRAM_TOKEN=...`, then `python3 app.py`
4. **Verify:** add the bot to a group and send a message containing `24`: it replies with the command list.

#### Deploying on a home server (TrueNAS SCALE example)

```bash
docker build -t tsg_bot_image:latest .                     # 1. build locally
docker save -o tsg_bot_image.tar tsg_bot_image:latest      # 2. export the image
scp tsg_bot_image.tar <user>@<server-ip>:<config-folder>/  # 3. copy it to the server
sudo docker load -i <config-folder>/tsg_bot_image.tar      # 4. load it on the server
sudo docker images                                         # 5. check it is there
mkdir -p static && echo "{}" > static/memes.json           # 6. create the memes store
```

Then create a custom app from the server GUI using the loaded image, the `.env` values and the `static` folder as a volume.

<a id="authors"></a>
## 👤 Authors and Contributions

- **Luca Hardonk** designed and wrote the bot, packaged it with Docker and deployed it on his home servers.

<a id="future"></a>
## 🔭 Future Work

- **What I'd add:** saving the event data to disk as well. Right now events live only in memory, so a restart of the container clears the current event (memes are already persistent).
- **What I'd do differently:** support more than one event and more than one group at a time. Currently there is a single global event, and `/new_event` overwrites it.
