"""Telegram "Chat Automation" uchun shaxsiy javob boti.
Hamma sozlash botning o'z chatida qilinadi. Qo'shimcha kutubxona kerak emas (Python 3.8+).
"""
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import random
import re
import secrets
import threading
import time
import urllib.request

TOKEN = "9156582254:AAHAeLopDX7hTjtC7MY3maSPHOgrjZH2_88"  # Xavfsizlik uchun keyin BotFather'da yangilang
ADMIN_ID = 8256467158

PAPKA = os.path.dirname(os.path.abspath(__file__))
FAYL = os.path.join(PAPKA, "sozlamalar.json")
TOSHKENT = timezone(timedelta(hours=5))

BOSHLANGICH = [
    ("shoshilinch, tezda, zudlik bilan, srochno", "Shoshilinch bo'lsa, iltimos, qo'ng'iroq qiling."),
    ("qayerdasan, qayerdasiz, qatdasan, qattasan", "Hozir javob bera olmayman, keyinroq yozaman."),
    ("nima qilyapsan, nima qilyapsiz, nima qivosan, bandmisan, bandmisiz",
     "Hozir biroz bandman, bo'shashim bilan yozaman. | Ishim bor edi, keyinroq yozaman."),
    ("telefon qil, qo'ng'iroq qil, tel qil", "Imkon bo'lishi bilan qo'ng'iroq qilaman."),
    ("uchrashamiz, ko'rishamizmi, chiqasanmi, kelasanmi, kelasizmi", "Aniq javobni keyinroq o'zim yozaman."),
    ("futbol, o'ynaymiz, o'ynaymizmi, o'ynaysanmi, fifa, pes, pesda", "O'yin bo'lsa gaplashamiz! Keyinroq yozaman."),
    ("dars, uy vazifa, uyga vazifa, vazifa", "Dars bo'yicha keyinroq ko'rib yozaman."),
    ("yordam", "Nima yordam kerakligini yozib qoldiring, ko'rishim bilan javob beraman."),
    ("tug'ilgan kuning, tug'ilgan kuningiz, tabriklayman", "Katta rahmat! Juda xursand bo'ldim."),
    ("yangi yil", "Rahmat! Sizni ham Yangi yil bilan!"),
    ("xayrli tun, yaxshi yotib turing", "Xayrli tun!"),
    ("xayrli tong", "Xayrli tong!"),
    ("qalaysan, qalaysiz, qales, yaxshimisan, yaxshimisiz, ishlar qalay, nima gap",
     "Yaxshi, rahmat! O'zingiz qalaysiz? | Zo'r, o'zingizda nima gaplar?"),
    ("assalomu alaykum, assalom, salom, slm", "Vaalaykum assalom! | Salom! Tez orada javob yozaman."),
    ("rahmat, raxmat", "Arzimaydi!"),
    ("xayr, ko'rishguncha, yaxshi qoling", "Xayr, yaxshi qoling!"),
]


def yangi_sozlama():
    return {
        "egasi": None,
        "yoniq": True,
        "qoidalar": [list(q) for q in BOSHLANGICH],
        "boshqa": "Xabaringizni oldim. Bo'shashim bilan javob beraman. (avtomatik javob)",
        "tun": ["23:00", "07:00"],
        "tunmatn": "Uxlayapman, ertalab yozaman.",
        "band": "",
        "shoshilinch": "shoshilinch, tezda, zudlik bilan, srochno",
        "jimlik": 15,
        "tanaffus": 60,
    }


S = yangi_sozlama()
parol = f"{secrets.randbelow(10**6):06d}"
urinish = 0
ulanishlar = {}
ozim_yozgan = {}
yuborilgan = {}
kutayotgan = []
soni = 0


def log(matn):
    print(matn, flush=True)


def yukla():
    if os.path.exists(FAYL):
        with open(FAYL, encoding="utf-8") as f:
            S.update(json.load(f))


def saqla():
    with open(FAYL + ".tmp", "w", encoding="utf-8") as f:
        json.dump(S, f, ensure_ascii=False, indent=2)
    os.replace(FAYL + ".tmp", FAYL)


def token():
    env_token = os.environ.get("BOT_TOKEN", "").strip()
    if env_token:
        return env_token
    yol = os.path.join(PAPKA, "token.txt")
    if os.path.exists(yol):
        with open(yol, encoding="utf-8-sig") as f:
            return f.read().strip()
    return TOKEN


def api(metod, **malumot):
    sorov = urllib.request.Request(
        f"https://api.telegram.org/bot{token()}/{metod}",
        data=json.dumps(malumot).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(sorov, timeout=60) as javob:
        return json.load(javob)["result"]


def tozala(matn):
    matn = matn.lower()
    for belgi in "‘’ʻʼ`":
        matn = matn.replace(belgi, "'")
    return " " + " ".join(re.findall(r"[\w']+", matn)) + " "


def sozlar(qator):
    return [tozala(s) for s in qator.split(",") if tozala(s).strip()]


def bor(matn, qator):
    toza = tozala(matn)
    return any(s in toza for s in sozlar(qator))


def kalit_javob(matn):
    for kalitlar, javoblar in S["qoidalar"]:
        if bor(matn, kalitlar):
            return random.choice([j.strip() for j in javoblar.split("|") if j.strip()])
    return None


def tunmi(hozir=None):
    if not S["tun"]:
        return False
    hozir = hozir or datetime.now(TOSHKENT).strftime("%H:%M")
    bosh, oxir = S["tun"]
    if bosh <= oxir:
        return bosh <= hozir < oxir
    return hozir >= bosh or hozir < oxir


def javob_tanla(matn):
    if S["band"]:
        return S["band"], "band"
    if tunmi():
        return S["tunmatn"], "tun"
    javob = kalit_javob(matn)
    if javob:
        return javob, None
    return S["boshqa"], "boshqa"


YORDAM = """Buyruqlar:
/on, /off - botni yoqish / o'chirish
/holat - hozirgi sozlamalar
/royxat - kalit so'zlar va javoblar
/qosh salom, slm = Salom! | Assalom!  (| tasodifiy variantlarni ajratadi)
/ochir 3 - 3-qoidani o'chirish
/boshqa matn - kalit topilmaganda (/boshqa yoq - jim)
/band Darsdaman - hammaga shu javob
/keldim - band rejimini o'chirish
/tun 23:00 07:00 yoki /tun yoq
/tunmatn matn - tungi javob
/shoshilinch so'z1, so'z2 - xabarnoma so'zlari
/jimlik 15 - siz yozgan chatda necha daqiqa jim tursin
/tanaffus 60 - umumiy javob oralig'i (daqiqa)
/sinov salom - javobni tekshirish
/xulosa - javob kutayotgan xabarlar
/tiklash ha - boshlang'ich sozlamalar"""

QOLLANMA = """Assalomu alaykum! Men Chat Automation orqali sizning nomingizdan javob beraman.

QOIDALAR:
1. Meni faqat egam boshqaradi.
2. Kalit so'z to'liq so'z sifatida qidiriladi: "salom" kaliti "salomlar"ga mos kelmaydi.
3. Katta-kichik harf farqi yo'q.
4. Ustunlik: /band, keyin tungi rejim, keyin kalit so'zlar, oxirida umumiy javob. Kalitli shoshilinch xabar bundan mustasno.
5. Bir nechta qoida mos kelsa, ro'yxatda yuqorida turgani ishlaydi.
6. O'zingiz yozgan chatda men vaqtincha jim turaman (/jimlik).
7. Rasm, stiker va ovozli xabarga javob bermayman.

YANGI JAVOB QO'SHISH:
/qosh ni bosing, men so'rab boraman. Yoki bir qatorda:
/qosh kino, kinoga = Boramiz! | Keyinroq aytaman
(kalitlar vergul bilan, = dan keyin javob, | tasodifiy variantlarni ajratadi)

"""

NAMUNA = {
    "/boshqa": "/boshqa Hozir bandman, keyinroq yozaman\n/boshqa yoq  (javob bermaslik)",
    "/band": "/band Darsdaman, 14:00 dan keyin yozaman",
    "/tun": "/tun 23:00 07:00\n/tun yoq",
    "/tunmatn": "/tunmatn Uxlayapman, ertalab yozaman",
    "/shoshilinch": "/shoshilinch shoshilinch, tezda, yordam ber",
    "/jimlik": "/jimlik 15  (daqiqa)",
    "/tanaffus": "/tanaffus 60  (daqiqa)",
    "/sinov": "/sinov salom",
    "/ochir": "/ochir 3  (raqamni /royxat dan oling)",
    "/tiklash": "/tiklash ha  (hamma sozlamalar o'chadi)",
}

qoshish = {}

TUGMALAR = {
    "keyboard": [["/qosh", "/start"], ["/on", "/off"], ["/holat", "/royxat"], ["/xulosa", "/yordam"]],
    "resize_keyboard": True,
}


def buyruq(matn):
    qism = matn.split(maxsplit=1)
    if not qism:
        return YORDAM
    b = qism[0].lower()
    q = qism[1].strip() if len(qism) > 1 else ""

    if b == "/bekor":
        qoshish.clear()
        return "Bekor qilindi."
    if qoshish and not b.startswith("/"):
        if "kalit" not in qoshish:
            if not sozlar(matn) or "=" in matn:
                return "Faqat kalit so'zlarni yozing. Namuna: kino, kinoga"
            qoshish["kalit"] = matn.strip()
            return (
                "2-qadam: javobni yozing.\nNamuna: Boramiz!\n"
                "Bir nechta variant: Boramiz! | Keyinroq aytaman"
            )
        if not matn.strip(" |"):
            return "Javob bo'sh bo'lmasin. Namuna: Boramiz!"
        kalit = qoshish["kalit"]
        S["qoidalar"].insert(0, [kalit, matn.strip()])
        qoshish.clear()
        saqla()
        return f"Qo'shildi:\n{kalit} = {matn.strip()}\n\nTekshirish: /sinov {kalit.split(',')[0]}"
    qoshish.clear()

    if b == "/start":
        return QOLLANMA + YORDAM
    if b == "/qosh" and not q:
        qoshish["boshlandi"] = True
        return (
            "1-qadam: kalit so'zlarni vergul bilan yozing.\nNamuna: kino, kinoga\n"
            "Bekor qilish: /bekor"
        )
    if b in NAMUNA and not q:
        return "Shunday yozing:\n" + NAMUNA[b]

    if b in ("/on", "/off"):
        S["yoniq"] = b == "/on"
        natija = "Bot yoqildi." if S["yoniq"] else "Bot o'chirildi."
    elif b == "/holat":
        tun = " - ".join(S["tun"]) if S["tun"] else "o‘chiq"
        return (
            f"Bot: {'yoniq' if S['yoniq'] else 'o‘chiq'}\nBand: {S['band'] or 'yo‘q'}\n"
            f"Tungi rejim: {tun}\nTungi javob: {S['tunmatn']}\nBoshqa javob: {S['boshqa'] or 'jim'}\n"
            f"Shoshilinch: {S['shoshilinch']}\nJimlik: {S['jimlik']} daqiqa\n"
            f"Tanaffus: {S['tanaffus']} daqiqa\nYuborilgan javoblar: {soni}"
        )
    elif b == "/royxat":
        return "\n".join(f"{i}. {k} = {j}" for i, (k, j) in enumerate(S["qoidalar"], 1)) or "Ro'yxat bo'sh."
    elif b == "/qosh":
        kalit, _, javob = q.partition("=")
        if not sozlar(kalit) or not javob.strip(" |"):
            return "Namuna: /qosh salom, slm = Salom! | Assalom!"
        S["qoidalar"].insert(0, [kalit.strip(), javob.strip()])
        natija = "Qo'shildi (1-o'rinda, birinchi tekshiriladi)."
    elif b == "/ochir":
        if not q.isdecimal() or not 1 <= int(q) <= len(S["qoidalar"]):
            return "Raqamni /royxat dan oling. Namuna: /ochir 3"
        natija = "O'chirildi: " + S["qoidalar"].pop(int(q) - 1)[0]
    elif b == "/boshqa" and q:
        S["boshqa"] = "" if q.lower() == "yoq" else q
        natija = "Saqlandi."
    elif b == "/band" and q:
        S["band"] = q
        natija = "Band rejimi yoqildi. O'chirish: /keldim"
    elif b == "/keldim":
        S["band"] = ""
        natija = "Band rejimi o'chirildi."
    elif b == "/tun":
        vaqtlar = q.split()
        if q.lower() == "yoq":
            S["tun"] = []
        elif len(vaqtlar) == 2 and all(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v) for v in vaqtlar):
            S["tun"] = vaqtlar
        else:
            return "Namuna: /tun 23:00 07:00 yoki /tun yoq"
        natija = "Saqlandi."
    elif b == "/tunmatn" and q:
        S["tunmatn"] = q
        natija = "Saqlandi."
    elif b == "/shoshilinch" and q:
        S["shoshilinch"] = q
        natija = "Saqlandi."
    elif b in ("/jimlik", "/tanaffus"):
        if not q.isdecimal() or int(q) > 1440:
            return f"Namuna: {b} 15 (0 dan 1440 gacha)"
        S[b[1:]] = int(q)
        natija = "Saqlandi."
    elif b == "/sinov" and q:
        javob, tur = javob_tanla(q)
        return f"Javob: {javob or '(jim)'}" + (f"\nRejim: {tur}" if tur else "")
    elif b == "/xulosa":
        return "\n".join(kutayotgan[-20:]) or "Javob kutayotgan xabar yo'q."
    elif b == "/tiklash" and q.lower() == "ha":
        egasi = S["egasi"]
        S.clear()
        S.update(yangi_sozlama(), egasi=egasi)
        natija = "Boshlang'ich sozlamalar tiklandi."
    else:
        return YORDAM
    saqla()
    return natija


def yubor(chat, matn, **qoshimcha):
    for i in range(0, len(matn), 4000):
        api("sendMessage", chat_id=chat, text=matn[i:i + 4000], **qoshimcha)


def shaxsiy_xabar(x):
    global urinish
    chat, matn = x["chat"], x.get("text", "")
    if chat["type"] != "private":
        return
    if S["egasi"] is None:
        if matn.startswith("/start"):
            yubor(
                chat["id"],
                "Bu shaxsiy javob boti. Egasi bo'lsangiz, dastur ekranidagi kodni yuboring.\n"
                "Namuna: /kirish 123456",
            )
        if urinish < 10 and matn.startswith("/kirish"):
            urinish += 1
            if matn.split()[1:] == [parol]:
                S["egasi"] = chat["id"]
                saqla()
                ulanishlar.clear()
                yubor(chat["id"], "Siz egasi sifatida saqlandingiz.\n\n" + QOLLANMA + YORDAM, reply_markup=TUGMALAR)
        return
    if chat["id"] == S["egasi"]:
        yubor(chat["id"], buyruq(matn), reply_markup=TUGMALAR)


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

    chat, kim = x["chat"]["id"], x.get("from", {})
    ism = x["chat"].get("first_name") or x["chat"].get("username") or str(chat)
    if kim.get("id") == egasi:
        ozim_yozgan[chat] = time.time()
        kutayotgan[:] = [k for k in kutayotgan if not k.endswith(f"[{chat}]")]
        return
    if kim.get("is_bot"):
        return

    matn = x.get("text") or x.get("caption") or ""
    soat = datetime.now(TOSHKENT).strftime("%H:%M")
    kutayotgan.append(f"{soat} {ism}: {matn[:80] or '(media)'} [{chat}]")
    del kutayotgan[:-100]

    shosh = bor(matn, S["shoshilinch"])
    if shosh:
        yubor(egasi, f"SHOSHILINCH! {ism}: {matn[:500]}")
    if not S["yoniq"] or not ruxsat or "text" not in x:
        return
    if time.time() - ozim_yozgan.get(chat, 0) < S["jimlik"] * 60:
        return

    if shosh and kalit_javob(matn):
        javob, tur = kalit_javob(matn), None
    else:
        javob, tur = javob_tanla(matn)
    if not javob:
        return
    kutish = S["tanaffus"] * 60 if tur else 30
    kalit = (chat, tur or tozala(matn))
    if time.time() - yuborilgan.get(kalit, 0) < kutish:
        return
    api("sendMessage", business_connection_id=ulanish, chat_id=chat, text=javob)
    yuborilgan[kalit] = time.time()
    soni += 1


class SoglikHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


def serverni_ishga_tushir():
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), SoglikHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log(f"HTTP port {port} da tinglanmoqda.")


def egasini_aniqla():
    env_admin = os.environ.get("ADMIN_ID", "").strip()
    admin_id = int(env_admin) if env_admin.isdigit() else ADMIN_ID
    if admin_id:
        S["egasi"] = admin_id
        saqla()
        try:
            yubor(admin_id, "Bot ishga tushdi va siz egasi sifatida ulandingiz.", reply_markup=TUGMALAR)
        except Exception as xato:
            log(f"Adminga xabar yuborilmadi: {xato}")


def main():
    yukla()
    egasini_aniqla()
    serverni_ishga_tushir()
    log("Bot ishga tushdi.")
    if S["egasi"] is None:
        log(f"Botingiz chatiga shuni yuboring:  /kirish {parol}")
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
        except Exception as xato:
            log(f"Ulanishda xato: {xato}")
            time.sleep(5)


if __name__ == "__main__":
    main()