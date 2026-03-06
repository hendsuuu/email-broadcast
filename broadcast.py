#!/usr/bin/env python3
"""
Email Broadcast - Lamaran Pekerjaan
====================================
Kirim email lamaran kerja + CV ke banyak perusahaan sekaligus
berdasarkan data dari file CSV hasil web scraping Google Maps.

Penggunaan:
    python broadcast.py --csv data.csv
    python broadcast.py --csv data.csv --dry-run
    python broadcast.py --csv data.csv --limit 10
    python broadcast.py --csv data.csv --resume
"""

import os
import csv
import sys
import time
import random
import logging
import argparse
import smtplib
import re
from datetime import datetime
from pathlib import Path
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Manual load .env if python-dotenv not installed
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    os.environ.setdefault(key.strip(), val.strip())


# ──────────────────────────────────────────────
# LOGGING SETUP
# ──────────────────────────────────────────────
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("broadcast.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# KONFIGURASI
# ──────────────────────────────────────────────
class Config:
    """Ambil konfigurasi dari environment variables / .env"""

    SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USE_TLS: bool = os.getenv("SMTP_USE_TLS", "true").lower() == "true"

    SENDER_EMAIL: str = os.getenv("SENDER_EMAIL", "")
    SENDER_PASSWORD: str = os.getenv("SENDER_PASSWORD", "")

    APPLICANT_NAME: str = os.getenv("APPLICANT_NAME", "")
    APPLICANT_PHONE: str = os.getenv("APPLICANT_PHONE", "")
    APPLICANT_POSITION: str = os.getenv("APPLICANT_POSITION", "")
    APPLICANT_LINKEDIN: str = os.getenv("APPLICANT_LINKEDIN", "")
    APPLICANT_PORTFOLIO: str = os.getenv("APPLICANT_PORTFOLIO", "")
    APPLICANT_GITHUB: str = os.getenv("APPLICANT_GITHUB", "")

    DELAY_BETWEEN_EMAILS: int = int(os.getenv("DELAY_BETWEEN_EMAILS", "10"))
    RANDOM_DELAY_MAX: int = int(os.getenv("RANDOM_DELAY_MAX", "5"))
    CV_FILE_PATH: str = os.getenv("CV_FILE_PATH", "cv.pdf")
    DRY_RUN: bool = os.getenv("DRY_RUN", "false").lower() == "true"
    MAX_EMAILS_PER_SESSION: int = int(os.getenv("MAX_EMAILS_PER_SESSION", "0"))

    def validate(self) -> list[str]:
        errors = []
        if not self.SENDER_EMAIL:
            errors.append("SENDER_EMAIL belum diisi di file .env")
        if not self.SENDER_PASSWORD:
            errors.append("SENDER_PASSWORD belum diisi di file .env")
        if not self.APPLICANT_NAME:
            errors.append("APPLICANT_NAME belum diisi di file .env")
        if not self.APPLICANT_POSITION:
            errors.append("APPLICANT_POSITION belum diisi di file .env")
        if not self.APPLICANT_PHONE:
            errors.append("APPLICANT_PHONE belum diisi di file .env")
        if not self.DRY_RUN:
            cv = Path(self.CV_FILE_PATH)
            if not cv.exists():
                errors.append(
                    f"File CV tidak ditemukan: '{self.CV_FILE_PATH}'. "
                    "Letakkan file CV di folder ini atau ubah CV_FILE_PATH di .env"
                )
        return errors


# ──────────────────────────────────────────────
# TEMPLATE RENDERER
# ──────────────────────────────────────────────
def load_template(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def render_template(template: str, variables: dict) -> str:
    """Ganti semua placeholder {{KEY}} dengan nilai dari variables."""
    result = template
    for key, value in variables.items():
        result = result.replace(f"{{{{{key}}}}}", value or "")

    # Hapus baris {{#if ...}} / {{/if}} sederhana
    result = re.sub(r"\{\{#if [^}]+\}\}\n?", "", result)
    result = re.sub(r"\{\{/if\}\}\n?", "", result)
    return result


def build_variables(cfg: Config, company_name: str) -> dict:
    return {
        "COMPANY_NAME": company_name,
        "APPLICANT_NAME": cfg.APPLICANT_NAME,
        "APPLICANT_POSITION": cfg.APPLICANT_POSITION,
        "APPLICANT_PHONE": cfg.APPLICANT_PHONE,
        "SENDER_EMAIL": cfg.SENDER_EMAIL,
        "APPLICANT_LINKEDIN": cfg.APPLICANT_LINKEDIN,
        "APPLICANT_PORTFOLIO": cfg.APPLICANT_PORTFOLIO,
        "APPLICANT_GITHUB": cfg.APPLICANT_GITHUB,
    }


# ──────────────────────────────────────────────
# EMAIL BUILDER
# ──────────────────────────────────────────────
def build_email(
    cfg: Config,
    recipient: str,
    company_name: str,
    html_template: str,
    plain_template: str,
) -> MIMEMultipart:
    variables = build_variables(cfg, company_name)

    subject = (
        f"Lamaran Pekerjaan – {cfg.APPLICANT_POSITION} – {cfg.APPLICANT_NAME}"
    )

    html_body = render_template(html_template, variables)
    plain_body = render_template(plain_template, variables)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{cfg.APPLICANT_NAME} <{cfg.SENDER_EMAIL}>"
    msg["To"] = recipient

    # Plain text fallback
    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    # HTML versi (prioritas tinggi)
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    # Lampirkan CV jika ada dan bukan dry run
    cv_path = Path(cfg.CV_FILE_PATH)
    if cv_path.exists():
        msg = MIMEMultipart("mixed")
        msg["Subject"] = subject
        msg["From"] = f"{cfg.APPLICANT_NAME} <{cfg.SENDER_EMAIL}>"
        msg["To"] = recipient

        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(plain_body, "plain", "utf-8"))
        alt.attach(MIMEText(html_body, "html", "utf-8"))
        msg.attach(alt)

        with open(cv_path, "rb") as f:
            attachment = MIMEBase("application", "octet-stream")
            attachment.set_payload(f.read())
        encoders.encode_base64(attachment)
        attachment.add_header(
            "Content-Disposition",
            "attachment",
            filename=f"CV_{cfg.APPLICANT_NAME.replace(' ', '_')}.pdf",
        )
        msg.attach(attachment)

    return msg


# ──────────────────────────────────────────────
# CSV READER
# ──────────────────────────────────────────────
def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def read_recipients(csv_path: str) -> list[dict]:
    """
    Baca CSV dan kembalikan list dict berisi:
      - company_name
      - email
      - website
      - address
    Hanya baris yang memiliki email valid yang diambil.
    """
    recipients = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row.get("email", "").strip()
            if email and is_valid_email(email):
                recipients.append(
                    {
                        "company_name": row.get("name", "Perusahaan").strip(),
                        "email": email,
                        "website": row.get("website", "").strip(),
                        "address": row.get("address", "").strip(),
                    }
                )
    return recipients


# ──────────────────────────────────────────────
# SENT LOG
# ──────────────────────────────────────────────
SENT_LOG_PATH = "sent_log.csv"
SENT_LOG_FIELDS = ["timestamp", "company_name", "email", "status", "note"]


def load_sent_emails() -> set[str]:
    """Kembalikan set email yang sudah pernah dikirim."""
    sent = set()
    log_file = Path(SENT_LOG_PATH)
    if log_file.exists():
        with open(log_file, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("status") == "SUCCESS":
                    sent.add(row["email"].strip().lower())
    return sent


def append_sent_log(entry: dict):
    log_file = Path(SENT_LOG_PATH)
    write_header = not log_file.exists()
    with open(log_file, "a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SENT_LOG_FIELDS)
        if write_header:
            writer.writeheader()
        writer.writerow(entry)


# ──────────────────────────────────────────────
# SMTP SENDER
# ──────────────────────────────────────────────
class SMTPSender:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._server: smtplib.SMTP | None = None

    def connect(self):
        logger.info(
            f"Menghubungkan ke SMTP {self.cfg.SMTP_HOST}:{self.cfg.SMTP_PORT}…")
        self._server = smtplib.SMTP(self.cfg.SMTP_HOST, self.cfg.SMTP_PORT)
        if self.cfg.SMTP_USE_TLS:
            self._server.ehlo()
            self._server.starttls()
            self._server.ehlo()
        self._server.login(self.cfg.SENDER_EMAIL, self.cfg.SENDER_PASSWORD)
        logger.info("✅ Berhasil login SMTP.")

    def send(self, msg: MIMEMultipart) -> bool:
        if self._server is None:
            raise RuntimeError("SMTP belum terhubung. Panggil connect() dulu.")
        try:
            self._server.send_message(msg)
            return True
        except smtplib.SMTPRecipientsRefused as e:
            logger.warning(f"Alamat email ditolak: {e}")
            return False
        except Exception as e:
            logger.error(f"Gagal mengirim: {e}")
            # Coba reconnect sekali
            try:
                self.connect()
                self._server.send_message(msg)
                return True
            except Exception as e2:
                logger.error(f"Retry gagal: {e2}")
                return False

    def close(self):
        if self._server:
            try:
                self._server.quit()
            except Exception:
                pass
            self._server = None


# ──────────────────────────────────────────────
# MAIN BROADCAST
# ──────────────────────────────────────────────
def run_broadcast(cfg: Config, csv_path: str, resume: bool, limit: int):
    # Validate config
    errors = cfg.validate()
    if errors:
        logger.error("Konfigurasi tidak lengkap:")
        for e in errors:
            logger.error(f"  • {e}")
        logger.error("Perbaiki file .env dan jalankan ulang.")
        sys.exit(1)

    # Load templates
    tpl_html = load_template("templates/email_html.html")
    tpl_plain = load_template("templates/email_plain.txt")

    # Read recipients
    recipients = read_recipients(csv_path)
    if not recipients:
        logger.error("Tidak ada penerima dengan email valid di CSV.")
        sys.exit(1)
    logger.info(f"Total penerima dengan email: {len(recipients)}")

    # Filter already sent
    sent_emails = load_sent_emails() if resume else set()
    pending = [r for r in recipients if r["email"].lower() not in sent_emails]
    skipped = len(recipients) - len(pending)
    if skipped > 0:
        logger.info(
            f"Melewati {skipped} email yang sudah pernah dikirim (--resume aktif).")

    if limit > 0:
        pending = pending[:limit]
        logger.info(f"Membatasi pengiriman ke {limit} email.")

    if not pending:
        logger.info("Tidak ada email yang perlu dikirim.")
        return

    mode_label = "DRY RUN (simulasi)" if cfg.DRY_RUN else "LIVE (kirim sungguhan)"
    logger.info(f"Mode: {mode_label}")
    logger.info(f"Akan mengirim ke {len(pending)} penerima…\n")

    sender = None if cfg.DRY_RUN else SMTPSender(cfg)
    if sender:
        sender.connect()

    success_count = 0
    fail_count = 0

    try:
        for idx, recipient in enumerate(pending, start=1):
            company_name = recipient["company_name"]
            email = recipient["email"]

            logger.info(
                f"[{idx}/{len(pending)}] {company_name} <{email}>"
            )

            if cfg.DRY_RUN:
                logger.info("  → [DRY RUN] Email TIDAK dikirim (simulasi).")
                append_sent_log(
                    {
                        "timestamp": datetime.now().isoformat(),
                        "company_name": company_name,
                        "email": email,
                        "status": "DRY_RUN",
                        "note": "Simulasi - tidak benar-benar dikirim",
                    }
                )
                success_count += 1
            else:
                msg = build_email(cfg, email, company_name,
                                  tpl_html, tpl_plain)
                ok = sender.send(msg)
                status = "SUCCESS" if ok else "FAILED"
                note = "" if ok else "Gagal kirim"
                logger.info(f"  → {'✅ Terkirim' if ok else '❌ Gagal'}")
                append_sent_log(
                    {
                        "timestamp": datetime.now().isoformat(),
                        "company_name": company_name,
                        "email": email,
                        "status": status,
                        "note": note,
                    }
                )
                if ok:
                    success_count += 1
                else:
                    fail_count += 1

            # Delay sebelum email berikutnya
            if idx < len(pending):
                delay = cfg.DELAY_BETWEEN_EMAILS + \
                    random.randint(0, cfg.RANDOM_DELAY_MAX)
                logger.info(f"  → Menunggu {delay} detik…\n")
                time.sleep(delay)

    except KeyboardInterrupt:
        logger.warning("\nProses dihentikan oleh pengguna.")
    finally:
        if sender:
            sender.close()

    # Summary
    logger.info("\n" + "=" * 50)
    logger.info(f"SELESAI — Berhasil: {success_count} | Gagal: {fail_count}")
    logger.info(f"Log tersimpan di: {SENT_LOG_PATH}")
    logger.info("=" * 50)


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="📧 Email Broadcast Lamaran Pekerjaan",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh:
  python broadcast.py --csv data.csv
  python broadcast.py --csv data.csv --dry-run
  python broadcast.py --csv data.csv --limit 5
  python broadcast.py --csv data.csv --resume
        """,
    )
    parser.add_argument(
        "--csv",
        required=True,
        metavar="FILE",
        help="Path ke file CSV sumber data perusahaan",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulasi tanpa benar-benar mengirim email",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        metavar="N",
        help="Batasi jumlah email yang dikirim dalam satu sesi (0 = tidak terbatas)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Lewati email yang sudah pernah berhasil dikirim (baca sent_log.csv)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    cfg = Config()

    # Override dari argumen CLI
    if args.dry_run:
        cfg.DRY_RUN = True
    if args.limit > 0:
        cfg.MAX_EMAILS_PER_SESSION = args.limit

    run_broadcast(
        cfg=cfg,
        csv_path=args.csv,
        resume=args.resume,
        limit=args.limit or cfg.MAX_EMAILS_PER_SESSION,
    )


if __name__ == "__main__":
    main()
