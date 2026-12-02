# INSTALL.md — Pasang Agen WhatsApp Laundry, Langkah demi Langkah

Panduan ini untuk pemula yang laptopnya Windows dan belum pernah memasang
apa pun seperti ini. Ikuti tahap demi tahap, JANGAN loncat. Setiap tahap
menjelaskan: apa yang diketik/diklik, apa yang seharusnya terlihat kalau
berhasil, dan apa yang dilakukan kalau gagal.

Perkiraan waktu: Tahap 1–3 sekitar 1–2 jam (sekali saja). Tahap 4 sekitar
30 menit per toko. Tahap 5 sekitar 1 jam (saat sudah ada klien bayar).

> **Yang paling penting sebelum mulai:** pakai **nomor WhatsApp CADANGAN**
> untuk latihan — nomor kedua, atau nomor HP lama yang masih aktif. JANGAN
> pakai nomor toko utama atau nomor pribadi utama sebelum kamu paham
> betul cara kerjanya. Kenapa: WAHA itu penghubung tidak resmi (membungkus
> WhatsApp Web, bukan API resmi Meta). Risikonya kecil untuk latihan
> volume rendah, tapi jangan pertaruhkan nomor utama di awal.

---

## Cara kerja agen ini (baca dulu, 5 menit)

Satu pesan pelanggan mengalir seperti ini:

```text
Pelanggan (WhatsApp)
    | 1. kirim pesan, mis. "berapa harga cuci kiloan?"
    v
WAHA (Docker, port 3000) — penghubung WhatsApp
    | 2. WAHA meneruskan pesan lewat webhook POST /webhook
    v
bot.py (Python, port 8000) — server penghubung
    | 3. bot.py bertanya ke responder.py: "pesan ini dijawab apa?"
    v
responder.py — memutuskan jawaban, urutannya:
    a. Aturan dari data toko (harga, jam buka, status nota, FAQ, order)
    b. Kalau belum bisa dijawab -> tanya AI (GLM) DENGAN data toko
    c. Kalau AI tidak tahu / tidak ada kunci -> handover ke manusia
    | 4. jawaban kembali ke bot.py
    v
bot.py -> WAHA POST /api/sendText -> pelanggan (WhatsApp)
    | 5. order baru dicatat ke orders.csv,
    |    permintaan handover dicatat ke handover.log
```

**Alur order baru** (contoh: "saya mau cuci 3 kg, nama Budi"):

```text
Pesan masuk -> ada kata "mau cuci" + ada "3 kg" + ada "nama Budi"
  -> hitung harga dari data toko (3 kg x Rp7.000 = Rp21.000)
  -> buat nota baru (A-1045)
  -> simpan ke orders.csv (status: menunggu)
  -> balas konfirmasi + nomor nota ke pelanggan
```

**Alur handover** (pelanggan butuh manusia):

```text
Pesan masuk -> minta manusia / nota tidak ketemu / pertanyaan di luar data
  -> catat ke handover.log (jam, nomor pengirim, isi pesan)
  -> balas: "saya teruskan ke pemilik ya"
  -> PEMILIK membaca handover.log dan membalas sendiri dari HP-nya
```

**Kata-kata untuk menjelaskan ke klien** (versi pendek — versi lengkap ada
di `Panduan-Jualan-Agen-UMKM.md`):
> "Di nomor WhatsApp toko Bapak/Ibu dipasang penjawab otomatis. Pelanggan
> tanya harga, tanya status cucian, atau mau order — langsung dibalas
> dalam hitungan detik, 24 jam. Jawabannya saya atur dari daftar harga dan
> info toko Bapak/Ibu sendiri, jadi tidak ngarang. Kalau ada yang di luar
> itu, langsung diteruskan ke Bapak/Ibu. Jalannya di server sewaan yang
> nyala 24 jam; laptop saya cuma buat pasang awalnya."

---

## Tahap 1 — Bahan yang dibutuhkan

Siapkan dulu semua ini sebelum mengetik apa pun:

| No | Bahan | Keterangan |
|----|-------|-----------|
| 1 | Laptop Windows (Windows 10/11) | RAM minimal 4 GB, ruang kosong minimal 10 GB |
| 2 | HP + nomor WhatsApp cadangan | Nomor kedua / HP lama. JANGAN nomor utama (lihat peringatan di atas) |
| 3 | Akun Google | Untuk Google Sheets nanti (tahap lanjut) — sekarang belum dipakai |
| 4 | API key Z.ai (GLM) | Sudah ada. Kalau perlu buat baru: login di https://z.ai/manage-apikey/apikey-list lalu "Create a new API key". Simpan kuncinya baik-baik, jangan dibagikan |
| 5 | Folder kit ini | `agen-umkm-laundry` — semua file sudah ada di dalamnya |

**Periksa dulu:** buka PowerShell (klik kanan tombol Start → "Windows
PowerShell") dan ketik:

```powershell
python --version
```

- Kalau muncul `Python 3.12.x` (atau 3.10 ke atas): lanjut ke Tahap 2.
- Kalau muncul error "python tidak dikenali": Python belum terpasang.
  Unduh dari python.org (cari "Download Python"), jalankan installer,
  dan **CENTANG "Add Python to PATH"** sebelum klik Install. Setelah
  itu tutup PowerShell, buka lagi, ulangi `python --version`.

---

## Tahap 2 — Install Docker Desktop + jalankan WAHA + pairing QR

### 2a. Install Docker Desktop

1. Unduh Docker Desktop dari situs resmi Docker (cari "Docker Desktop"
   di mesin pencari, pastikan alamatnya docker.com).
2. Jalankan installer, ikuti saja bawaannya, lalu restart laptop kalau diminta.
3. Buka Docker Desktop, tunggu sampai statusnya "Running" (ikon paus di
   pojok kanan bawah tidak lagi berputar).

**Yang seharusnya terlihat:** di PowerShell, ketik:

```powershell
docker --version
```

Harus muncul mis. `Docker version 27.x.x`. Kalau muncul error "docker
tidak dikenali": Docker Desktop belum jalan — buka aplikasinya dulu dan
tunggu sampai Running, lalu ulangi.

### 2b. Unduh image WAHA (perintah terverifikasi dari dokumen resmi WAHA)

Di PowerShell, ketik:

```powershell
docker pull devlikeapro/waha
```

Tunggu sampai selesai (unduhan pertama ±500 MB, butuh beberapa menit).
**Yang seharusnya terlihat:** baris terakhir `Status: Downloaded newer image
for devlikeapro/waha:latest`.

> Sumber perintah: dokumentasi resmi WAHA,
> https://waha.devlike.pro/docs/overview/quick-start/ — image
> `devlikeapro/waha` (versi Core, gratis). Ada juga `devlikeapro/waha-plus`
> (berbayar) — JANGAN dipakai, kita pakai yang gratis.

### 2c. Buat kredensial WAHA

Masih di PowerShell, masuk ke folder kit dulu, lalu buat kredensial:

```powershell
cd C:\Users\NAMAMU\agen-umkm-laundry
docker run --rm -v "${PWD}:/app/env" devlikeapro/waha init-waha /app/env
```

(Penjelasan: perintah ini menyuruh WAHA membuat file `.env` berisi
username/password dashboard dan kunci API. `${PWD}` artinya "folder ini".)

**Yang seharusnya terlihat:**

```text
Credentials generated.
Dashboard and Swagger:
  - Username: admin
  - Password: 11111111111111111111111111111111
API key:
  - 00000000000000000000000000000000
```

Catat password dan API key itu — atau buka saja file `.env` yang baru
dibuat di folder kit. **Jangan bagikan file ini ke siapa pun.**

Kalau pakai Command Prompt (cmd) biasa, bukan PowerShell, ganti
`"${PWD}"` dengan `"%cd%"`.

### 2d. Jalankan WAHA

```powershell
docker run -it --env-file "${PWD}/.env" -v "${PWD}/sessions:/app/.sessions" --rm -p 3000:3000 --name waha devlikeapro/waha
```

(Penjelasan: `-p 3000:3000` membuka WAHA di port 3000; `-v .../sessions`
menyimpan sesi WhatsApp supaya tidak hilang kalau container dimatikan;
`--rm` menghapus container saat berhenti — sesinya tetap aman karena
tersimpan di folder `sessions`.)

**Yang seharusnya terlihat:** banyak baris log, dan tidak ada tulisan
error merah. Biarkan jendela PowerShell ini TERBUKA — kalau ditutup,
WAHA berhenti. (Untuk jalan di latar belakang nanti, lihat Tahap 5.)

> Perintah di atas untuk latihan awal, sesuai dokumen resmi WAHA
> (dokumen resminya sendiri menulis perintah ini "hanya untuk percobaan
> awal, bukan untuk produksi"). Untuk klien bayar, pakai cara Tahap 5.

### 2e. Buka dashboard + start sesi

1. Buka browser, pergi ke **http://localhost:3000/dashboard**
2. Login dengan username `admin` dan password dari langkah 2c.
3. Setelah login, dashboard minta API key — isi dengan API key dari
   langkah 2c.
4. Cari sesi bernama **default** (statusnya `STOPPED`), klik **Start**.

### 2f. Scan QR — LANGKAH INI HANYA BISA DILAKUKAN PEMILIK SENDIRI

1. Tunggu sampai status sesi berubah menjadi `SCAN_QR`, lalu klik ikon
   kamera — muncul kode QR di layar.
2. Di HP (yang nomor cadangannya dipakai), buka WhatsApp →
   **Pengaturan → Perangkat Tertaut → Tautkan Perangkat** → scan QR itu.
3. Tunggu beberapa detik sampai status berubah menjadi `WORKING`.

**Yang seharusnya terlihat:** status sesi `WORKING` di dashboard.
Artinya nomor WhatsApp cadanganmu sudah terhubung ke WAHA.

**Kalau gagal:**
- Muncul tulisan "Click to reload QR": klik **Stop** pada sesi, lalu
  **Start** lagi, scan QR yang baru.
- Status tidak berubah setelah scan: pastikan HP dan laptop terhubung
  internet, lalu ulangi dari langkah 2e.
- Dashboard tidak bisa dibuka: pastikan WAHA masih jalan (jendela
  PowerShell langkah 2d masih terbuka) dan Docker Desktop statusnya
  Running.

> ⚠️ Setelah scan, HP TIDAK harus terus menyala — sesi tersimpan di
> folder `sessions`, jadi WAHA tetap terhubung walau HP mati. Tapi
> jangan logout "Perangkat Tertaut" dari HP, karena itu memutus sesi.

---

## Tahap 3 — Pasang script penghubung + jalankan mode simulasi dulu

### 3a. Salin file pengaturan dan isi kuncimu

Di folder kit, salin `.env.example` menjadi `.env` (file `.env` WAHA dari
langkah 2c sudah ada — JANGAN ditimpa; file ini file yang SAMA, jadi
buka saja `.env` yang sudah ada dan tambahkan baris-baris di bawah ini):

```text
ZAI_API_KEY=isi_dengan_kunci_Z.ai_milikmu
WAHA_URL=http://localhost:3000
WAHA_API_KEY=isi_dengan_kunci_API_WAHA_dari_langkah_2c
WAHA_SESSION=default
PORT=8000
```

Cara isi: buka file `.env` dengan Notepad, tempel kuncinya TANPA tanda
kutip, simpan. **Jangan pernah mengirim file `.env` ke siapa pun.**

### 3b. Jalankan mode simulasi (TANPA WhatsApp — aman, tidak ada yang terkirim)

Di PowerShell (jendela BARU, jangan tutup yang WAHA), masuk ke folder kit:

```powershell
cd C:\Users\NAMAMU\agen-umkm-laundry
python test_simulasi.py
```

**Yang seharusnya terlihat:** `HASIL: 12/12 kasus lolos + order tercatat benar`.
Simulasi ini mengirim 12 pesan pelanggan contoh ke logika penjawab yang
SAMA persis dengan yang dipakai di WhatsApp asli: tanya harga, jam buka,
antar-jemput, cek status ketiga nota contoh (A-1042 selesai, A-1043 sedang
dicuci, A-1044 sudah diambil), order baru, pertanyaan di luar data
(harus handover, bukan mengarang), dan minta manusia.

**Kalau gagal:**
- `python tidak dikenali`: ulangi Tahap 1 (centang Add to PATH).
- Ada kasus GAGAL: baca baris "!!"-nya — itu menunjukkan jawaban apa
  yang diharapkan vs yang keluar. Jangan lanjut ke Tahap 4 sebelum
  12/12 lolos. Hasil simulasi yang sudah dijalankan tersimpan di
  `hasil-test-simulasi.md`.

### 3c. (Opsional, tapi disarankan) Uji panggilan AI

Simulasi di atas berjalan TANPA AI (sengaja, supaya bisa jalan tanpa
kunci). Untuk membuktikan AI-nya hidup, jalankan tes kecil ini SETELAH
`.env` terisi kunci Z.ai:

```powershell
python -c "import os; os.environ['ZAI_API_KEY']=open('.env').read().split('ZAI_API_KEY=')[1].split()[0]; import responder; d=responder.muat_data('.'); print(responder.tanya_glm('Apakah laundry buka hari Minggu?', d) or 'AI TIDAK MENJAWAB')"
```

**Yang seharusnya terlihat:** jawaban singkat soal jam buka Minggu
(dari data toko), mis. "Ya, buka Minggu 09.00-17.00."

**Kalau yang muncul "AI TIDAK MENJAWAB":** periksa kunci di `.env`
(salah salin? ada spasi?), periksa internet, dan coba lagi nanti —
layanan gratis kadang penuh (error 429) dan itu normal. Bot tetap jalan
tanpa AI: pertanyaan yang tidak bisa dijawab aturan akan di-handover
ke manusia, bukan mengarang.

> Jujur: panggilan AI live dari kit ini BELUM pernah diuji — hanya
> bentuk request-nya yang disalin persis dari helper `glm_mock_judge.py`
> yang sudah terbukti memanggil API Z.ai (URL, header, dan isi body sama).
> Tes di atas adalah pembuktian pertamamu.

---

## Tahap 4 — Isi data toko + uji end-to-end

### 4a. Isi data toko asli

Buka `data-toko.json` dengan Notepad. Ganti isinya dengan data toko
yang sebenarnya:
- `nama_toko`, `alamat`, `telepon`
- `harga` — daftar layanan + harga per kg
- `jam_buka`
- `antar_jemput`
- `faq` — 10–15 pertanyaan yang paling sering ditanya pelanggan toko itu
  beserta jawabannya. Setiap FAQ punya `kata_kunci` (kata yang kalau
  muncul di pesan pelanggan, FAQ itu yang dipakai).
- Kalau ada layanan yang TIDAK diterima (mis. karpet), tulis di FAQ dan
  tambahkan `"handover": true` — artinya jawaban benar dari data, tapi
  pemilik tetap harus menindaklanjuti.

`orders.csv` biarkan dulu apa adanya untuk latihan. Saat dipakai klien
sungguhan, isi dengan order yang sedang berjalan (atau kosongkan
sisakan baris judulnya saja).

### 4b. Jalankan bot penghubung

Di PowerShell (jendela baru):

```powershell
cd C:\Users\NAMAMU\agen-umkm-laundry
python bot.py
```

**Yang seharusnya terlihat:**

```text
Bot laundry jalan di http://localhost:8000
Webhook WAHA: http://localhost:8000/webhook
Tekan Ctrl+C untuk berhenti.
```

Buka browser ke http://localhost:8000 — harus muncul tulisan
"Bot laundry jalan."

### 4c. Sambungkan WAHA ke bot (webhook)

WAHA harus tahu ke mana mengirim pesan masuk. Caranya (pilih SATU):

**Cara A — lewat environment (paling gampang untuk belajar):**
Matikan WAHA (Ctrl+C di jendela PowerShell-nya), lalu jalankan lagi
dengan tambahan environment:

```powershell
docker run -it --env-file "${PWD}/.env" -v "${PWD}/sessions:/app/.sessions" --rm -p 3000:3000 --name waha -e WHATSAPP_HOOK_URL=http://host.docker.internal:8000/webhook -e WHATSAPP_HOOK_EVENTS=message devlikeapro/waha
```

(`host.docker.internal` adalah alamat khusus Docker Desktop: artinya
"laptop yang menjalankan Docker ini" — jadi WAHA di dalam container
bisa mencapai bot.py yang jalan di laptop.)

**Cara B — lewat dashboard/API (kalau Cara A tidak jalan):**
Kirim perintah ini dari PowerShell (ganti API key dengan milikmu):

```powershell
curl -X PUT http://localhost:3000/api/session/default -H "Content-Type: application/json" -H "X-Api-Key: KUNCI_API_WAHA" -d '{\"config\": {\"webhooks\": [{\"url\": \"http://host.docker.internal:8000/webhook\", \"events\": [\"message\"]}]}}'
```

### 4d. Uji end-to-end dari HP lain

1. Pastikan: Docker jalan, WAHA jalan (status WORKING), bot.py jalan.
2. Dari HP LAIN (bukan HP yang nomornya dipakai bot), kirim pesan ke
   nomor cadangan itu, mis. "berapa harga cuci kiloan?" lalu
   "cek status A-1042".
3. **Yang seharusnya terlihat:** balasan otomatis dalam hitungan detik,
   dan di jendela PowerShell bot.py muncul baris seperti:
   `[jawab] dari 62812...@c.us: 'berapa harga cuci kiloan?' -> 'Berikut daftar harga...'`
4. Coba juga order: "saya mau cuci 3 kg, nama Budi" — lalu buka
   `orders.csv`: harus ada baris baru (nota A-1045 dst).

**Kalau tidak ada balasan:**
- Cek status sesi WAHA masih WORKING (dashboard).
- Cek webhook sudah diatur (langkah 4c) — tanpa webhook, WAHA tidak
  tahu ke mana mengirim pesan.
- Cek jendela bot.py: kalau tidak ada baris baru saat pesan dikirim,
  pesan tidak sampai ke bot — masalahnya di webhook (ulangi 4c).
- Cek jendela bot.py: kalau ada baris `[WAHA] gagal kirim ...`,
  bot sudah menjawab tapi WAHA tidak bisa mengirim — pastikan WAHA
  masih jalan dan `WAHA_API_KEY` di `.env` benar.

---

## Tahap 5 — Pindah ke VPS Ubuntu (jalan 24 jam)

### Kenapa laptop tidak cocok untuk klien bayar

- Laptop tidur / restart / mati lampu → agen ikut mati, pelanggan tidak dibalas.
- Laptop dipakai kerja lain → lemot, port bentrok.
- IP laptop berubah-ubah → WAHA di VPS tidak bisa dijangkau stabil.

VPS itu komputer sewaan di internet yang nyala 24 jam. Perkiraan biaya:
**±Rp50.000–100.000/bulan** untuk VPS kecil (1 CPU, 1 GB RAM — cukup
untuk WAHA + bot ini). Harga perkiraan, cek penyedia VPS saat membeli.

### 5a. Siapkan VPS Ubuntu

Beli VPS Ubuntu 22.04 atau 24.04 (penyedia bebas — contoh: DigitalOcean,
Vultr, Hetzner, atau penyedia lokal). Kamu akan dapat alamat IP + username
`root` + password (atau kunci SSH).

Masuk ke VPS dari PowerShell laptop:

```powershell
ssh root@ALAMAT_IP_VPS
```

### 5b. Install Docker di VPS

Di dalam VPS, ketik:

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-plugin
sudo usermod -aG docker $USER
```

Lalu keluar dan masuk lagi (supaya grup docker berlaku), dan periksa:

```bash
docker --version
docker compose version
```

### 5c. Salin folder kit ke VPS

Dari PowerShell laptop (bukan dari dalam VPS), salin folder kit:

```powershell
scp -r C:\Users\NAMAMU\agen-umkm-laundry root@ALAMAT_IP_VPS:/home/root/
```

(Alternatif yang lebih gampang di Windows: program WinSCP — seret folder
kit ke VPS seperti memindah file biasa.)

### 5d. Jalankan WAHA + bot di VPS

Masuk lagi ke VPS, lalu:

```bash
cd /home/root/agen-umkm-laundry
docker run --rm -v "$(pwd)":/app/env devlikeapro/waha init-waha /app/env
```

Ini membuat `.env` baru di VPS (kunci WAHA-nya beda dengan di laptop —
tidak apa-apa). Tambahkan `ZAI_API_KEY` ke `.env` itu (pakai `nano .env`).

Lalu jalankan semuanya sekaligus:

```bash
docker compose up -d
```

**Yang seharusnya terlihat:** `docker ps` menunjukkan dua container
jalan: `waha` dan `bot-laundry`.

### 5e. Pairing ulang QR di VPS

Sesi WhatsApp di laptop dan di VPS itu BERBEDA — pindah ke VPS berarti
scan QR lagi:

1. Buka dashboard di browser: `http://ALAMAT_IP_VPS:3000/dashboard`
   (login dengan username/password dari `.env` di VPS).
2. Start sesi `default`, tunggu `SCAN_QR`, scan dengan HP yang SAMA
   (nomor cadangan).
3. **Penting:** matikan dulu WAHA di laptop sebelum scan di VPS — satu
   nomor WhatsApp hanya bisa terhubung ke satu sesi WAHA dalam satu
   waktu. Kalau laptop masih jalan, scan di VPS akan menendang sesi laptop
   (atau sebaliknya).

**Yang seharusnya terlihat:** status `WORKING` di dashboard VPS, dan
pesan tes dari HP lain dibalas otomatis.

### 5f. Perawatan rutin (5 menit per minggu)

```bash
docker ps            # pastikan waha + bot-laundry masih jalan
docker logs bot-laundry --tail 20   # lihat 20 baris log terakhir
cat handover.log     # siapa saja yang menunggu jawaban manusia
```

Kalau container mati: `docker compose up -d` lagi. Kalau mau berhenti
total: `docker compose down`.

---

## Langkah berikut (tahap lanjut — JANGAN dikerjakan dulu)

1. **Google Sheets sebagai data toko** (ganti `data-toko.json`): pemilik
   toko bisa ubah harga sendiri dari HP tanpa menyentuh file. Bot membaca
   sheet lewat API Google Sheets.
2. **Notifikasi selesai ke pelanggan:** saat pemilik mengubah status order
   di sheet menjadi "selesai", bot otomatis mengirim "cucian sudah selesai,
   bisa diambil" ke pelanggan.
3. **Pengingat ambil:** order berstatus "selesai" lebih dari 2 hari dan
   belum diambil → bot kirim pengingat.
4. **Jalur resmi WhatsApp (WABA):** kalau klien sudah ramai (ratusan chat
   per hari), pindah dari WAHA ke WhatsApp Business API resmi Meta —
   lebih aman dari blokir, tapi butuh verifikasi bisnis dan ada biaya
   per percakapan dari Meta.

---

## Yang sudah terverifikasi vs yang belum

| Item | Status |
|---|---|
| Image Docker WAHA `devlikeapro/waha`, port 3000, dashboard `/dashboard`, perintah `init-waha`, `docker run` | Terverifikasi dari dokumentasi resmi WAHA (waha.devlike.pro) + 2 sumber lain |
| Endpoint kirim pesan `POST /api/sendText` + header `X-Api-Key` + isi `{session, chatId, text}` | Terverifikasi dari dokumentasi + contoh kode komunitas |
| Format webhook WAHA (`event: message`, `payload.from/body/fromMe`) | Terverifikasi dari contoh payload komunitas |
| Bentuk panggilan AI Z.ai (URL, header, body) | Disalin dari helper `glm_mock_judge.py` yang sudah terbukti memanggil API |
| Syntax semua script + simulasi 12/12 kasus | Dijalankan dan lolos (lihat `hasil-test-simulasi.md`) |
| Webhook bot.py (terima pesan WAHA, jawab, kirim balik) | Dijalankan dengan webhook palsu — jawab benar, kirim ke WAHA gagal wajar karena WAHA tidak jalan di mesin ini |
| Install Docker Desktop di Windows | BELUM diuji live (Docker tidak ada di mesin ini) — perintah dari dokumen resmi |
| Jalankan WAHA + scan QR | BELUM diuji live — hanya pemilik yang bisa scan QR dengan HP-nya |
| Panggilan AI live (GLM) dari kit ini | BELUM diuji live — uji di Tahap 3c dengan kunci API sendiri |
| VPS + docker compose | BELUM diuji live (tidak sewa VPS) — perintah dari praktik standar Ubuntu/Docker |

## Satu langkah yang hanya bisa dilakukan pemilik sendiri

**Scan QR dengan HP-nya (Tahap 2f / 5e).** Tidak ada orang lain yang
bisa melakukannya — kode QR itu menautkan nomor WhatsApp ke WAHA, dan
hanya pemilik nomor yang boleh menautkan. Semua langkah lain bisa
dipelajari dari panduan ini atau dibantu orang lain; langkah ini tidak.
