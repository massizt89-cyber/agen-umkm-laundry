# Dockerfile untuk bot penghubung (dipakai di Tahap 5 — VPS).
# Isinya: Python saja, tanpa library tambahan (bot.py hanya pakai Python standar).
FROM python:3.12-slim
WORKDIR /app
COPY responder.py bot.py ./
# data-toko.json, orders.csv, dan .env dipasang lewat volumes di docker-compose.yml,
# supaya pemilik toko bisa mengubah harga/FAQ tanpa membangun ulang image.
CMD ["python", "bot.py"]
