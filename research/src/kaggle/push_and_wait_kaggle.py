"""Push notebook ke Kaggle, tunggu eksekusi, lalu unduh output.

Jalankan dari root proyek:

    python src/kaggle/push_and_wait_kaggle.py
    python src/kaggle/push_and_wait_kaggle.py --notebook notebooks/04_komparasi_5mk_embedding.ipynb
"""

import argparse
import json
import shutil
import time
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

SLUG = "dzikribassyril/uji-model-skripsi"


def main():
    parser = argparse.ArgumentParser(description="Push dan pantau kernel Kaggle")
    parser.add_argument("--notebook", type=Path,
                        default=Path("notebooks/04_komparasi_5mk_embedding.ipynb"))
    parser.add_argument("--staging", type=Path, default=Path("outputs/kaggle/push"))
    parser.add_argument("--out", type=Path, default=Path("outputs/kaggle/fetch"))
    parser.add_argument("--slug", default=SLUG)
    args = parser.parse_args()

    if not args.notebook.exists():
        raise SystemExit(f"Notebook tidak ditemukan: {args.notebook}")

    args.staging.mkdir(parents=True, exist_ok=True)
    code_file = "Uji_Model_Skripsi.ipynb"
    shutil.copyfile(args.notebook, args.staging / code_file)

    meta = {
        "id": args.slug,
        "title": "Uji Model Skripsi",
        "code_file": code_file,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_internet": True,
    }
    (args.staging / "kernel-metadata.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8")

    api = KaggleApi()
    api.authenticate()

    print("Pushing and running on Kaggle...", flush=True)
    print("push ok:", api.kernels_push(str(args.staging)), flush=True)

    status = None
    for i in range(150):
        st = api.kernels_status(args.slug)
        current = st.get("status") if isinstance(st, dict) else getattr(st, "status", str(st))
        if current != status:
            print(f"[{i * 10}s] {current}", flush=True)
            status = current
        if current in ("complete", "error", "failed", "canceled"):
            break
        time.sleep(10)

    args.out.mkdir(parents=True, exist_ok=True)
    try:
        api.kernels_output(args.slug, path=str(args.out))
        print("downloaded:", sorted(p.name for p in args.out.iterdir()), flush=True)
    except Exception as exc:
        print("output download failed:", exc, flush=True)

    print("final status:", status, flush=True)


if __name__ == "__main__":
    main()
