"""Unduh output kernel Kaggle ke folder lokal.

Jalankan dari root proyek:

    python src/kaggle/fetch_kaggle_outputs.py
    python src/kaggle/fetch_kaggle_outputs.py --slug user/kernel --out outputs/kaggle/fetch
"""

import argparse
import time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi


def status(api, slug):
    for _ in range(5):
        try:
            st = api.kernels_status(slug)
            return st.get("status") if isinstance(st, dict) else getattr(st, "status", str(st))
        except Exception as exc:
            print("status err:", type(exc).__name__, flush=True)
            time.sleep(10)
    return None


def main():
    parser = argparse.ArgumentParser(description="Unduh output kernel Kaggle")
    parser.add_argument("--slug", default="dzikribassyril/uji-model-skripsi")
    parser.add_argument("--out", type=Path, default=Path("outputs/kaggle/fetch"))
    args = parser.parse_args()

    api = KaggleApi()
    api.authenticate()

    last = None
    for i in range(60):
        current = status(api, args.slug)
        if current != last:
            print(f"[{i * 10}s] {current}", flush=True)
            last = current
        if current in ("complete", "error", "failed", "canceled"):
            break
        time.sleep(10)

    args.out.mkdir(parents=True, exist_ok=True)
    for _ in range(5):
        try:
            api.kernels_output(args.slug, path=str(args.out))
            print("downloaded:", sorted(p.name for p in args.out.iterdir()), flush=True)
            break
        except Exception as exc:
            print("output err:", type(exc).__name__, flush=True)
            time.sleep(10)

    print("final:", last, flush=True)


if __name__ == "__main__":
    main()
