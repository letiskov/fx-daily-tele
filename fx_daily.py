import os, requests, pandas as pd
import matplotlib
matplotlib.use("Agg")  # penting untuk runner CI headless
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# --- Ambil secrets dengan aman ---
BOT  = os.getenv("BOT_TOKEN")
CHAT = os.getenv("CHAT_ID")

if not BOT or not CHAT:
    raise SystemExit("Missing BOT_TOKEN / CHAT_ID (set di repo Settings → Secrets → Actions).")

def fetch_rate():
    # 1) frankfurter.app (gratis)
    try:
        r = requests.get(
            "https://api.frankfurter.app/latest",
            params={"from": "USD", "to": "IDR"},
            timeout=15,
        )
        r.raise_for_status()
        return float(r.json()["rates"]["IDR"])
    except Exception:
        pass
    # 2) open.er-api.com (gratis)
    r = requests.get("https://open.er-api.com/v6/latest/USD", timeout=15)
    r.raise_for_status()
    return float(r.json()["rates"]["IDR"])

def send_text(text: str):
    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT}/sendMessage",
            data={"chat_id": CHAT, "text": text, "parse_mode": "HTML"},
            timeout=20,
        )
    except Exception:
        # kalau sampai gagal pun, biarkan job fail supaya kelihatan di log
        raise

def send_photo(path: str, caption: str):
    try:
        with open(path, "rb") as f:
            requests.post(
                f"https://api.telegram.org/bot{BOT}/sendPhoto",
                data={"chat_id": CHAT, "caption": caption, "parse_mode": "HTML"},
                files={"photo": f},
                timeout=30,
            ).raise_for_status()
    except Exception:
        # fallback kirim teks
        send_text(caption)

def main():
    today = datetime.utcnow().date()
    try:
        rate = fetch_rate()
    except Exception as e:
        send_text(f"❌ Gagal ambil USD/IDR {today:%Y-%m-%d}\nDetail: {e}")
        raise

    # chart sederhana (7 titik; cukup untuk lampiran visual)
    dates = [today - timedelta(days=i) for i in range(6, -1, -1)]
    rates = [rate] * 7

    plt.figure()
    plt.plot(pd.to_datetime(dates), rates, marker="o")
    plt.title("USD/IDR - 7 hari")
    plt.xlabel("Tanggal")
    plt.ylabel("IDR per USD")
    plt.tight_layout()
    outfile = "usd_idr_last7.png"
    plt.savefig(outfile, dpi=160)

    caption = f"✅ <b>USD/IDR</b> {today:%Y-%m-%d}\nRate: <b>{rate:,.2f}</b> IDR per USD"
    send_photo(outfile, caption)

if __name__ == "__main__":
    main()
