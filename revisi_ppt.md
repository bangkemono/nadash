# Revisi Konten PPT — NADASH

> Dosen pembimbing lebih suka ilustrasi/diagram dan poin-poin, bukan kalimat panjang.
> Beberapa slide saat ini masih menggambarkan sistem NIDS (SPAN/ECOD), perlu diselaraskan dengan implementasi WAF (LSTM + Isolation Forest).

---

## Slide: Arsitektur Sistem

**Sebelum (PPT saat ini):**
Out-of-Band Monitoring (SPAN/Port Mirroring) → Agen sensor (sniffing) → Server analitik (ECOD)

**Sesudah (revisi):**

Ganti dengan diagram berikut:

```
Client ──> WAF Agent (:8080) ──> Backend ──> TimescaleDB
               │                      │
               └──> Upstream App ──────┘
```

**Poin-poin penjelasan:**
- Agent sebagai reverse proxy — menerima request HTTP, bukan sniffing paket
- Backend melakukan deteksi anomali secara real-time
- Hanya port agent (8080) yang publik; upstream aplikasi tidak terekspos

---

## Slide: Alur Deteksi Anomali

**Sebelum (PPT saat ini):**
Shannon Entropy → Matriks probabilitas → ECOD

**Sesudah (revisi):**

**Pipeline dua tahap:**

```
Request HTTP
    │
    ▼
Tahap 1 — Ekstraksi Fitur
LSTM Autoencoder → vektor laten 64 dimensi
    │
    ▼
Tahap 2 — Klasifikasi
Isolation Forest (100 estimator, max_samples=100)
    │
    ├── +1 → Normal (allow)
    └── -1 → Anomali (block)
```

**Poin-poin:**
- LSTM Autoencoder mempelajari pola request HTTP normal
- Bottleneck layer (64 dimensi) menghasilkan representasi laten
- Isolation Forest mendeteksi outlier dalam ruang fitur laten
- Confidence score 0-1; threshold blokir di >= 0.80

---

## Slide: Pipeline Deteksi Lengkap

**Poin-poin (baru):**

1. **Regex Rules** — 18 pola SQLi, XSS, path traversal, command injection
2. **Bot Detection** — Klasifikasi User-Agent + verifikasi rDNS (Googlebot, Bingbot, dll)
3. **ML Anomaly Detector** — LSTM Autoencoder + Isolation Forest
4. **Rate Limiter** — Sliding window 60 detik, maks 100 request per IP
5. **GeoIP** — Lookup negara dan kota via MaxMind GeoLite2

Semua skor dikombinasikan → action akhir: **allow** atau **block (403)**

---

## Slide: Tech Stack

**Ikon + label (satu slide):**

| Komponen | Teknologi |
|---|---|
| Backend API | FastAPI (Python) |
| Frontend | Svelte 5 + SvelteKit |
| Database | TimescaleDB (PostgreSQL) |
| Proxy | Nginx |
| ML Framework | TensorFlow + scikit-learn |
| Container | Docker + Docker Compose |
| Agent Communication | httpx (async HTTP) |

---

## Slide: Arsitektur Microservices

**Poin-poin:**
- 5 container: db, backend, frontend, nginx, agent
- Semua terhubung dalam bridge network `internal`
- Backend dan frontend tidak terekspos langsung — hanya melalui Nginx (port 80)
- Agent berjalan di mesin terpisah, komunikasi via HTTP API ke backend
- Database menggunakan TimescaleDB hypertable untuk log trafik waktu-nyata

---

## Slide: Tampilan Sistem

**(Slide gambar sudah oke, hanya sesuaikan label)**

- Dashboard — grafik traffic volume, score history, top IPs, action breakdown
- Sites — daftar dan registrasi aplikasi yang dilindungi
- IP Bans — blacklist/whitelist per IP dengan iptables
- History — log request lengkap dengan filter waktu, action, score
- Modules — status tiap modul deteksi (aktif/standby/error)

---

## Slide: Hasil Pengujian

**Poin-poin:**
- Model LSTM + Isolation Forest diuji dengan injeksi trafik anomali
- Sistem berhasil membedakan lonjakan trafik normal vs serangan
- False-positive rate minimal pada threshold >= 0.80
- Agent fallback ke regex lokal jika backend tidak terjangkau

---

## Slide: Kesimpulan

**Sesuaikan dari:**

❌ ~~"Algoritma ECOD terbukti mutakhir..."~~
✅ "Arsitektur dua tahap LSTM Autoencoder + Isolation Forest berhasil mengekstraksi fitur request HTTP dan mengklasifikasikan anomali secara real-time."

**Poin-poin kesimpulan (revisi):**
1. WAF Agent sebagai reverse proxy mampu memproses request HTTP tanpa bottleneck signifikan
2. LSTM Autoencoder efektif mempelajari pola trafik normal melalui representasi laten
3. Isolation Forest berhasil mendeteksi anomali dengan false-positive minimal
4. Dashboard visualisasi memudahkan administrator memonitor dan merespon ancaman
5. Docker Compose memungkinkan deployment konsisten di berbagai lingkungan

---

## Slide: Saran

(Tetap relevan, hanya sesuaikan poin 3)

❌ ~~"Direkomendasikan untuk mengeksplorasi penggunaan algoritma Deep Learning seperti Long Short-Term Memory (LSTM)..."~~ (sudah dipakai)

✅ Ganti: "Direkomendasikan untuk mengintegrasikan platform WAF dengan sistem orchestration seperti Kubernetes guna meningkatkan skalabilitas dan high-availability pada deployment produksi."
