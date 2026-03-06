# 📧 Email Broadcast — Lamaran Pekerjaan / Kirim CV

Tool Python untuk mengirim email lamaran kerja + CV secara massal ke banyak perusahaan sekaligus, berdasarkan data dari file CSV (hasil scraping Google Maps atau sumber lain).

---

## Fitur

- **Kirim otomatis** ke semua perusahaan yang memiliki alamat email di CSV
- **Lampiran CV** (PDF) disertakan di setiap email
- **Template HTML** yang tampak profesional + plain text fallback
- **Dry run mode** — simulasi tanpa mengirim email sungguhan
- **Resume mode** — lewati email yang sudah pernah berhasil dikirim
- **Delay acak** antar email untuk menghindari spam filter
- **Log pengiriman** otomatis (file `sent_log.csv`)
- **Pratinjau email** di terminal maupun browser sebelum mengirim
- **Statistik CSV** — lihat berapa perusahaan yang punya email

---

## Struktur Proyek

```
email-broadcast/
├── broadcast.py                  ← Script utama pengiriman email
├── preview.py                    ← Pratinjau email & statistik CSV
├── requirements.txt              ← Dependensi Python
├── config.env                    ← Contoh konfigurasi (salin ke .env)
├── .env                          ← Konfigurasi rahasia (TIDAK di-commit)
├── .gitignore
├── cv.pdf                        ← File CV Anda (letakkan di sini)
├── sent_log.csv                  ← Log pengiriman (dibuat otomatis)
├── broadcast.log                 ← Log proses (dibuat otomatis)
├── templates/
│   ├── email_html.html           ← Template email HTML
│   └── email_plain.txt          ← Template email plain text
└── software-house_bali-...csv   ← Contoh file data perusahaan
```

---

## Prasyarat

- **Python 3.10+** — [download di python.org](https://www.python.org/downloads/)
- **Akun Gmail** dengan **App Password** (bukan password utama)
- **File CV dalam format PDF**

---

## Instalasi

### 1. Clone atau unduh proyek ini

```bash
cd email-broadcast
```

### 2. Buat virtual environment (disarankan)

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

### 3. Install dependensi

```bash
pip install -r requirements.txt
```

---

## Konfigurasi

### Langkah 1 — Salin file contoh konfigurasi

```bash
copy config.env .env        # Windows
cp config.env .env          # macOS/Linux
```

### Langkah 2 — Edit file `.env`

Buka `.env` dengan teks editor dan isi semua nilai:

```env
# ── SMTP (Gmail) ──────────────────────────────
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true

# ── Akun Pengirim ─────────────────────────────
SENDER_EMAIL=emailanda@gmail.com
SENDER_PASSWORD=xxxx xxxx xxxx xxxx      # App Password Gmail (16 karakter)

# ── Data Pelamar ──────────────────────────────
APPLICANT_NAME=Budi Santoso
APPLICANT_PHONE=+62 812-3456-7890
APPLICANT_POSITION=Full Stack Developer
APPLICANT_LINKEDIN=https://linkedin.com/in/budisantoso
APPLICANT_PORTFOLIO=https://budisantoso.dev
APPLICANT_GITHUB=https://github.com/budisantoso

# ── Pengaturan Pengiriman ─────────────────────
DELAY_BETWEEN_EMAILS=10          # Jeda antar email (detik)
RANDOM_DELAY_MAX=5               # Jeda acak tambahan (detik)
CV_FILE_PATH=cv.pdf              # Nama file CV
DRY_RUN=false                    # true = simulasi saja
MAX_EMAILS_PER_SESSION=0         # 0 = tidak terbatas
```

### Langkah 3 — Buat App Password Gmail

> ⚠️ **Wajib menggunakan App Password, bukan password utama Gmail!**

1. Buka [myaccount.google.com](https://myaccount.google.com)
2. Pilih **Security** → pastikan **2-Step Verification** sudah aktif
3. Di kotak pencarian halaman Security, ketik **"App passwords"**
4. Klik **App passwords** → pilih App: **Mail**, Device: **Windows Computer**
5. Klik **Generate** → salin 16 karakter yang muncul
6. Tempel ke `SENDER_PASSWORD` di file `.env` (boleh dengan atau tanpa spasi)

### Langkah 4 — Letakkan file CV

Salin file PDF CV Anda ke folder proyek:

```bash
copy "C:\Users\Anda\Documents\CV_Budi_Santoso.pdf" cv.pdf
```

Pastikan nama file cocok dengan nilai `CV_FILE_PATH` di `.env`.

---

## Cara Penggunaan

### Lihat statistik CSV (berapa yang punya email)

```bash
python preview.py --csv "software-house_bali-indonesia_20260306_141145.csv" stats
```

Output contoh:

```
=======================================================
  STATISTIK: software-house_bali-indonesia_20260306_141145.csv
=======================================================
  Total baris          : 12
  Memiliki email valid : 7
  Tidak ada email      : 5
=======================================================

  Daftar penerima (dengan email):
  No   Nama Perusahaan                               Email
  ---- --------------------------------------------- ---------------
  1    CV Sinar Teknologi Indonesia                  sintekstudio@gmail.com
  2    Mitrais                                       info@mitrais.com
  ...
```

---

### Pratinjau email (plain text)

```bash
python preview.py --csv "namafile.csv" email --to 0
```

`--to 0` artinya penerima pertama (index mulai dari 0).

---

### Pratinjau email (HTML di browser)

```bash
python preview.py --csv "namafile.csv" html --to 0
```

Browser akan membuka pratinjau tampilan email yang akan diterima penerima.

---

### Dry run (simulasi tanpa kirim)

```bash
python broadcast.py --csv "namafile.csv" --dry-run
```

Semua langkah berjalan normal, tapi email **tidak benar-benar dikirim**. Log tetap ditulis dengan status `DRY_RUN`.

---

### Kirim email sungguhan

```bash
python broadcast.py --csv "namafile.csv"
```

---

### Batasi jumlah email per sesi

```bash
python broadcast.py --csv "namafile.csv" --limit 5
```

Hanya mengirim ke 5 penerima pertama.

---

### Lanjutkan dari sesi sebelumnya (resume)

Jika sesi sebelumnya terhenti di tengah, gunakan `--resume` untuk melanjutkan dan melewati email yang sudah berhasil dikirim:

```bash
python broadcast.py --csv "namafile.csv" --resume
```

---

### Kombinasi opsi

```bash
# Dry run + batasi 3 email
python broadcast.py --csv "namafile.csv" --dry-run --limit 3

# Resume + batasi 10 email
python broadcast.py --csv "namafile.csv" --resume --limit 10
```

---

## File Log

### `sent_log.csv`

Setiap pengiriman dicatat otomatis:

| Kolom          | Keterangan                          |
| -------------- | ----------------------------------- |
| `timestamp`    | Waktu pengiriman (ISO 8601)         |
| `company_name` | Nama perusahaan                     |
| `email`        | Alamat email penerima               |
| `status`       | `SUCCESS`, `FAILED`, atau `DRY_RUN` |
| `note`         | Catatan tambahan jika ada error     |

### `broadcast.log`

Log proses lengkap dengan timestamp, berguna untuk debugging.

---

## Kustomisasi Template

### Template HTML

Edit file `templates/email_html.html`. Warna, layout, dan teks bisa diubah sesuai kebutuhan.

### Template Plain Text

Edit file `templates/email_plain.txt`.

### Variabel Tersedia di Template

| Placeholder               | Diisi dengan                            |
| ------------------------- | --------------------------------------- |
| `{{COMPANY_NAME}}`        | Nama perusahaan dari CSV                |
| `{{APPLICANT_NAME}}`      | Nilai `APPLICANT_NAME` dari `.env`      |
| `{{APPLICANT_POSITION}}`  | Nilai `APPLICANT_POSITION` dari `.env`  |
| `{{APPLICANT_PHONE}}`     | Nilai `APPLICANT_PHONE` dari `.env`     |
| `{{SENDER_EMAIL}}`        | Nilai `SENDER_EMAIL` dari `.env`        |
| `{{APPLICANT_LINKEDIN}}`  | Nilai `APPLICANT_LINKEDIN` dari `.env`  |
| `{{APPLICANT_PORTFOLIO}}` | Nilai `APPLICANT_PORTFOLIO` dari `.env` |
| `{{APPLICANT_GITHUB}}`    | Nilai `APPLICANT_GITHUB` dari `.env`    |

---

## Format CSV yang Didukung

Script membaca kolom-kolom berikut dari CSV:

| Kolom     | Wajib | Keterangan                     |
| --------- | ----- | ------------------------------ |
| `name`    | ✅    | Nama perusahaan                |
| `email`   | ✅    | Email perusahaan               |
| `website` | ❌    | Website (opsional, untuk info) |
| `address` | ❌    | Alamat (opsional, untuk info)  |

Kolom lain akan diabaikan. Perusahaan tanpa email valid akan otomatis dilewati.

---

## Tips & Praktik Terbaik

### Hindari Spam

- Gunakan **delay 10–30 detik** antar email (`DELAY_BETWEEN_EMAILS`)
- Batasi **tidak lebih dari 100 email per hari** via Gmail
- Personalkan subject line di `broadcast.py` jika perlu

### Keamanan

- **Jangan pernah commit file `.env`** ke Git (sudah ada di `.gitignore`)
- Gunakan selalu **App Password**, bukan password utama Gmail
- Jangan bagikan file `.env` ke siapapun

### Sebelum Kirim Massal

1. Jalankan `stats` untuk cek jumlah penerima
2. Jalankan `html` untuk pratinjau tampilan email
3. Jalankan `--dry-run --limit 3` untuk simulasi akhir
4. Baru jalankan `broadcast.py` tanpa flag dry-run

---

## Troubleshooting

### Error: `SMTPAuthenticationError`

- Pastikan App Password sudah benar (16 karakter, tanpa spasi)
- Pastikan 2-Step Verification Gmail sudah aktif
- Pastikan bukan password utama Gmail yang dipakai

### Error: `File CV tidak ditemukan`

- Pastikan file `cv.pdf` ada di folder proyek
- Atau ubah `CV_FILE_PATH` di `.env` ke path yang benar

### Error: `No module named 'dotenv'`

```bash
pip install python-dotenv
```

### Email masuk ke folder Spam penerima

- Kurangi frekuensi pengiriman (`DELAY_BETWEEN_EMAILS=30`)
- Batasi jumlah pengiriman per hari
- Pastikan konten email tidak mengandung kata-kata yang sering ditandai spam

---

## Lisensi

Bebas digunakan untuk keperluan pribadi mencari pekerjaan. Tidak untuk spam komersial.
