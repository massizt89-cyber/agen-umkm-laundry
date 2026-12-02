#!/usr/bin/env python3
"""Server penghubung: WAHA -> responder -> WAHA.

Cara kerja (satu pesan pelanggan):
  1. WAHA menerima pesan WhatsApp, lalu mengirim webhook (POST) ke alamat
     /webhook di server ini.
  2. Server ini membaca pesan, lalu bertanya ke responder.jawab():
     "pesan ini dijawab apa, dari data toko?"
  3. Jawabannya dikirim balik ke pelanggan lewat WAHA (POST /api/sendText).

File ini TIDAK berisi logika jawaban — semua jawaban ada di responder.py.
Jadi kalau mau mengubah cara menjawab, ubah responder.py, bukan file ini.

Menjalankan (di laptop, untuk belajar):
  1. Salin .env.example jadi .env, isi ZAI_API_KEY dan WAHA_API_KEY.
  2. Jalankan:  python bot.py
  3. Server jalan di http://localhost:8000
     Buka di browser: harus muncul tulisan "Bot laundry jalan."
  4. Atur webhook WAHA ke http://host.docker.internal:8000/webhook
     (lihat INSTALL.md Tahap 4 untuk caranya).

Tidak butuh library tambahan — hanya Python standar (http.server).
"""
import json
import os
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import responder


def muat_env(nama_file=".env"):
    """Baca file .env (baris KEY=VALUE) ke environment, tanpa menimpa
    yang sudah ada. Cara ini supaya kunci API cukup ditulis sekali di .env,
    tidak pernah ditulis di kode."""
    jalan = os.path.join(os.path.dirname(os.path.abspath(__file__)), nama_file)
    if not os.path.exists(jalan):
        return
    with open(jalan, encoding="utf-8") as f:
        for baris in f:
            baris = baris.strip()
            if not baris or baris.startswith("#") or "=" not in baris:
                continue
            kunci, nilai = baris.split("=", 1)
            kunci, nilai = kunci.strip(), nilai.strip().strip('"').strip("'")
            os.environ.setdefault(kunci, nilai)


muat_env()

FOLDER = os.path.dirname(os.path.abspath(__file__))
WAHA_URL = os.environ.get("WAHA_URL", "http://localhost:3000").rstrip("/")
WAHA_API_KEY = os.environ.get("WAHA_API_KEY", "").strip()
SESI = os.environ.get("WAHA_SESSION", "default").strip() or "default"
PORT = int(os.environ.get("PORT", "8000"))


def kirim_wa(chat_id, teks):
    """Kirim satu pesan teks lewat WAHA.

    Endpoint resmi WAHA: POST /api/sendText
    Header: X-Api-Key (kunci API WAHA)
    Isi: {"session": "default", "chatId": "62812...@c.us", "text": "..."}
    Mengembalikan kode HTTP (200 = terkirim), atau None kalau gagal.
    """
    url = WAHA_URL + "/api/sendText"
    isi = {"session": SESI, "chatId": chat_id, "text": teks}
    req = urllib.request.Request(
        url, data=json.dumps(isi).encode("utf-8"), method="POST"
    )
    req.add_header("Content-Type", "application/json")
    if WAHA_API_KEY:
        req.add_header("X-Api-Key", WAHA_API_KEY)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        print(f"[WAHA] HTTP {e.code} saat kirim ke {chat_id}")
        return None
    except Exception as e:
        print(f"[WAHA] gagal kirim ke {chat_id}: {e}")
        return None


class Handler(BaseHTTPRequestHandler):
    """Menerima webhook dari WAHA."""

    def _balas(self, kode, teks):
        data = teks.encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        # Cek cepat di browser: kalau muncul tulisan ini, server jalan.
        self._balas(200, "Bot laundry jalan. Kirim webhook WAHA ke /webhook")

    def do_POST(self):
        if self.path != "/webhook":
            self._balas(404, "Alamat tidak dikenal. Webhook WAHA ke /webhook")
            return
        panjang = int(self.headers.get("Content-Length", 0) or 0)
        try:
            data = json.loads(self.rfile.read(panjang) or b"{}")
        except json.JSONDecodeError:
            self._balas(400, "Isi bukan JSON")
            return

        # WAHA hanya meneruskan pesan di sini kalau event-nya "message".
        if data.get("event") != "message":
            self._balas(200, "OK (bukan pesan, diabaikan)")
            return
        payload = data.get("payload", {})

        # Pesan dari bot sendiri (fromMe) jangan dibalas — nanti berputar.
        if payload.get("fromMe"):
            self._balas(200, "OK (pesan sendiri, diabaikan)")
            return

        # Pesan grup (ada "participant") diabaikan — agen ini hanya untuk
        # chat 1 lawan 1 dengan pelanggan.
        if payload.get("participant"):
            self._balas(200, "OK (pesan grup, diabaikan)")
            return

        isi = (payload.get("body") or "").strip()
        pengirim = payload.get("from", "")
        if not isi or not pengirim:
            self._balas(200, "OK (pesan kosong, diabaikan)")
            return

        jawaban, aksi = responder.jawab(isi, FOLDER, pengirim)
        print(f"[{aksi}] dari {pengirim}: {isi!r} -> {jawaban[:80]!r}")
        kirim_wa(pengirim, jawaban)
        self._balas(200, "OK")

    def log_message(self, fmt, *args):
        # Diamkan log bawaan http.server supaya layar tetap bersih.
        pass


if __name__ == "__main__":
    print("Bot laundry jalan di http://localhost:" + str(PORT))
    print("Webhook WAHA: http://localhost:" + str(PORT) + "/webhook")
    print("Tekan Ctrl+C untuk berhenti.")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
