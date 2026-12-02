#!/usr/bin/env python3
"""MODE SIMULASI — uji logika penjawab TANPA WhatsApp dan TANPA AI.

Jalankan:  python test_simulasi.py

Skrip ini mengirim 12 pesan pelanggan CONTOH ke fungsi jawab() yang SAMA
persis dengan yang dipakai bot.py di WhatsApp asli. Jadi kalau di sini
lolos, di WhatsApp asli perilakunya sama.

Yang dites:
  1-3.  Tanya harga / jam buka / antar-jemput (jawab dari data toko)
  4-6.  Cek status nota A-1042 (selesai), A-1043 (sedang dicuci),
        A-1044 (sudah diambil)
  7.    Cek status nota yang tidak ada (A-9999) -> HARUS handover,
        bukan mengarang status
  8.    Order baru -> HARUS tercatat ke orders.csv + nota baru + total benar
  9.    Pertanyaan di luar data (cuci karpet masjid) -> HARUS handover
  10.   Minta manusia -> HARUS handover
  11.   Tanya harga setrika saja -> jawab dari data toko
  12.   Pertanyaan di luar data (kapan laundry didirikan) -> HARUS handover

PENTING: simulasi ini berjalan TANPA kunci API (pakai_ai=False), jadi
langkah ke AI (GLM) tidak dites di sini. Panggilan AI live baru bisa
dites saat pemilik menjalankan simulasi dengan ZAI_API_KEY-nya sendiri
(lihat INSTALL.md Tahap 3, langkah "uji AI").

Order dan handover dicatat ke folder SEMENTARA, jadi file orders.csv
asli di kit ini tidak berubah.
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import responder  # noqa: E402

# Matikan AI selama simulasi: tidak ada kunci = tidak ada panggilan keluar.
os.environ.pop("ZAI_API_KEY", None)

# Kasus: (nomor, pesan, teks yang HARUS ada di jawaban, aksi yang diharapkan)
KASUS = [
    (1, "berapa harga cuci kiloan?",
     "Rp7.000", "jawab"),
    (2, "jam buka sampai jam berapa?",
     "08.00", "jawab"),
    (3, "apakah ada antar jemput?",
     "Gratis antar-jemput", "jawab"),
    (4, "cek status A-1042",
     "sudah SELESAI", "jawab"),
    (5, "cek status A-1043",
     "sedang DICUCI", "jawab"),
    (6, "cek status A-1044",
     "sudah DIAMBIL", "jawab"),
    (7, "cek status A-9999",
     "tidak ketemu", "handover"),
    (8, "saya mau cuci 3 kg, nama Budi",
     "Nota: A-1045", "order_baru"),
    (9, "apakah bisa cuci karpet masjid 20 meter?",
     "teruskan ke pemilik", "handover"),
    (10, "tolong sambungkan ke manusia",
     "teruskan ke pemilik", "handover"),
    (11, "berapa harga setrika saja?",
     "Rp5.000", "jawab"),
    (12, "kapan laundry ini didirikan?",
     "teruskan ke pemilik", "handover"),
]


def main():
    folder_asli = os.path.dirname(os.path.abspath(__file__))
    # Salin data ke folder sementara supaya orders.csv asli tidak berubah.
    folder = tempfile.mkdtemp(prefix="simulasi-laundry-")
    shutil.copy(os.path.join(folder_asli, "data-toko.json"), folder)
    shutil.copy(os.path.join(folder_asli, "orders.csv"), folder)

    lolos = 0
    print("=" * 64)
    print("MODE SIMULASI — Laundry Bersih Kinclong (tanpa WhatsApp, tanpa AI)")
    print("=" * 64)
    for nomor, pesan, harus_ada, aksi_harap in KASUS:
        jawaban, aksi = responder.jawab(pesan, folder, pengirim="6280000000000@c.us")
        ok_teks = harus_ada in jawaban
        ok_aksi = aksi == aksi_harap
        status = "LOLOS" if (ok_teks and ok_aksi) else "GAGAL"
        if status == "LOLOS":
            lolos += 1
        print(f"\n[{nomor}] {status} — pesan: {pesan!r}")
        print(f"    aksi: {aksi} (diharapkan: {aksi_harap})")
        print(f"    jawaban: {jawaban[:200]}")
        if not ok_teks:
            print(f"    !! jawaban tidak mengandung: {harus_ada!r}")
        if not ok_aksi:
            print(f"    !! aksi salah, diharapkan: {aksi_harap}")

    # Bukti tambahan: order baru benar-benar tercatat di orders.csv?
    order = responder.muat_order(folder)
    nota_baru = [o for o in order if o["nota"] == "A-1045"]
    print("\n" + "-" * 64)
    print(f"Order di CSV setelah simulasi: {len(order)} baris "
          f"(awal 3 + 1 order baru dari kasus 8)")
    if nota_baru and nota_baru[0]["total_rp"] == "21000":
        print("Order A-1045 tercatat BENAR: Budi, Cuci kiloan, 3 kg, Rp21.000")
        lolos_order = True
    else:
        print("!! Order A-1045 TIDAK tercatat dengan benar:", nota_baru)
        lolos_order = False

    handover_ada = os.path.exists(os.path.join(folder, "handover.log"))
    print(f"File handover.log dibuat: {'YA' if handover_ada else 'TIDAK'} "
          f"(kasus 7, 9, 10, 12 harus tercatat di sana)")

    print("=" * 64)
    total = len(KASUS)
    print(f"HASIL: {lolos}/{total} kasus lolos" +
          (" + order tercatat benar" if lolos_order else " + ORDER GAGAL"))
    shutil.rmtree(folder, ignore_errors=True)
    return 0 if (lolos == total and lolos_order) else 1


if __name__ == "__main__":
    sys.exit(main())
