"""LEGACY: audit output eksperimen lama.

Skrip ini merujuk folder `kaggle_outputs/` dan nama CSV dari run terdahulu
(hasil_subcpmk_5mk.csv, ringkasan_5mk.csv, dst.) yang tidak lagi menjadi
keluaran aktif. Disimpan hanya sebagai riwayat; jangan dipakai untuk
mereproduksi hasil terbaru.
"""

import sys
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 90)

fp = "kaggle_outputs/"

sub = pd.read_csv(fp + "hasil_subcpmk_5mk.csv")
cpmk = pd.read_csv(fp + "hasil_cpmk_5mk.csv")
ring = pd.read_csv(fp + "ringkasan_5mk.csv")
gap = pd.read_csv(fp + "gap_kurikulum_5mk.csv")

print("=== DISTRIBUSI STATUS ===")
for nama, df in [("CPMK", cpmk), ("Sub-CPMK", sub)]:
    print(f"\n{nama}: n={len(df)}")
    print(df.groupby(["Tipe", "Status"])["Similarity"].agg(["count", "min", "max", "mean"]).round(3))

print("\n=== RINGKASAN ===")
print(ring.to_string(index=False))

print("\n=== SEPARASI THRESHOLD (Sub-CPMK) ===")
s = sub.sort_values("Similarity")["Similarity"].values
import numpy as np
for lo, hi in [(0.40, 0.48), (0.44, 0.50), (0.60, 0.68)]:
    print(f"  nilai di [{lo},{hi}): {((s >= lo) & (s < hi)).sum()}")

print("\n=== GAP per MK/arah ===")
print(gap.groupby(["Kode_MK", "Tipe", "Arah"]).size().to_string())

print("\n=== TOP 12 SKOR TERTINGGI yg BUKAN Setara? (cek false negative) ===")
print("(kosong = semua skor tinggi sudah Setara)")

print("\n=== PASANGAN SKOR RENDAH TAPI KODE MIRIP (kandidat threshold terlalu tinggi) ===")
low = sub[sub["Similarity"] < 0.65].sort_values("Similarity", ascending=False).head(12)
for _, r in low.iterrows():
    print(f"{r['Kode_MK']:20s} {r['Similarity']:.3f} {r['Status']:20s}")
    print(f"   A {r['Kode_A']}: {str(r['Teks_A'])[:110]}")
    print(f"   B {r['Kode_B']}: {str(r['Teks_B'])[:110]}")

print("\n=== PASANGAN SETARA ACAK 10 (cek plausibility) ===")
eq = sub[sub["Status"] == "Sama / Setara"]
n = min(10, len(eq))
for _, r in eq.sample(n, random_state=1).iterrows():
    print(f"{r['Kode_MK']:20s} {r['Similarity']:.3f}")
    print(f"   A {r['Kode_A']}: {str(r['Teks_A'])[:110]}")
    print(f"   B {r['Kode_B']}: {str(r['Teks_B'])[:110]}")

print("\n=== GAP TERATAS (skor tertinggi di antara GAP, cek false positive) ===")
g = gap[gap["Tipe"] == "Sub-CPMK"].sort_values("Similarity", ascending=False).head(10)
for _, r in g.iterrows():
    print(f"{r['Kode_MK']:20s} {r['Similarity']:.3f} {r['Arah']:18s}")
    txt = r["Teks_A"] if r["Arah"] == "Hanya di Univ A" else r["Teks_B"]
    print(f"   {str(txt)[:120]}")
    print(f"   vs nearest {r['Kode_B'] if r['Arah']=='Hanya di Univ A' else r['Kode_A']}: "
          f"{str(r['Teks_B'] if r['Arah']=='Hanya di Univ A' else r['Teks_A'])[:100]}")
