import time
import random
import requests
import threading
from flask import Flask

# --- GLOBÁLNA PREMENNÁ PRE KONTROLU COOKIES ---
cookies_expired = False

# --- INICIALIZÁCIA WEBOVÉHO SERVERA ---
app = Flask(__name__)

@app.route('/')
def home():
    global cookies_expired
    if cookies_expired:
        # Ak vypršali cookies, vrátime chybu 500. 
        # UptimeRobot to uvidí ako výpadok a pošle ti e-mail.
        return "CHYBA: Cookies vypršali! Aktualizuj ich na GitHube.", 500
    return "Bot beží 24/7!", 200

# --- KONFIGURÁCIA ---
CHANNEL_SLUG = "mgfitman"
CHATROOM_ID = "7982304"
BEARER_TOKEN = ""
COOKIES_STRING = "cookie_preferences_set_v2=...; cf_clearance=...; __cf_bm=...; _cfuvid=..."

PHRASES_START = ["Zdravíčko vospolok [emote:37234:Prayge]", "Čaute ľudia, pekný deň prajem"]
PHRASES_CORE = ["Pohoda na streame [emote:5273243:lowCortisol]", "Dobre sa to pozerá"]
PHRASES_END = ["Vďaka za stream, majte sa [emote:4147902:KEKBye]", "Super stream, vďaka a čau"]

def get_cookies_dict():
    try:
        return {c.split('=')[0].strip(): c.split('=')[1].strip() for c in COOKIES_STRING.split(';') if '=' in c}
    except Exception:
        return {}

def is_stream_online():
    url = f"https://kick.com/api/v1/channels/{CHANNEL_SLUG}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:152.0) Gecko/20100101 Firefox/152.0",
        "X-App-Platform": "web"
    }
    try:
        response = requests.get(url, headers=headers, cookies=get_cookies_dict(), timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data.get("livestream") is not None
    except Exception as e:
        print(f"[CHYBA] Nepodarilo sa overiť stav: {e}")
    return False

def send_message(text):
    global cookies_expired
    url = f"https://kick.com/api/v2/messages/send/{CHATROOM_ID}"
    headers = {
        "Authorization": f"Bearer {BEARER_TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:152.0) Gecko/20100101 Firefox/152.0",
        "Origin": "https://kick.com",
        "Referer": f"https://kick.com/{CHANNEL_SLUG}",
        "X-App-Platform": "web"
    }
    payload = {"content": text, "type": "chat_message"}
    try:
        response = requests.post(url, headers=headers, json=payload, cookies=get_cookies_dict(), timeout=10)
        if response.status_code == 200:
            print(f"[BOT] Odoslané: {text}")
            return True
        elif response.status_code in [400, 401, 403]:
            # Ak Kick vráti Bad Request, Unauthorized alebo Forbidden, 
            # s veľkou pravdepodobnosťou vypršali cookies/token.
            print(f"[KRITICKÁ CHYBA] Kick odmietol prístup ({response.status_code}). Označujem cookies za expirované.")
            cookies_expired = True
            return False
        else:
            print(f"[BOT CHYBA {response.status_code}]: {response.text}")
    except Exception as e:
        print(f"[BOT EXCEPTION]: {e}")
    return False

def bot_loop():
    was_online = False
    stream_start_time = None
    print(f"[START] Bot úspešne beží na pozadí.")

    while True:
        # Ak už cookies vypršali, nemá zmysel robiť ďalšie dopyty, kým bot nedostane reštart
        if cookies_expired:
            time.sleep(60)
            continue

        current_online_status = is_stream_online()

        if current_online_status:
            if not was_online:
                print("[SYSTEM] Stream nabehol ONLINE!")
                was_online = True
                stream_start_time = time.time()

            elapsed_time = time.time() - stream_start_time
            half_hour = 30 * 60

            if elapsed_time <= half_hour:
                msg = random.choice(PHRASES_START)
            else:
                msg = random.choice(PHRASES_CORE)

            send_message(msg)

            lottery_sleep = random.randint(300, 1500)
            print(f"[LOTÉRIA] Pauza na {lottery_sleep // 60} min.")
            time.sleep(lottery_sleep)

        else:
            if was_online:
                print("[SYSTEM] Stream išiel OFFLINE. Posielam rozlúčku.")
                msg_end = random.choice(PHRASES_END)
                send_message(msg_end)
                was_online = False
                stream_start_time = None

            print("[SPÁNOK] Stream je offline. Kontrola o 10 minút...")
            time.sleep(600)

bot_thread = threading.Thread(target=bot_loop, daemon=True)
bot_thread.start()

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
