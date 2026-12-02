# Starter Kit — Agen WhatsApp Laundry UMKM

Kit instalasi NYATA (bukan demo tampilan): program beneran yang bisa
diinstal, dijalankan, dan dipelajari langkah demi langkah. Laundry contoh:
**Laundry Bersih Kinclong** (fiktif — ganti dengan data toko asli saat
dipakai untuk klien sungguhan).

## Mulai dari sini

Baca **`INSTALL.md`** — panduan langkah-demi-langkah dari NOL
(bahan, Docker + WAHA + QR, script penghubung, simulasi, sampai VPS).

## Isi folder

| File | Apa isinya |
|---|---|
| `INSTALL.md` | Panduan instalasi + penjelasan alur (baca ini dulu) |
| `bot.py` | Server penghubung: terima webhook WAHA → jawab → kirim balik |
| `responder.py` | Logika penjawab (harga, status nota, order, FAQ, handover, AI) |
| `test_simulasi.py` | Uji 12 pesan contoh TANPA WhatsApp — jalankan dulu sebelum QR |
| `data-toko.json` | Data toko contoh: harga, jam buka, FAQ, antar-jemput |
| `orders.csv` | Daftar order contoh (A-1042 selesai, A-1043 dicuci, A-1044 diambil) |
| `.env.example` | Contoh pengaturan — salin jadi `.env`, isi kuncimu sendiri |
| `Dockerfile` | Untuk menjalankan bot di Docker (Tahap 5 — VPS) |
| `docker-compose.yml` | Menjalankan WAHA + bot sekaligus (Tahap 5 — VPS) |
| `hasil-test-simulasi.md` | Hasil uji simulasi yang sudah dijalankan di sini |

## Cara kerja singkat

```
Pelanggan (WhatsApp)
   | pesan
   v
WAHA (Docker, port 3000) — penghubung WhatsApp
   | webhook POST /webhook
   v
bot.py (Python, port 8000) — server penghubung
   | tanya jawaban
   v
responder.py — 1) aturan dari data toko, 2) kalau belum bisa: AI (GLM),
               3) kalau AI tidak tahu / tidak ada kunci: handover ke manusia
   | jawaban
   v
bot.py -> WAHA POST /api/sendText -> pelanggan (WhatsApp)
   | order baru dicatat ke orders.csv, handover dicatat ke handover.log
```

## Aturan keras kit ini

- **Jangan mengarang.** Kalau jawaban tidak ada di data toko → handover.
- **Kunci API tidak pernah ditulis di kode.** Baca dari file `.env`
  (environment variable `ZAI_API_KEY` / `WAHA_API_KEY`).
- **Latihan pakai nomor cadangan**, jangan nomor toko utama / nomor pribadi.
- **WAHA itu penghubung tidak resmi** (membungkus WhatsApp Web, bukan API
  resmi Meta). Untuk klien yang sudah ramai, pindah ke jalur resmi
  (WhatsApp Business API) — lihat INSTALL.md Tahap 5.
- Panggilan AI live (GLM) **belum diuji** di kit ini — hanya bentuk
  request-nya yang disalin dari helper yang sudah terbukti. Uji saat
  menjalankan simulasi dengan kunci API sendiri (INSTALL.md Tahap 3).
