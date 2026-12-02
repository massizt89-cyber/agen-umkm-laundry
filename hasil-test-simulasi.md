# Hasil Test Simulasi — 26 Nov 2026

Perintah yang dijalankan (di folder kit):

```text
python3 test_simulasi.py
```

Hasil: **12/12 kasus LOLOS** (exit code 0). Simulasi berjalan TANPA WhatsApp
dan TANPA kunci API — yang dites adalah logika penjawab (`responder.py`)
yang sama persis dengan yang dipakai `bot.py` di WhatsApp asli.

## Ringkasan per kasus

| No | Pesan pelanggan | Hasil | Yang dibuktikan |
|----|-----------------|-------|-----------------|
| 1 | berapa harga cuci kiloan? | LOLOS | Jawab dari data toko (Rp7.000/kg) |
| 2 | jam buka sampai jam berapa? | LOLOS | Jawab jam buka dari data toko |
| 3 | apakah ada antar jemput? | LOLOS | Jawab antar-jemput dari data toko |
| 4 | cek status A-1042 | LOLOS | Status: sudah SELESAI |
| 5 | cek status A-1043 | LOLOS | Status: sedang DICUCI |
| 6 | cek status A-1044 | LOLOS | Status: sudah DIAMBIL |
| 7 | cek status A-9999 | LOLOS | Nota tidak ada → handover, TIDAK mengarang |
| 8 | saya mau cuci 3 kg, nama Budi | LOLOS | Order tercatat (nota A-1045, total Rp21.000) |
| 9 | apakah bisa cuci karpet masjid 20 meter? | LOLOS | Jawab dari FAQ + handover ke pemilik |
| 10 | tolong sambungkan ke manusia | LOLOS | Handover |
| 11 | berapa harga setrika saja? | LOLOS | Jawab dari data toko (Rp5.000/kg) |
| 12 | kapan laundry ini didirikan? | LOLOS | Di luar data → handover, TIDAK mengarang |

Bukti tambahan dari simulasi:
- `orders.csv` sesudah simulasi: 4 baris (3 awal + 1 order baru A-1045).
  Order A-1045 tercatat BENAR: Budi, Cuci kiloan, 3 kg, Rp21.000.
- `handover.log` dibuat (kasus 7, 9, 10, 12 tercatat untuk ditindaklanjuti pemilik).

## Perbaikan dari putaran pertama

Putaran pertama: 10/12. Dua yang gagal diperbaiki sebelum hasil ini:
- Kasus 2 (jam buka): jawaban harga ikut terpancing kata "berapa".
  Perbaikan: cek jam buka SEBELUM cek harga di `responder.py`.
- Kasus 9 (karpet): FAQ menjawab, tapi kasus khusus seperti karpet
  seharusnya tetap diteruskan ke pemilik. Perbaikan: FAQ bisa ditandai
  `"handover": true` — jawaban benar dari data + diteruskan ke pemilik.

## Yang juga dites: server webhook (bot.py)

Server dijalankan, lalu dikirimi webhook palsu berformat WAHA:
- `GET /` → "Bot laundry jalan. Kirim webhook WAHA ke /webhook" (server hidup).
- `POST /webhook` pesan "cek status A-1043" → dijawab "Halo Budi! ...
  sedang DICUCI ..." lalu bot mencoba mengirim lewat WAHA.
- Pengiriman ke WAHA gagal wajar (`Connection refused`) karena WAHA tidak
  jalan di mesin ini — bot mencatat kegagalan dan tetap hidup, tidak crash.
- `POST /webhook` pesan grup → "OK (pesan grup, diabaikan)".
- `orders.csv` tidak berubah (cek status memang tidak menulis apa-apa).

## Yang BELUM dites (jujur)

- **Panggilan AI live (GLM).** Bentuk request-nya disalin persis dari
  helper `glm_mock_judge.py` yang sudah terbukti memanggil API Z.ai
  (URL, header, body sama). Tapi panggilan dari kit ini belum pernah
  dijalankan karena tidak ada kunci API di mesin ini — dan memang tidak
  boleh ada. Uji saat pemilik menjalankan simulasi dengan kunci
  API-nya sendiri (INSTALL.md Tahap 3, langkah "uji AI").
- **Instalasi Docker Desktop + WAHA + scan QR.** Docker tidak ada di
  mesin ini. Perintah-perintahnya diambil dari dokumentasi resmi WAHA
  (waha.devlike.pro/docs/overview/quick-start) dan diverifikasi
  silang dengan 2 sumber lain — tapi belum dijalankan. Scan QR hanya
  bisa dilakukan pemilik dengan HP-nya sendiri.

## Output lengkap

```text
================================================================
MODE SIMULASI — Laundry Bersih Kinclong (tanpa WhatsApp, tanpa AI)
================================================================

[1] LOLOS — pesan: 'berapa harga cuci kiloan?'
    aksi: jawab (diharapkan: jawab)
    jawaban: Berikut daftar harga Laundry Bersih Kinclong:
- Cuci kiloan: Rp7.000/kg (Cuci + lipat, selesai 2 hari)
- Setrika saja: Rp5.000/kg (Bawa cucian sendiri yang sudah dicuci, kami setrikakan)
- Cuci + setr

[2] LOLOS — pesan: 'jam buka sampai jam berapa?'
    aksi: jawab (diharapkan: jawab)
    jawaban: Laundry Bersih Kinclong buka Senin-Sabtu 08.00-20.00, Minggu 09.00-17.00. Alamat: Jl. Melati No. 12, Bandung.

[3] LOLOS — pesan: 'apakah ada antar jemput?'
    aksi: jawab (diharapkan: jawab)
    jawaban: Antar-jemput Laundry Bersih Kinclong: Gratis antar-jemput radius 3 km, minimal order 3 kg. Di luar 3 km tambah Rp5.000.

[4] LOLOS — pesan: 'cek status A-1042'
    aksi: jawab (diharapkan: jawab)
    jawaban: Halo Sari! Cucian nota A-1042 (Cuci kiloan, 4 kg) sudah SELESAI dan bisa diambil. Total: Rp28.000.

[5] LOLOS — pesan: 'cek status A-1043'
    aksi: jawab (diharapkan: jawab)
    jawaban: Halo Budi! Cucian nota A-1043 (Cuci + setrika, 3 kg) sedang DICUCI, mohon ditunggu sebentar lagi. Total: Rp30.000.

[6] LOLOS — pesan: 'cek status A-1044'
    aksi: jawab (diharapkan: jawab)
    jawaban: Halo Dewi! Cucian nota A-1044 (Setrika saja, 2 kg) sudah DIAMBIL, terima kasih. Total: Rp10.000.

[7] LOLOS — pesan: 'cek status A-9999'
    aksi: handover (diharapkan: handover)
    jawaban: Maaf, nomor nota A-9999 tidak ketemu di catatan kami. Mungkin nomornya salah ketik, atau cucian diantar sebelum sistem ini dipasang. Saya teruskan ke pemilik ya, pemilik akan mengecek langsung.

[8] LOLOS — pesan: 'saya mau cuci 3 kg, nama Budi'
    aksi: order_baru (diharapkan: order_baru)
    jawaban: Terima kasih Budi! Order sudah dicatat:
- Nota: A-1045
- Layanan: Cuci kiloan, 3 kg
- Total: Rp21.000
Cucian selesai 2 hari (express 6 jam). Cek status kapan saja dengan mengetik 'cek status A-1045'.

[9] LOLOS — pesan: 'apakah bisa cuci karpet masjid 20 meter?'
    aksi: handover (diharapkan: handover)
    jawaban: Bed cover, selimut, dan gorden bisa kami cuci, harganya dihitung per potong (bukan per kg). Karpet dan barang besar lainnya belum bisa kami terima — silakan tanya ke pemilik dulu ya. Saya teruskan ke pemilik untuk memastikan ya.

[10] LOLOS — pesan: 'tolong sambungkan ke manusia'
    aksi: handover (diharapkan: handover)
    jawaban: Baik, saya teruskan ke pemilik Laundry Bersih Kinclong ya. Pemilik akan membalas langsung secepatnya. Kalau mendesak, bisa telepon ke 0812-3456-7890.

[11] LOLOS — pesan: 'berapa harga setrika saja?'
    aksi: jawab (diharapkan: jawab)
    jawaban: Berikut daftar harga Laundry Bersih Kinclong:
- Cuci kiloan: Rp7.000/kg (Cuci + lipat, selesai 2 hari)
- Setrika saja: Rp5.000/kg (Bawa cucian sendiri yang sudah dicuci, kami setrikakan)
- Cuci + setr

[12] LOLOS — pesan: 'kapan laundry ini didirikan?'
    aksi: handover (diharapkan: handover)
    jawaban: Maaf, untuk pertanyaan itu saya teruskan ke pemilik ya, supaya jawabannya pasti benar. Pemilik akan membalas langsung. Kalau mendesak, bisa telepon ke 0812-3456-7890.

----------------------------------------------------------------
Order di CSV setelah simulasi: 4 baris (awal 3 + 1 order baru dari kasus 8)
Order A-1045 tercatat BENAR: Budi, Cuci kiloan, 3 kg, Rp21.000
File handover.log dibuat: YA (kasus 7, 9, 10, 12 harus tercatat di sana)
================================================================
HASIL: 12/12 kasus lolos + order tercatat benar
```
