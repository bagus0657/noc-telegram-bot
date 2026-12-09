# Bot NOC Telegram

Bot Telegram sederhana untuk membantu operasional NOC: mengecek konektivitas port perangkat, menyimpan daftar perangkat, dan menampilkan statusnya langsung dari chat.

Ditulis dengan **Python standard library** — tanpa dependensi eksternal, ringan, mudah dijalankan di server kecil.

## Fitur

- `/cek host:port` — cek port TCP (mis. `10.0.0.1:8291`)
- `/daftar` — daftar perangkat yang dipantau
- `/tambah nama host:port` — tambah perangkat
- `/hapus nama` — hapus perangkat
- `/status` — cek semua perangkat sekaligus
- `/id` — melihat ID chat/grup (untuk pendaftaran)

## Struktur berkas

```
bot.py             kode utama (polling Telegram + cek TCP)
requirements.txt   (kosong - hanya standard library)
.env.example       contoh konfigurasi
systemd/bot.service
perangkat.json     data perangkat (dibuat otomatis, tidak di-commit)
```

## Konfigurasi

```bash
cp .env.example .env
nano .env
```

Isi:

```ini
BOT_TOKEN=123456:ABC-DEF...
ALLOWED_CHATS=123456789,-1001234567890
DATA_FILE=perangkat.json
```

> `ALLOWED_CHATS` kosong = bot menerima semua chat (tidak disarankan).

## Menjalankan

```bash
set -a; . ./.env; set +a
python3 bot.py
```

## Systemd

```bash
sudo cp systemd/bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now bot-noc
```

## Contoh pemakaian

```
/cek 10.0.0.1:8291
/tambah edge-a 10.0.0.1:8291
/status
```

## Catatan keamanan

- **Jangan** commit file `.env` atau `perangkat.json` (sudah ada di `.gitignore`).
- Token bot hanya disimpan di `.env` atau environment systemd.
- Batasi `ALLOWED_CHATS` ke grup/kontak yang Anda percaya.
- Bot ini hanya membuka koneksi TCP keluar; tidak menyimpan kredensial perangkat.

## Lisensi

MIT
