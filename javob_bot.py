"""Telegram "Chat Automation" uchun shaxsiy javob boti.
Qo'shimcha kutubxona kerak emas (Python 3.8+).
"""
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
import os
import random
import re
import secrets
import threading
import time
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "9156582254:AAHAeLopDX7hTjtC7MY3maSPHOgrjZH2_88").strip()
DEFAULT_ADMIN_ID = 8256467158
DEFAULT_PIN = "000111"

PAPKA = os.path.dirname(os.path.abspath(__file__))
FAYL = os.path.join(PAPKA, "sozlamalar.json")
TOSHKENT = timezone(timedelta(hours=5))

BOSHLANGICH = [
    ("shoshilinch, tezda, zudlik bilan, srochno", "Shoshilinch bo'lsa, iltimos, qo'ng'iroq qiling."),
    ("qayerdasan, qayerdasiz, qatdasan, qattasan", "Hozir javob bera olmayman, keyinroq yozaman."),
    ("nima qilyapsan, nima qilyapsiz, bandmisan, bandmisiz", "Hozir biroz bandman, bo'shashim bilan yozaman."),
    ("salom, slm, assalom, assalomu alaykum", "Vaalaykum assalom! | Salom, tez orada javob yozaman."),
    ("rahmat, raxmat", "Arzimaydi!"),
]


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{pin}".encode("utf-8")).hexdigest()


def yangi_sozlama():
    salt = secrets.token_hex(8)
    return {
        "egasi": None,
        "pin_salt": salt,
        "pin_hash": hash_pin(DEFAULT_PIN, salt),
        "yoniq": True,
        "qoidalar": [list(q) for q in BOSHLANGICH],
        "shablonlar": {"manzil": "Toshkent", "tolov": "Karta yoki naqd."},
        "vip": [],
        "blok": [],
        "boshqa": "Xabaringizni oldim. Bo'shashim bilan yozaman.",
        "tun": ["23:00", "07:00"],
        "tunmatn": "Uxlayapman, ertalab yozaman.",
        "band": "",
        "media_javob": "",
        "shoshilinch": "shoshilinch, tezda, zudlik bilan, srochno",
        "jimlik": 15,
        "tanaffus": 60,
        "stat_kun": {},
    }


S = yangi_sozlama()
urinish = {}
blok_vaqti = {}
ulanishlar = {}
ozim_yozgan = {}
yuborilgan = {}
kutayotgan = []
qoshish = {}
soni = 0


def log(matn):
    print(matn, flush=True)


def yukla():
    if os.path.exists(FAYL):
        with open(FAYL, encoding="utf-8") as f:
            S.update(json.load(f))
    if not S.get("pin_salt") or not S.get("pin_hash"):
        salt = secrets.token_hex(8)
        S["pin_salt"] = salt
        S["pin_hash"] = hash_pin(DEFAULT_PIN, salt)


def saqla():
    tmp = FAYL + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, indent=2)
    os.replace(tmp, FAYL)


def api(metod, **malumot):
    sorov = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{metod}",
        data=json.dumps(malumot).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(sorov, timeout=60) as javob:
        return json.load(javob)["result"]


def yubor(chat, matn, **qoshimcha):
    for i in range(0, len(matn), 4000):
        api("sendMessage", chat_id=chat, text=matn[i:i + 4000], **qoshimcha)


def tozala(matn):
    matn = matn.lower()
    for b in "‘’ʻʼ`":
        matn = matn.replace(b, "'")
    return " " + " ".join(re.findall(r"[\w']+", matn)) + " "


def bor(matn, qator):
    toza = tozala(matn)
    kalitlar = [" " + " ".join(re.findall(r"[\w']+", k.lower())) + " " for k in qator.split(",")]
    return any(k.strip() and k in toza for k in kalitlar)


def tunmi():
    if not S["tun"]:
        return False
    hozir = datetime.now(TOSHKENT).strftime("%H:%M")
    bosh, oxir = S["tun"]
    return (bosh <= hozir < oxir) if bosh <= oxir else (hozir >= bosh or hozir < oxir)


def kalit_javob(matn):
    for kalit, javob in S["qoidalar"]:
        if bor(matn, kalit):
            variantlar = [v.strip() for v in javob.split("|") if v.strip()]
            return random.choice(variantlar)
    return None


def javob_tanla(matn, is_vip=False):
    if S["band"] and not is_vip:
        return S["band"], "band"
    if tunmi() and not is_vip:
        return S["tunmatn"], "tun"
    kj = kalit_javob(matn)
    if kj:
        return kj, None
    return S["boshqa"], "boshqa"


def stat_oshir():
    kun = datetime.now(TOSHKENT).strftime("%Y-%m-%d")
    S["stat_kun"][kun] = S["stat_kun"].get(kun, 0) + 1


TUGMALAR = {
    "keyboard": [
        ["➕ Qo'shish", "📋 Ro'yxat"],
        ["🟢 Yoqish", "🔴 O'chirish"],
        ["📊 Holat", "📈 Statistika"],
        ["🧩 Shablonlar", "❓ Yordam"],
    ],
    "resize_keyboard": True,
}

TUGMA_XARITASI = {
    "➕ qo'shish": "/qosh",
    "📋 ro'yxat": "/royxat",
    "🟢 yoqish": "/on",
    "🔴 o'chirish": "/off",
    "📊 holat": "/holat",
    "📈 statistika": "/stat",
    "🧩 shablonlar": "/shablonlar",
    "❓ yordam": "/yordam",
}

YORDAM = """🤖 Shaxsiy Javob Boti — Buyruqlar:

🔐 Kirish va xavfsizlik:
/kirish 000111 — egasi sifatida kirish
/pin ESKI YANGI — kirish kodini o'zgartirish

⚙️ Asosiy boshqaruv:
/on | /off — botni yoqish / o'chirish
/holat — hozirgi sozlamalar
/stat — kunlik statistika

💬 Qoidalar (kalit so'zlar):
/qosh kalit1, kalit2 = javob1 | javob2
/royxat — barcha qoidalar
/ochir N — N-qoidani o'chirish

🧩 Shablonlar:
/shablon nom = matn
/shablonlar — ro'yxat
/shablon_ochir nom

👥 VIP va Blok:
/vip ID | /vip_ochir ID
/blok ID | /blok_ochir ID

🌙 Rejimlar:
/band MATN | /keldim — band rejimi
/tun 23:00 07:00 | /tun yoq
/media MATN | /media yoq — rasm/ovoz javobi
/xulosa — oxirgi xabarlar"""


def buyruq(matn):
    matn = TUGMA_XARITASI.get(matn.strip().lower(), matn)
    qism = matn.split(maxsplit=1)
    if not qism:
        return YORDAM
    b = qism[0].lower()
    q = qism[1].strip() if len(qism) > 1 else ""

    if b == "/bekor":
        qoshish.clear()
        return "❌ Bekor qilindi."

    if qoshish and not b.startswith("/"):
        if "kalit" not in qoshish:
            qoshish["kalit"] = matn.strip()
            return "2️⃣ 2-qadam: javobni yozing (variantlarni | bilan ajrating)."
        S["qoidalar"].insert(0, [qoshish.pop("kalit"), matn.strip()])
        saqla()
        return "✅ Qoida qo'shildi."

    qoshish.clear()

    if b in ("/start", "/yordam"):
        return YORDAM
    if b == "/pin":
        p = q.split()
        if len(p) != 2:
            return "Namuna: /pin 000111 123456"
        eski, yangi = p
        if hash_pin(eski, S["pin_salt"]) != S["pin_hash"]:
            return "❌ Eski PIN noto'g'ri."
        if not re.fullmatch(r"\d{4,12}", yangi):
            return "⚠️ Yangi PIN faqat raqamlardan (4-12 ta) iborat bo'lsin."
        salt = secrets.token_hex(8)
        S["pin_salt"] = salt
        S["pin_hash"] = hash_pin(yangi, salt)
        saqla()
        return "✅ PIN kod muvaffaqiyatli o'zgartirildi."
    if b in ("/on", "/off"):
        S["yoniq"] = b == "/on"
        saqla()
        return "🟢 Bot yoqildi." if S["yoniq"] else "🔴 Bot o'chirildi."
    if b == "/holat":
        tun = " - ".join(S["tun"]) if S["tun"] else "o‘chiq"
        return (
            f"📊 Holat:\n"
            f"👤 Egasi: {S['egasi']}\n"
            f"⚡ Bot: {'🟢 yoniq' if S['yoniq'] else '🔴 o‘chiq'}\n"
            f"⏳ Band rejimi: {S['band'] or 'yo‘q'}\n"
            f"🌙 Tungi rejim: {tun}\n"
            f"👥 VIP: {len(S['vip'])} | 🚫 Blok: {len(S['blok'])}\n"
            f"✉️ Yuborilgan javoblar: {soni}"
        )
    if b == "/stat":
        qatorlar = [f"📅 {k}: {v} ta" for k, v in sorted(S["stat_kun"].items())[-7:]]
        return "📈 Oxirgi 7 kun:\n" + ("\n".join(qatorlar) or "Hali ma'lumot yo'q.")
    if b == "/qosh" and not q:
        qoshish["kut"] = True
        return "1️⃣ 1-qadam: kalit so'zlarni vergul bilan yozing.\nNamuna: kino, kinoga\nBekor qilish: /bekor"
    if b == "/qosh" and "=" in q:
        k, _, j = q.partition("=")
        if k.strip() and j.strip(" |"):
            S["qoidalar"].insert(0, [k.strip(), j.strip()])
            saqla()
            return "✅ Qo'shildi."
        return "Namuna: /qosh salom, slm = Salom!"
    if b == "/royxat":
        return "📋 Qoidalar:\n" + ("\n".join(f"{i}. {k} = {j}" for i, (k, j) in enumerate(S["qoidalar"], 1)) or "Bo'sh.")
    if b == "/ochir" and q.isdecimal() and 1 <= int(q) <= len(S["qoidalar"]):
        old = S["qoidalar"].pop(int(q) - 1)
        saqla()
        return f"🗑 O'chirildi: {old[0]}"
    if b == "/shablon" and "=" in q:
        nom, _, mat = q.partition("=")
        S["shablonlar"][nom.strip().lower()] = mat.strip()
        saqla()
        return "✅ Shablon saqlandi."
    if b == "/shablonlar":
        return "🧩 Shablonlar:\n" + ("\n".join(f"• {k}: {v}" for k, v in S["shablonlar"].items()) or "Shablon yo'q.")
    if b == "/shablon_ochir" and q.lower() in S["shablonlar"]:
        del S["shablonlar"][q.lower()]
        saqla()
        return "🗑 Shablon o'chirildi."
    if b in ("/vip", "/vip_ochir", "/blok", "/blok_ochir") and q.lstrip("-").isdigit():
        cid = int(q)
        royxat_nomi = "vip" if "vip" in b else "blok"
        if "ochir" in b:
            if cid in S[royxat_nomi]:
                S[royxat_nomi].remove(cid)
        elif cid not in S[royxat_nomi]:
            S[royxat_nomi].append(cid)
        saqla()
        return "✅ Ro'yxat yangilandi."
    if b == "/band" and q:
        S["band"] = q
        saqla()
        return "⏳ Band rejimi yoqildi. O'chirish: /keldim"
    if b == "/keldim":
        S["band"] = ""
        saqla()
        return "✅ Band rejimi o'chirildi."
    if b == "/tun":
        if q.lower() == "yoq":
            S["tun"] = []
        else:
            p = q.split()
            if len(p) == 2 and all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", x) for x in p):
                S["tun"] = p
            else:
                return "Namuna: /tun 23:00 07:00 yoki /tun yoq"
        saqla()
        return "🌙 Tungi rejim saqlandi."
    if b == "/media" and q:
        S["media_javob"] = "" if q.lower() == "yoq" else q
        saqla()
        return "✅ Media javobi saqlandi."
    if b == "/xulosa":
        return "📥 Oxirgi xabarlar:\n" + ("\n".join(kutayotgan[-20:]) or "Bo'sh.")
    return YORDAM


def shaxsiy_xabar(x):
    chat = x["chat"]
    if chat["type"] != "private":
        return
    uid = chat["id"]
    matn = (x.get("text") or "").strip()

    now = time.time()
    if blok_vaqti.get(uid, 0) > now:
        yubor(uid, "⏳ Juda ko'p noto'g'ri urinish. Birozdan keyin urinib ko'ring.")
        return

    if matn.startswith("/kirish"):
        qismlar = matn.split()
        pin = qismlar[1] if len(qismlar) > 1 else ""
        if hash_pin(pin, S["pin_salt"]) == S["pin_hash"]:
            urinish.pop(uid, None)
            S["egasi"] = uid
            saqla()
            ulanishlar.clear()
            yubor(uid, "✅ Kirish tasdiqlandi! Siz egasi sifatida ulandingiz.\n\n" + YORDAM, reply_markup=TUGMALAR)
        else:
            urinish[uid] = urinish.get(uid, 0) + 1
            if urinish[uid] >= 5:
                blok_vaqti[uid] = now + 300
                urinish[uid] = 0
                yubor(uid, "🚫 5 marta xato kod. 5 daqiqaga bloklandi.")
            else:
                yubor(uid, "❌ PIN kod noto'g'ri. Namuna: /kirish 000111")
        return

    if S["egasi"] is None:
        yubor(uid, "🔐 Avval /kirish 000111 yuboring.")
        return

    if uid == S["egasi"]:
        yubor(uid, buyruq(matn), reply_markup=TUGMALAR)


def ulanishni_saqla(u):
    ruxsat = bool((u.get("rights") or {}).get("can_reply", u.get("can_reply")))
    ulanishlar[u["id"]] = (u["user"]["id"], u.get("is_enabled", True) and ruxsat)


def biznes_xabar(x):
    global soni
    ulanish = x["business_connection_id"]
    if ulanish not in ulanishlar:
        ulanishni_saqla(api("getBusinessConnection", business_connection_id=ulanish))
    egasi, ruxsat = ulanishlar[ulanish]
    if egasi != S["egasi"] or "sender_business_bot" in x:
        return

    chat_id = x["chat"]["id"]
    if chat_id in S["blok"]:
        return

    kim = x.get("from", {})
    ism = x["chat"].get("first_name") or x["chat"].get("username") or str(chat_id)
    if kim.get("id") == egasi:
        ozim_yozgan[chat_id] = time.time()
        return
    if kim.get("is_bot"):
        return

    matn = x.get("text") or x.get("caption") or ""
    kutayotgan.append(f"{datetime.now(TOSHKENT).strftime('%H:%M')} {ism}: {matn[:80] or '(media)'} [{chat_id}]")
    del kutayotgan[:-100]

    if bor(matn, S["shoshilinch"]):
        yubor(egasi, f"🚨 SHOSHILINCH! {ism} ({chat_id}): {matn[:500]}")

    if not S["yoniq"] or not ruxsat:
        return

    is_vip = chat_id in S["vip"]
    if not is_vip and time.time() - ozim_yozgan.get(chat_id, 0) < S["jimlik"] * 60:
        return

    if "text" not in x:
        javob = S["media_javob"]
        tur = "media"
    else:
        javob, tur = javob_tanla(matn, is_vip=is_vip)

    if not javob:
        return

    kutish = 10 if is_vip else (S["tanaffus"] * 60 if tur else 30)
    kalit = (chat_id, tur or tozala(matn))
    if time.time() - yuborilgan.get(kalit, 0) < kutish:
        return

    api("sendMessage", business_connection_id=ulanish, chat_id=chat_id, text=javob)
    yuborilgan[kalit] = time.time()
    soni += 1
    stat_oshir()
    saqla()


class SoglikHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, *args):
        return


def main():
    yukla()
    if S["egasi"] is None and DEFAULT_ADMIN_ID:
        S["egasi"] = DEFAULT_ADMIN_ID
        saqla()

    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), SoglikHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log(f"HTTP port {port} da tinglanmoqda.")
    log("Bot ishga tushdi.")

    offset = 0
    while True:
        try:
            yangiliklar = api(
                "getUpdates",
                offset=offset,
                timeout=50,
                allowed_updates=["message", "business_connection", "business_message"],
            )
            for y in yangiliklar:
                offset = y["update_id"] + 1
                try:
                    if "message" in y:
                        shaxsiy_xabar(y["message"])
                    elif "business_connection" in y:
                        ulanishni_saqla(y["business_connection"])
                    elif "business_message" in y:
                        biznes_xabar(y["business_message"])
                except Exception as xato:
                    log(f"Xabarda xato: {xato}")
        except Exception as e:
            log(f"Ulanishda xato: {e}")
            time.sleep(5)


if __name__ == "__main__":
    main()