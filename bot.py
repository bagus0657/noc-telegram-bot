#!/usr/bin/env python3
"""Bot Telegram sederhana untuk operasional NOC.

Fitur:
  /start   - sambutan
  /id      - lihat ID chat/grup
  /help    - daftar perintah
  /cek     - cek port TCP sebuah host (host:port)
  /status  - ringkasan perangkat yang dipantau
  /daftar  - daftar perangkat
  /tambah  - tambah perangkat (nama host:port)
  /hapus   - hapus perangkat

Konfigurasi lewat variabel lingkungan (lihat .env.example).
Tidak ada kredensial perangkat yang disimpan di kode.
"""

import json
import logging
import os
import socket
import time
import urllib.parse
import urllib.request

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("noc-bot")

TOKEN = os.environ.get("BOT_TOKEN", "")
ALLOWED = [x.strip() for x in os.environ.get("ALLOWED_CHATS", "").split(",") if x.strip()]
DATA_FILE = os.environ.get("DATA_FILE", "perangkat.json")
API = "https://api.telegram.org/bot%s/"

BANTUAN = """<b>Bot NOC</b>

/start  - mulai
/id     - ID chat ini
/help   - bantuan
/cek &lt;host:port&gt; - cek koneksi TCP
/status - ringkasan perangkat
/daftar - daftar perangkat
/tambah &lt;nama&gt; &lt;host:port&gt; - tambah perangkat
/hapus &lt;nama&gt; - hapus perangkat
"""


def api(method, **params):
    url = API % TOKEN + method
    data = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None}).encode()
    with urllib.request.urlopen(url, data=data, timeout=60) as r:
        return json.loads(r.read().decode())


def kirim(chat_id, teks):
    for i in range(0, len(teks), 3500):
        bagian = teks[i:i + 3500]
        try:
            api("sendMessage", chat_id=chat_id, text=bagian, parse_mode="HTML",
                disable_web_page_preview="true")
        except Exception as e:
            log.warning("gagal kirim: %s", e)


def muat():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def simpan(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def cek_tcp(target):
    host, _, port = target.partition(":")
    if not host or not port.isdigit():
        return False, "format harus host:port"
    mulai = time.time()
    try:
        s = socket.create_connection((host, int(port)), timeout=4)
        s.close()
        return True, "%.0f ms" % ((time.time() - mulai) * 1000)
    except Exception as e:
        return False, type(e).__name__


def tangani(msg):
    chat = msg.get("chat", {}).get("id")
    teks = (msg.get("text") or "").strip()
    if not teks:
        return
    if ALLOWED and str(chat) not in ALLOWED:
        kirim(chat, "Chat ini belum terdaftar. ID: <code>%s</code>" % chat)
        return

    bagian = teks.split()
    cmd = bagian[0].split("@")[0].lower()
    data = muat()

    if cmd in ("/start", "/help"):
        kirim(chat, BANTUAN)
    elif cmd == "/id":
        kirim(chat, "ID chat: <code>%s</code>" % chat)
    elif cmd == "/cek":
        if len(bagian) < 2:
            kirim(chat, "Format: <code>/cek host:port</code>")
            return
        ok, info = cek_tcp(bagian[1])
        kirim(chat, ("<b>%s</b>\n%s" % (bagian[1], "TERBUKA (" + info + ")" if ok else "TERTUTUP (" + info + ")")))
    elif cmd == "/daftar":
        if not data:
            kirim(chat, "Belum ada perangkat.")
            return
        baris = ["<b>Perangkat</b>"]
        for nama, target in sorted(data.items()):
            baris.append("• <code>%s</code> → %s" % (nama, target))
        kirim(chat, "\n".join(baris))
    elif cmd == "/tambah":
        if len(bagian) < 3:
            kirim(chat, "Format: <code>/tambah nama host:port</code>")
            return
        nama, target = bagian[1], bagian[2]
        data[nama] = target
        simpan(data)
        kirim(chat, "Ditambahkan: <code>%s</code> → %s" % (nama, target))
    elif cmd == "/hapus":
        if len(bagian) < 2:
            kirim(chat, "Format: <code>/hapus nama</code>")
            return
        nama = bagian[1]
        if data.pop(nama, None) is None:
            kirim(chat, "Tidak ditemukan: %s" % nama)
        else:
            simpan(data)
            kirim(chat, "Dihapus: %s" % nama)
    elif cmd == "/status":
        if not data:
            kirim(chat, "Belum ada perangkat.")
            return
        baris = ["<b>Status perangkat</b>"]
        for nama, target in sorted(data.items()):
            ok, info = cek_tcp(target)
            baris.append("%s <code>%s</code> (%s)" % ("🟢" if ok else "🔴", nama, info))
        kirim(chat, "\n".join(baris))
    else:
        kirim(chat, "Perintah tidak dikenal. /help")


def main():
    if not TOKEN:
        raise SystemExit("BOT_TOKEN belum diisi (lihat .env.example)")
    offset = 0
    log.info("bot jalan...")
    while True:
        try:
            hasil = api("getUpdates", offset=offset, timeout=50)
            for upd in hasil.get("result", []):
                offset = upd["update_id"] + 1
                pesan = upd.get("message") or {}
                if pesan:
                    tangani(pesan)
        except Exception as e:
            log.warning("polling error: %s", e)
            time.sleep(5)


if __name__ == "__main__":
    main()
