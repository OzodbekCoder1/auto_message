"""Telegram "Chat Automation" uchun ko'p foydalanuvchili shaxsiy javob boti.
Egasi (8256467158) PIN-kodsiz kiradi. Boshqalar PIN-kod bilan oddiy foydalanuvchi bo'lib kiradi.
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
OWNER_ID = 8256467158
DEFAULT_PIN = "000111"

PAPKA = os.path.dirname(os.path.abspath(__file__))
FAYL = os.path.join(PAPKA, "sozlamalar.json")
TOSHKENT = timezone(timedelta(hours=5))

BOSHLANGICH = [
    ("shoshilinch, tezda, zudlik bilan, srochno", "Shoshilinch bo'lsa, iltimos, qo'ng'iroq qiling."),
    ("qayerdasan, qayerdasiz, qatdasan, qattasan", "Hozir javob bera olmayman, keyinroq yozaman."),
    ("nima qilyapsan, nima qilyapsiz, bandmisan, bandmisiz", "Hozir biroz bandman, bo'shashim bilan yozaman."),
    ("salom, slm, assalom, assalomu alaykum", "Vaalaykum assalom. | Salom, tez orada yozaman."),
    ("rahmat, raxmat", "Arzimaydi."),
]


def hash_pin(pin: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{pin}".encode("utf-8")).hexdigest()


def yangi_foydalanuvchi():
    return {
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
        "soni": 0,
    }


def yangi_baza():
    salt = secrets.token_hex(8)
    return {
        "pin_salt": salt,
        "pin_hash": hash_pin(DEFAULT_PIN, salt),
        "users": {str(OWNER_ID): yangi_foydalanuvchi()},
    }


DB = yangi_baza()
urinish = {}
blok_vaqti = {}
ulanishlar = {}
ozim_yozgan = {}
yuborilgan = {}
kutayotgan = {}
qoshish = {}


def log(matn):
    print(matn, flush=True)


def yukla():
    global DB
    if os.path.exists(FAYL):
        with open(FAYL, encoding="utf-8") as f:
            data = json.load(f)
        if "users" in data:
            DB.update(data)
    if not DB.get("pin_salt") or not DB.get("pin_hash"):
        salt = secrets.token_hex(8)
        DB["pin_salt"] = salt
        DB["pin_hash"] = hash_pin(DEFAULT_PIN, salt)
    if str(OWNER_ID) not in DB["users"]:
        DB["users"][str(OWNER_ID)] = yangi_foydalanuvchi()


def saqla():
    tmp = FAYL + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(DB, f, ensure_ascii=False, indent=2)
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


def tunmi(u):
    if not u["tun"]:
        return False
    hozir = datetime.now(TOSHKENT).strftime("%H:%M")
    bosh, oxir = u["tun"]
    return (bosh <= hozir < oxir) if bosh <= oxir else (hozir >= bosh or hozir < oxir)


def kalit_javob(u, matn):
    for kalit, javob in u["qoidalar"]:
        if bor(matn, kalit):
            variantlar = [v.strip() for v in javob.split("|") if v.strip()]
            return random.choice(variantlar)
    return None


def javob_tanla(u, matn, is_vip=False):
    if u["band"] and not is_vip:
        return u["band"], "band"
    if tunmi(u) and not is_vip:
        return u["tunmatn"], "tun"
    kj = kalit_javob(u, matn)
    if kj:
        return kj, None
    return u["boshqa"], "boshqa"


def stat_oshir(u):
    kun = datetime.now(TOSHKENT).strftime("%Y-%m-%d")
    u["stat_kun"][kun] = u["stat_kun"].get(kun, 0) + 1
    u["soni"] = u.get("soni", 0) + 1


TUGMALAR = {
    "keyboard": [
        ["Qo'shish", "Ro'yxat"],
        ["Yoqish", "O'chirish"],
        ["Holat", "Statistika"],
        ["Shablonlar", "Yordam"],
    ],
    "resize_keyboard": True,
}

TUGMA_XARITASI = {
    "qo'shish": "/qosh",
    "ro'yxat": "/royxat",
    "yoqish": "/on",
    "o'chirish": "/off",
    "holat": "/holat",
    "statistika": "/stat",
    "shablonlar": "/shablonlar",
    "yordam": "/yordam",
}

YORDAM_USER = """Shaxsiy javob boti buyruqlari:

Asosiy boshqaruv:
/on | /off - botni yoqish / o'chirish
/holat - hozirgi sozlamalar
/stat - kunlik statistika

Qoidalar:
/qosh kalit1, kalit2 = javob1 | javob2
/royxat - barcha qoidalar
/ochir N - N-qoidani o'chirish

Shablonlar:
/shablon nom = matn
/shablonlar - shablonlar ro'yxati
/shablon_ochir nom

VIP va Blok:
/vip ID | /vip_ochir ID
/blok ID | /blok_ochir ID

Rejimlar:
/band MATN | /keldim - band rejimi
/tun 23:00 07:00 | /tun yoq - tungi rejim
/media MATN | /media yoq - media javobi
/xulosa - oxirgi xabarlar"""

YORDAM_OWNER = YORDAM_USER + """

Egasi uchun buyruqlar:
/pin YANGI_KOD - kirish PIN-kodini o'zgartirish
/foydalanuvchilar - ulangan foydalanuvchilar ro'yxati
/chiqar ID - foydalanuvchidan ruxsatni olib qo'yish"""


def buyruq(uid, matn):
    u = DB["users"][str(uid)]
    egami = uid == OWNER_ID
    yordam_matn = YORDAM_OWNER if egami else YORDAM_USER
    matn = TUGMA_XARITASI.get(matn.strip().lower(), matn)
    qism = matn.split(maxsplit=1)
    if not qism:
        return yordam_matn
    b = qism[0].lower()
    q = qism[1].strip() if len(qism) > 1 else ""

    if b == "/bekor":
        qoshish.pop(uid, None)
        return "Bekor qilindi."

    if uid in qoshish and not b.startswith("/"):
        if "kalit" not in qoshish[uid]:
            qoshish[uid]["kalit"] = matn.strip()
            return "2-qadam: javobni yozing (variantlarni | bilan ajrating)."
        u["qoidalar"].insert(0, [qoshish.pop(uid)["kalit"], matn.strip()])
        saqla()
        return "Qoida qo'shildi."

    qoshish.pop(uid, None)

    if b in ("/start", "/yordam"):
        return yordam_matn

    if b == "/pin":
        if not egami:
            return "Bu buyruq faqat bot egasi uchun."
        if not re.fullmatch(r"\d{4,12}", q):
            return "Namuna: /pin 123456 (4-12 ta raqam)"
        salt = secrets.token_hex(8)
        DB["pin_salt"] = salt
        DB["pin_hash"] = hash_pin(q, salt)
        saqla()
        return "PIN kod yangilandi."

    if b == "/foydalanuvchilar":
        if not egami:
            return "Bu buyruq faqat bot egasi uchun."
        qatorlar = [
            f"{k} {'(egasi)' if k == str(OWNER_ID) else '(oddiy)'}"
            for k in DB["users"].keys()
        ]
        return "Foydalanuvchilar:\n" + "\n".join(qatorlar)

    if b == "/chiqar":
        if not egami:
            return "Bu buyruq faqat bot egasi uchun."
        if q == str(OWNER_ID):
            return "Egasini o'chirib bo'lmaydi."
        if q in DB["users"]:
            del DB["users"][q]
            saqla()
            return f"Foydalanuvchi o'chirildi: {q}"
        return "Bunday foydalanuvchi topilmadi."

    if b in ("/on", "/off"):
        u["yoniq"] = b == "/on"
        saqla()
        return "Bot yoqildi." if u["yoniq"] else "Bot o'chirildi."
    if b == "/holat":
        tun = " - ".join(u["tun"]) if u["tun"] else "o'chiq"
        return (
            f"Holat ({'egasi' if egami else 'foydalanuvchi'}):\n"
            f"ID: {uid}\n"
            f"Bot: {'yoniq' if u['yoniq'] else 'o\'chiq'}\n"
            f"Band rejimi: {u['band'] or 'yo\'q'}\n"
            f"Tungi rejim: {tun}\n"
            f"VIP: {len(u['vip'])} | Blok: {len(u['blok'])}\n"
            f"Yuborilgan javoblar: {u.get('soni', 0)}"
        )
    if b == "/stat":
        qatorlar = [f"{k}: {v} ta" for k, v in sorted(u["stat_kun"].items())[-7:]]
        return "Oxirgi 7 kun:\n" + ("\n".join(qatorlar) or "Ma'lumot yo'q.")
    if b == "/qosh" and not q:
        qoshish[uid] = {}
        return "1-qadam: kalit so'zlarni vergul bilan yozing. Bekor qilish: /bekor"
    if b == "/qosh" and "=" in q:
        k, _, j = q.partition("=")
        if k.strip() and j.strip(" |"):
            u["qoidalar"].insert(0, [k.strip(), j.strip()])
            saqla()
            return "Qoida qo'shildi."
        return "Namuna: /qosh salom, slm = Salom."
    if b == "/royxat":
        return "Qoidalar:\n" + ("\n".join(f"{i}. {k} = {j}" for i, (k, j) in enumerate(u["qoidalar"], 1)) or "Bo'sh.")
    if b == "/ochir" and q.isdecimal() and 1 <= int(q) <= len(u["qoidalar"]):
        old = u["qoidalar"].pop(int(q) - 1)
        saqla()
        return f"O'chirildi: {old[0]}"
    if b == "/shablon" and "=" in q:
        nom, _, mat = q.partition("=")
        u["shablonlar"][nom.strip().lower()] = mat.strip()
        saqla()
        return "Shablon saqlandi."
    if b == "/shablonlar":
        return "Shablonlar:\n" + ("\n".join(f"{k}: {v}" for k, v in u["shablonlar"].items()) or "Shablon yo'q.")
    if b == "/shablon_ochir" and q.lower() in u["shablonlar"]:
        del u["shablonlar"][q.lower()]
        saqla()
        return "Shablon o'chirildi."
    if b in ("/vip", "/vip_ochir", "/blok", "/blok_ochir") and q.lstrip("-").isdigit():
        cid = int(q)
        royxat_nomi = "vip" if "vip" in b else "blok"
        if "ochir" in b:
            if cid in u[royxat_nomi]:
                u[royxat_nomi].remove(cid)
        elif cid not in u[royxat_nomi]:
            u[royxat_nomi].append(cid)
        saqla()
        return "Ro'yxat yangilandi."
    if b == "/band" and q:
        u["band"] = q
        saqla()
        return "Band rejimi yoqildi. O'chirish: /keldim"
    if b == "/keldim":
        u["band"] = ""
        saqla()
        return "Band rejimi o'chirildi."
    if b == "/tun":
        if q.lower() == "yoq":
            u["tun"] = []
        else:
            p = q.split()
            if len(p) == 2 and all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", x) for x in p):
                u["tun"] = p
            else:
                return "Namuna: /tun 23:00 07:00 yoki /tun yoq"
        saqla()
        return "Tungi rejim saqlandi."
    if b == "/media" and q:
        u["media_javob"] = "" if q.lower() == "yoq" else q
        saqla()
        return "Media javobi saqlandi."
    if b == "/xulosa":
        return "Oxirgi xabarlar:\n" + ("\n".join(kutayotgan.get(uid, [])[-20:]) or "Bo'sh.")
    return yordam_matn


def shaxsiy_xabar(x):
    chat = x["chat"]
    if chat["type"] != "private":
        return
    uid = chat["id"]
    matn = (x.get("text") or "").strip()

    # Egasi PIN-kodsiz to'g'ridan-to'g'ri kiradi
    if uid == OWNER_ID:
        if str(OWNER_ID) not in DB["users"]:
            DB["users"][str(OWNER_ID)] = yangi_foydalanuvchi()
            saqla()
        yubor(uid, buyruq(uid, matn), reply_markup=TUGMALAR)
        return

    # Ruxsat olgan oddiy foydalanuvchilar
    if str(uid) in DB["users"]:
        yubor(uid, buyruq(uid, matn), reply_markup=TUGMALAR)
        return

    # Yangi foydalanuvchilar uchun PIN bilan kirish
    now = time.time()
    if blok_vaqti.get(uid, 0) > now:
        yubor(uid, "Juda ko'p noto'g'ri urinish. Birozdan keyin urinib ko'ring.")
        return

    if matn.startswith("/kirish"):
        qismlar = matn.split()
        pin = qismlar[1] if len(qismlar) > 1 else ""
        if hash_pin(pin, DB["pin_salt"]) == DB["pin_hash"]:
            urinish.pop(uid, None)
            DB["users"][str(uid)] = yangi_foydalanuvchi()
            saqla()
            yubor(uid, "Kirish tasdiqlandi. Siz oddiy foydalanuvchi sifatida ulandingiz.\n\n" + YORDAM_USER, reply_markup=TUGMALAR)
        else:
            urinish[uid] = urinish.get(uid, 0) + 1
            if urinish[uid] >= 5:
                blok_vaqti[uid] = now + 300
                urinish[uid] = 0
                yubor(uid, "5 marta xato kod. 5 daqiqaga bloklandi.")
            else:
                yubor(uid, "PIN kod noto'g'ri. Namuna: /kirish 000111")
        return

    yubor(uid, "Botdan foydalanish uchun PIN-kod yuboring. Namuna: /kirish 000111")


def ulanishni_saqla(u):
    ruxsat = bool((u.get("rights") or {}).get("can_reply", u.get("can_reply")))
    ulanishlar[u["id"]] = (u["user"]["id"], u.get("is_enabled", True) and ruxsat)


def biznes_xabar(x):
    ulanish = x["business_connection_id"]
    if ulanish not in ulanishlar:
        ulanishni_saqla(api("getBusinessConnection", business_connection_id=ulanish))
    egasi, ruxsat = ulanishlar[ulanish]
    if str(egasi) not in DB["users"] or "sender_business_bot" in x:
        return

    u = DB["users"][str(egasi)]
    chat_id = x["chat"]["id"]
    if chat_id in u["blok"]:
        return

    kim = x.get("from", {})
    ism = x["chat"].get("first_name") or x["chat"].get("username") or str(chat_id)
    if kim.get("id") == egasi:
        ozim_yozgan[(egasi, chat_id)] = time.time()
        return
    if kim.get("is_bot"):
        return

    matn = x.get("text") or x.get("caption") or ""
    kutayotgan.setdefault(egasi, []).append(f"{datetime.now(TOSHKENT).strftime('%H:%M')} {ism}: {matn[:80] or '(media)'} [{chat_id}]")
    del kutayotgan[egasi][:-100]

    if bor(matn, u["shoshilinch"]):
        yubor(egasi, f"SHOSHILINCH: {ism} ({chat_id}): {matn[:500]}")

    if not u["yoniq"] or not ruxsat:
        return

    is_vip = chat_id in u["vip"]
    if not is_vip and time.time() - ozim_yozgan.get((egasi, chat_id), 0) < u["jimlik"] * 60:
        return

    if "text" not in x:
        javob = u["media_javob"]
        tur = "media"
    else:
        javob, tur = javob_tanla(u, matn, is_vip=is_vip)

    if not javob:
        return

    kutish = 10 if is_vip else (u["tanaffus"] * 60 if tur else 30)
    kalit = (egasi, chat_id, tur or tozala(matn))
    if time.time() - yuborilgan.get(kalit, 0) < kutish:
        return

    api("sendMessage", business_connection_id=ulanish, chat_id=chat_id, text=javob)
    yuborilgan[kalit] = time.time()
    stat_oshir(u)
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