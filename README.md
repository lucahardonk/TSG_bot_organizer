# TSG_bot_organizer

A Telegram bot to **organize group events** with smart scheduling. The bot is called 24, and it is the brother of 23, at your service whenever called.
24  helps friends plan meetups by collecting each participant’s
availability (day + morning/afternoon/evening) and highlighting
the time slots with the **maximum overlap**.

---

## ✨ Features

- **Mentioning `24`**:  
  every time you call him, it shows the command list and a quick reminder of what the bot can do.
- **/new_event**:  
  Starts a new group event and immediately collects the creator’s
  availability through an **interactive inline keyboard with checkboxes**.
- **/participate**:  
  Allows any other user to join the active event, update their
  availability, and see the event title as context.
- **/important**:  
  Lets participants leave important notes for everyone.
- **/summarize**:  
  Generates a full report including:
  - Each participant’s selected days and time slots
  - All important messages
  - The day and time slot with the **maximum participant overlap**
  - **/memes**: adds and removes memes saved in static/memes.json

---

## ⚙️ How it Works

The bot maintains a simple in-memory data structure:

```python
event_data = {
    "description": "string",
    "users": { "Alice": { "Sabato": {"Mattino", "Sera"} }, ... },
    "important": [("Alice", "bring snacks"), ...]
}
```

- Each participant chooses **days** (Lunedì–Domenica).
- For each day they toggle **Mattino**, **Pomeriggio**, **Sera** checkboxes.
- Selections update instantly through Telegram callback queries.
- `/summarize` scans all `users` data to find the day/slot with maximum overlap.

---

## 🚀 Usage

### 1️⃣ Environment variable
in the Dockerfile export your Telegram token:
```bash
export TELEGRAM_TOKEN="your-telegram-bot-token"
```

### 2️⃣ Run locally
```bash
python3 app.py
```

### 3️⃣ Run with Docker Compose

Build and run:
```bash
docker compose up --build -d
```

### 4️⃣ Dev Container (VS Code)
- Open the project folder in VS Code.
- Install the **Dev Containers** extension.
- Choose *Open in DevContainer* and for every changes restart the docker, this will save you the image build saving memory.  

---

## 🧩 Main Functions Explained

| Function | Purpose |
|----------|---------|
| **`new_event`** | Starts a new event, clears old data, asks for a title. |
| **`ask_day_selection`** | Displays the list of weekdays as clickable buttons. |
| **`day_time_callback`** | Handles all inline keyboard presses:<br/>• switch from day list to time-slot selection<br/>• toggle slots (☐/☑)<br/>• go back or finish. |
| **`participate`** | Lets a user join the active event; shows the current event title. |
| **`important_start` / `save_important`** | Lets a participant write and save an important message. |
| **`summarize`** | Prints every participant’s availability (`user: day (slot)`), all important messages, and the day/slot with the greatest overlap. |
| **`mention_24`** | Triggered when someone mentions “24”; shows the command list. |

---

## 🔮 Future Development

- **Meme Reactions** 🖼️  
  Add a `/meme` command or automatic funny meme replies (e.g. celebratory GIFs
  when everyone matches a date).  
  This could use the Telegram `sendPhoto` or `sendAnimation` API with a small meme/GIF library.

---

## Nas Deploymen

1. Build the updated image locally:

```bash

docker build -t tsg_bot_image:latest .

```

2. Save the image to a tarball:

```bash

docker save -o tsg_bot_image.tar tsg_bot_image:latest

```

3. move the image on TrueNAS SCALE:

```bash

scp tsg_bot_image.tar truenas_admin@192.168.1.171:/mnt/nvme_pool/configurations/tsg_bot_organizer

```

4. Load the image on TrueNAS SCALE:

```bash

sudo docker load -i /mnt/nvme_pool/configurations/tsg_bot_organizer/tsg_bot_image.tar

```

5. check you newly uploaded image:

```bash

sudo docker images

```

6. create static 

```bash

mkdir static

```

7. create memes.json in static 

```bash

cd static/
touch memes.json > "{}"


```

at least insert a parenthesis 

8. deploy custom app on truenas scale. follow the gui ;)

