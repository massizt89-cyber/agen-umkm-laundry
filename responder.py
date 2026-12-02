#!/usr/bin/env python3
"""Penjawab pesan pelanggan untuk Laundry Bersih Kinclong.

File ini adalah "otak kecil" agen: dia yang memutuskan jawaban apa yang
dikirim ke pelanggan. Satu fungsi utama: jawab().

ATURAN KERAS (jangan dilanggar):
1. Jawaban HARUS berasal dari data toko (data-toko.json / orders.csv).
2. Kalau jawaban tidak ada di data toko, JANGAN mengarang — teruskan ke
   manusia (handover). Mengarang harga atau status cucian itu lebih buruk
   daripada tidak menjawab.
3. Kunci API tidak pernah ditulis di file ini. Kunci dibaca dari
   environment variable ZAI_API_KEY (lihat file .env.example).

Cara kerja jawab():
  1. Minta manusia  -> handover
  2. Cek status nota (mis. "cek status A-1042") -> baca orders.csv
  3. Order baru (mis. "saya mau cuci 3 kg, nama Budi") -> catat ke orders.csv
  4. Tanya jam buka / antar-jemput -> jawab dari data-toko.json
     (dicek sebelum harga, karena "jam berapa?" mengandung kata "berapa")
  5. Tanya harga -> jawab dari data-toko.json
  6. Cocok dengan FAQ -> jawab dari data-toko.json
     (sebagian FAQ ditandai handover: jawabannya benar dari data, tapi
     pemilik tetap harus menindaklanjuti — mis. karpet tidak diterima)
  7. Masih belum bisa dijawab -> tanya ke AI (GLM) DENGAN data toko
  8. AI tidak ada / tidak tahu -> handover

Fungsi ini dipakai DUA tempat dengan logika yang SAMA:
- bot.py (pesan asli dari WhatsApp lewat WAHA)
- test_simulasi.py (pesan contoh, tanpa WhatsApp — untuk belajar)
Jadi kalau simulasi lolos, perilaku di WhatsApp asli akan sama.
"""
import csv
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime

# Alamat API Z.ai (GLM) — bentuknya sama seperti helper glm_mock_judge.py
# yang sudah ada: POST ke /chat/completions, model glm-4.7-flash (gratis).
ZAI_URL = "https://api.z.ai/api/paas/v4/chat/completions"
ZAI_MODEL = "glm-4.7-flash"

# Kata-kata yang artinya pelanggan minta bicara dengan manusia.
KATA_MANUSIA = [
    "manusia", "admin", "owner", "pemilik", "orang", "cs",
    "customer service", "bicara", "mba", "mas admin", "kak admin",
]

# Kata-kata yang artinya pelanggan mau order cuci.
KATA_ORDER = ["mau cuci", "mau order", "saya mau", "pesan cuci", "order cuci",
              "antar cucian", "mau antar", "mau laundry"]


def muat_data(folder):
    """Baca data-toko.json (harga, jam buka, FAQ, info toko)."""
    jalan = os.path.join(folder, "data-toko.json")
    with open(jalan, encoding="utf-8") as f:
        return json.load(f)


def muat_order(folder):
    """Baca semua order dari orders.csv. Kalau file belum ada, anggap kosong."""
    jalan = os.path.join(folder, "orders.csv")
    daftar = []
    if not os.path.exists(jalan):
        return daftar
    with open(jalan, encoding="utf-8", newline="") as f:
        for baris in csv.DictReader(f):
            daftar.append(baris)
    return daftar


def simpan_order(folder, order):
    """Tambah satu baris order baru ke orders.csv."""
    jalan = os.path.join(folder, "orders.csv")
    sudah_ada = os.path.exists(jalan)
    with open(jalan, "a", encoding="utf-8", newline="") as f:
        tulis = csv.DictWriter(
            f,
            fieldnames=["nota", "nama", "layanan", "berat_kg", "total_rp",
                        "status", "waktu"],
        )
        if not sudah_ada:
            tulis.writeheader()
        tulis.writerow(order)


def catat_handover(folder, pengirim, pesan):
    """Catat permintaan handover supaya pemilik bisa menindaklanjuti.

    Handover = pelanggan butuh manusia. Catatan ini yang dibaca pemilik
    tiap pagi: siapa yang menunggu jawaban.
    """
    jalan = os.path.join(folder, "handover.log")
    waktu = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(jalan, "a", encoding="utf-8") as f:
        f.write(f"{waktu} | {pengirim} | {pesan}\n")


def nomor_nota_baru(folder):
    """Nota berikutnya = nomor terbesar yang ada + 1. Contoh: A-1044 -> A-1045."""
    terbesar = 1041
    for order in muat_order(folder):
        angka = re.sub(r"\D", "", order.get("nota", ""))
        if angka.isdigit():
            terbesar = max(terbesar, int(angka))
    return f"A-{terbesar + 1}"


def format_rupiah(nilai):
    """7000 -> Rp7.000"""
    return "Rp" + f"{int(nilai):,}".replace(",", ".")


def teks_harga(data):
    """Susun daftar harga dari data toko menjadi satu pesan."""
    baris = [f"Berikut daftar harga {data['nama_toko']}:"]
    for item in data["harga"]:
        baris.append(
            f"- {item['layanan']}: {format_rupiah(item['harga_per_kg'])}/kg "
            f"({item['keterangan']})"
        )
    baris.append("Ada yang mau dipesan? Tulis misal: 'saya mau cuci 3 kg, nama Budi'.")
    return "\n".join(baris)


def kalimat_status(status):
    """Ubah status singkat di CSV menjadi kalimat untuk pelanggan."""
    peta = {
        "selesai": "sudah SELESAI dan bisa diambil",
        "sedang dicuci": "sedang DICUCI, mohon ditunggu sebentar lagi",
        "sudah diambil": "sudah DIAMBIL, terima kasih",
        "menunggu": "sudah kami terima dan sedang menunggu giliran cuci",
    }
    return peta.get(status, f"statusnya: {status}")


def cari_nota(teks):
    """Cari nomor nota di pesan, mis. 'A-1042' atau 'A1042' -> 'A-1042'."""
    cocok = re.search(r"\bA-?(\d{3,})\b", teks, flags=re.IGNORECASE)
    if cocok:
        return "A-" + cocok.group(1)
    return None


def tanya_glm(pesan, data):
    """Tanya ke AI (GLM) dengan data toko sebagai satu-satunya sumber jawaban.

    Kembaliannya:
    - string jawaban, kalau AI bisa menjawab dari data toko.
    - None, kalau: tidak ada kunci API, AI tidak tahu, atau AI error (mis.
      429 = layanan sedang penuh). Kalau None, pemanggil akan handover.

    Bentuk request ini sama persis dengan helper glm_mock_judge.py yang
    sudah terbukti bisa memanggil API Z.ai: POST JSON dengan model,
    messages (system + user), max_tokens, temperature.
    """
    kunci = os.environ.get("ZAI_API_KEY", "").strip()
    if not kunci:
        return None  # Tanpa kunci, jangan panggil AI — nanti di-handover.

    harga = "\n".join(
        f"- {item['layanan']}: {format_rupiah(item['harga_per_kg'])}/kg"
        for item in data["harga"]
    )
    faq = "\n".join(
        f"- {item['jawaban']}" for item in data.get("faq", [])
    )
    sistem = (
        f"Kamu adalah penjawab WhatsApp untuk {data['nama_toko']}. "
        "Jawablah HANYA dari data toko di bawah ini. "
        "Kalau jawaban tidak ada di data, jawab persis: TIDAK_TAHU. "
        "Jangan mengarang harga, jam, atau status. "
        "Pakai Bahasa Indonesia yang ramah dan singkat (maksimal 3 kalimat).\n\n"
        f"Harga:\n{harga}\n"
        f"Jam buka: {data['jam_buka']}\n"
        f"Antar-jemput: {data['antar_jemput']}\n"
        f"Alamat: {data['alamat']}\n"
        f"Info lain:\n{faq}"
    )
    isi = {
        "model": ZAI_MODEL,
        "messages": [
            {"role": "system", "content": sistem},
            {"role": "user", "content": pesan},
        ],
        "max_tokens": 300,
        "temperature": 0.3,
    }
    req = urllib.request.Request(
        ZAI_URL, data=json.dumps(isi).encode("utf-8"), method="POST"
    )
    req.add_header("Authorization", "Bearer " + kunci)
    req.add_header("Content-Type", "application/json")
    req.add_header(
        "User-Agent",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            hasil = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # 429 = layanan AI sedang penuh. Jangan diulang-ulang, handover saja.
        print(f"[GLM] HTTP {e.code}, handover.")
        return None
    except Exception as e:  # internet mati, timeout, dan sejenisnya
        print(f"[GLM] gagal memanggil AI: {e}, handover.")
        return None
    try:
        teks = hasil["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError):
        return None
    if "TIDAK_TAHU" in teks:
        return None
    return teks


def jawab(pesan, folder, pengirim=""):
    """Jawab satu pesan pelanggan.

    Mengembalikan (jawaban, aksi).
    aksi = "jawab" (balasan biasa) | "handover" (butuh manusia)
          | "order_baru" (order sudah dicatat ke orders.csv)
    """
    data = muat_data(folder)
    teks = (pesan or "").strip()
    rendah = teks.lower()
    nama_toko = data["nama_toko"]

    # Pesan kosong -> minta ulangi.
    if not teks:
        return "Maaf, pesannya kosong. Bisa diulang? 🙂", "jawab"

    # 1. Minta manusia -> langsung handover, jangan dijawab AI.
    if any(kata in rendah for kata in KATA_MANUSIA):
        catat_handover(folder, pengirim, teks)
        return (
            f"Baik, saya teruskan ke pemilik {nama_toko} ya. "
            "Pemilik akan membalas langsung secepatnya. "
            f"Kalau mendesak, bisa telepon ke {data['telepon']}."
        ), "handover"

    # 2. Cek status nota -> baca orders.csv.
    nota = cari_nota(teks)
    if nota and ("status" in rendah or "cek" in rendah or "sudah" in rendah
                 or "nota" in rendah or "kapan" in rendah):
        for order in muat_order(folder):
            if order.get("nota", "").upper() == nota:
                return (
                    f"Halo {order['nama']}! Cucian nota {nota} "
                    f"({order['layanan']}, {order['berat_kg']} kg) "
                    f"{kalimat_status(order['status'])}. "
                    f"Total: {format_rupiah(order['total_rp'])}."
                ), "jawab"
        # Nota tidak ketemu -> JANGAN mengarang status. Handover.
        catat_handover(folder, pengirim, teks)
        return (
            f"Maaf, nomor nota {nota} tidak ketemu di catatan kami. "
            "Mungkin nomornya salah ketik, atau cucian diantar sebelum "
            "sistem ini dipasang. Saya teruskan ke pemilik ya, "
            "pemilik akan mengecek langsung."
        ), "handover"

    # 3. Order baru -> catat ke orders.csv, hitung harga dari data toko.
    if any(kata in rendah for kata in KATA_ORDER):
        cari_kg = re.search(r"(\d+(?:[.,]\d+)?)\s*kg", rendah)
        cari_nama = re.search(r"nama\s*[:\-]?\s*([a-zA-ZÀ-ÿ ]+)", rendah)
        if not cari_kg or not cari_nama:
            return (
                "Siap, bisa dibantu! Boleh tahu:\n"
                "1. Atas nama siapa?\n"
                "2. Berapa kg?\n"
                "3. Layanan apa (cuci kiloan / setrika / cuci+setrika / express)?\n"
                "Contoh: 'saya mau cuci 3 kg, nama Budi'"
            ), "jawab"
        berat = float(cari_kg.group(1).replace(",", "."))
        nama = cari_nama.group(1).strip().title()
        if "express" in rendah or "cepat" in rendah:
            layanan = "Cuci express"
        elif "setrika" in rendah and "cuci" in rendah:
            layanan = "Cuci + setrika"
        elif "setrika" in rendah:
            layanan = "Setrika saja"
        else:
            layanan = "Cuci kiloan"
        harga_kg = next(
            (item["harga_per_kg"] for item in data["harga"]
             if item["layanan"] == layanan),
            7000,
        )
        total = int(berat * harga_kg)
        nota_baru = nomor_nota_baru(folder)
        simpan_order(folder, {
            "nota": nota_baru,
            "nama": nama,
            "layanan": layanan,
            "berat_kg": int(berat) if berat == int(berat) else berat,
            "total_rp": total,
            "status": "menunggu",
            "waktu": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        return (
            f"Terima kasih {nama}! Order sudah dicatat:\n"
            f"- Nota: {nota_baru}\n"
            f"- Layanan: {layanan}, {berat:g} kg\n"
            f"- Total: {format_rupiah(total)}\n"
            f"Cucian selesai 2 hari (express 6 jam). "
            f"Cek status kapan saja dengan mengetik 'cek status {nota_baru}'. "
            f"Pembayaran saat ambil (tunai/transfer/QRIS)."
        ), "order_baru"

    # 4. Tanya jam buka -> jawab dari data toko.
    #    (Dicek SEBELUM harga, karena "jam buka sampai jam berapa?" juga
    #    mengandung kata "berapa" — dan yang ditanya adalah jam, bukan harga.)
    if any(kata in rendah for kata in
           ["jam buka", "buka jam", "tutup jam", "buka sampai", "jam berapa"]):
        return (
            f"{nama_toko} buka {data['jam_buka']}. "
            f"Alamat: {data['alamat']}."
        ), "jawab"

    # 5. Tanya antar-jemput -> jawab dari data toko.
    if any(kata in rendah for kata in
           ["antar", "jemput", "delivery", "diantar", "dijemput"]):
        return f"Antar-jemput {nama_toko}: {data['antar_jemput']}", "jawab"

    # 6. Tanya harga -> jawab dari data toko.
    if any(kata in rendah for kata in
           ["harga", "tarif", "biaya", "berapa", "per kg", "ongkir"]):
        return teks_harga(data), "jawab"

    # 7. Cocok dengan FAQ -> jawab dari data toko.
    #    Sebagian FAQ ditandai "handover": true — artinya jawabannya benar
    #    (dari data), TAPI kasusnya pengecualian sehingga pemilik tetap
    #    harus menindaklanjuti. Contoh: karpet tidak kami terima, tapi
    #    pemilik yang memutuskan untuk kasus khusus.
    for item in data.get("faq", []):
        if any(kata in rendah for kata in item["kata_kunci"]):
            if item.get("handover"):
                catat_handover(folder, pengirim, teks)
                return item["jawaban"] + " Saya teruskan ke pemilik untuk memastikan ya.", "handover"
            return item["jawaban"], "jawab"

    # 8. Belum bisa dijawab aturan -> tanya AI dengan data toko.
    jawaban_ai = tanya_glm(teks, data)
    if jawaban_ai:
        return jawaban_ai, "jawab"

    # 9. AI tidak ada / tidak tahu -> handover, jangan mengarang.
    catat_handover(folder, pengirim, teks)
    return (
        "Maaf, untuk pertanyaan itu saya teruskan ke pemilik ya, "
        "supaya jawabannya pasti benar. Pemilik akan membalas langsung. "
        f"Kalau mendesak, bisa telepon ke {data['telepon']}."
    ), "handover"
