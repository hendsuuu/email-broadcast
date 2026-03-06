#!/usr/bin/env python3
"""
preview.py — Pratinjau email dan statistik CSV
================================================
Gunakan sebelum broadcast untuk:
  1. Lihat statistik data CSV (berapa yang punya email)
  2. Pratinjau email ke satu penerima
  3. Generate HTML preview di browser

Penggunaan:
    python preview.py --csv data.csv stats
    python preview.py --csv data.csv email --to 0
    python preview.py --csv data.csv html
"""

import os
import sys
import csv
import re
import webbrowser
import argparse
import tempfile
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, val = line.partition("=")
                    os.environ.setdefault(key.strip(), val.strip())


# ─────────────────────────────────
# Helpers (sama seperti broadcast.py)
# ─────────────────────────────────
def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email.strip()))


def read_csv(csv_path: str) -> tuple[list[dict], list[dict]]:
    """Kembalikan (dengan_email, tanpa_email)."""
    with_email, without_email = [], []
    with open(csv_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            email = row.get("email", "").strip()
            if email and is_valid_email(email):
                with_email.append(row)
            else:
                without_email.append(row)
    return with_email, without_email


def load_template(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def render_template(template: str, variables: dict) -> str:
    result = template
    for key, value in variables.items():
        result = result.replace(f"{{{{{key}}}}}", value or "")
    result = re.sub(r"\{\{#if [^}]+\}\}\n?", "", result)
    result = re.sub(r"\{\{/if\}\}\n?", "", result)
    return result


def get_variables(company_name: str) -> dict:
    return {
        "COMPANY_NAME": company_name,
        "APPLICANT_NAME": os.getenv("APPLICANT_NAME", "(nama Anda)"),
        "APPLICANT_POSITION": os.getenv("APPLICANT_POSITION", "(posisi)"),
        "APPLICANT_PHONE": os.getenv("APPLICANT_PHONE", "(telepon)"),
        "SENDER_EMAIL": os.getenv("SENDER_EMAIL", "(email Anda)"),
        "APPLICANT_LINKEDIN": os.getenv("APPLICANT_LINKEDIN", ""),
        "APPLICANT_PORTFOLIO": os.getenv("APPLICANT_PORTFOLIO", ""),
        "APPLICANT_GITHUB": os.getenv("APPLICANT_GITHUB", ""),
    }


# ─────────────────────────────────
# Sub-commands
# ─────────────────────────────────
def cmd_stats(csv_path: str):
    with_email, without_email = read_csv(csv_path)
    total = len(with_email) + len(without_email)

    print(f"\n{'='*55}")
    print(f"  STATISTIK: {Path(csv_path).name}")
    print(f"{'='*55}")
    print(f"  Total baris          : {total}")
    print(f"  Memiliki email valid : {len(with_email)}")
    print(f"  Tidak ada email      : {len(without_email)}")
    print(f"{'='*55}\n")

    if with_email:
        print("  Daftar penerima (dengan email):")
        print(f"  {'No':<4} {'Nama Perusahaan':<45} {'Email'}")
        print(f"  {'-'*4} {'-'*45} {'-'*30}")
        for i, row in enumerate(with_email, 1):
            name = row.get("name", "?")[:44]
            email = row.get("email", "")
            print(f"  {i:<4} {name:<45} {email}")
    print()


def cmd_email(csv_path: str, index: int):
    with_email, _ = read_csv(csv_path)
    if not with_email:
        print("Tidak ada penerima dengan email.")
        return
    if index >= len(with_email):
        print(f"Index {index} tidak ada. Maksimum: {len(with_email)-1}")
        return

    row = with_email[index]
    company = row.get("name", "?")
    email = row.get("email", "")

    tpl = load_template("templates/email_plain.txt")
    body = render_template(tpl, get_variables(company))

    subject = f"Lamaran Pekerjaan – {os.getenv('APPLICANT_POSITION','Posisi')} – {os.getenv('APPLICANT_NAME','Nama')}"

    print(f"\n{'='*55}")
    print("  PRATINJAU EMAIL (Plain Text)")
    print(f"{'='*55}")
    print(f"  To      : {email}")
    print(f"  Subject : {subject}")
    print(f"  CV      : {os.getenv('CV_FILE_PATH', 'cv.pdf')}")
    print(f"{'='*55}")
    print(body)


def cmd_html(csv_path: str, index: int):
    with_email, _ = read_csv(csv_path)
    if not with_email:
        print("Tidak ada penerima dengan email.")
        return
    if index >= len(with_email):
        print(f"Index {index} tidak ada. Maksimum: {len(with_email)-1}")
        return

    row = with_email[index]
    company = row.get("name", "?")

    tpl = load_template("templates/email_html.html")
    html = render_template(tpl, get_variables(company))

    tmp = tempfile.NamedTemporaryFile(
        delete=False, suffix=".html", mode="w", encoding="utf-8"
    )
    tmp.write(html)
    tmp.close()

    print(f"Membuka pratinjau HTML di browser: {tmp.name}")
    webbrowser.open(f"file://{tmp.name}")


# ─────────────────────────────────
# CLI
# ─────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Pratinjau email & statistik CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Contoh:
  python preview.py --csv data.csv stats
  python preview.py --csv data.csv email --to 0
  python preview.py --csv data.csv html --to 0
        """,
    )
    parser.add_argument("--csv", required=True,
                        metavar="FILE", help="Path ke file CSV")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("stats", help="Tampilkan statistik CSV")

    p_email = sub.add_parser(
        "email", help="Pratinjau email plain text ke penerima ke-N")
    p_email.add_argument("--to", type=int, default=0,
                         metavar="N", help="Index penerima (mulai 0)")

    p_html = sub.add_parser("html", help="Pratinjau email HTML di browser")
    p_html.add_argument("--to", type=int, default=0,
                        metavar="N", help="Index penerima (mulai 0)")

    args = parser.parse_args()

    if not args.cmd:
        parser.print_help()
        return

    if args.cmd == "stats":
        cmd_stats(args.csv)
    elif args.cmd == "email":
        cmd_email(args.csv, args.to)
    elif args.cmd == "html":
        cmd_html(args.csv, args.to)


if __name__ == "__main__":
    main()
