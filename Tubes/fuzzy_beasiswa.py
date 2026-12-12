
from fuzzy_beasiswa import MF_IPK, MF_GAJI, MF_NK, FOLDER
import matplotlib.pyplot as plt
import matplotlib
import os
import sys
import pandas as pd

FOLDER = os.path.dirname(os.path.abspath(__file__))
FILE_INPUT = os.path.join(FOLDER, "beasiswa_ukt.xlsx")
FILE_OUTPUT = os.path.join(FOLDER, "peringkat.xlsx")
JUMLAH_TERBAIK = 10
LANGKAH_COG = 0.1


def trapesium(x, a, b, c, d):
    """Fungsi keanggotaan trapesium dengan titik a <= b <= c <= d.
    Jika a == b, sisi kiri dianggap tegak (bahu kiri).
    Jika c == d, sisi kanan dianggap tegak (bahu kanan)."""
    if x < a or x > d:
        return 0.0
    if b <= x <= c:                       # puncak datar
        return 1.0
    if x < b:                             # sisi naik: (x - a) / (b - a)
        return (x - a) / (b - a)
    return (d - x) / (d - c)              # sisi turun: -(x - d) / (d - c)


def segitiga(x, a, b, c):
    """Fungsi keanggotaan segitiga = trapesium dengan puncak tunggal b."""
    return trapesium(x, a, b, b, c)


INF = float("inf")

# Input 1: IPK, semesta [0, 4]
MF_IPK = {
    "Kurang":      (trapesium, (0.00, 0.00, 2.75, 3.00)),
    "Cukup":       (segitiga,  (2.75, 3.00, 3.25)),
    "Baik":        (segitiga,  (3.00, 3.25, 3.50)),
    "Sangat Baik": (trapesium, (3.25, 3.50, 4.00, 4.00)),
}

# Input 2: Penghasilan orang tua (juta Rp/bulan), semesta [0, tak hingga)
MF_GAJI = {
    "Kecil":        (trapesium, (0.0, 0.0, 2.0, 4.0)),
    "Sedang":       (trapesium, (2.0, 4.0, 6.0, 8.0)),
    "Besar":        (trapesium, (6.0, 8.0, 11.0, 13.0)),
    "Sangat Besar": (trapesium, (11.0, 13.0, INF, INF)),
}

# Output: Nilai Kelayakan (NK), semesta [0, 100]
MF_NK = {
    "Sangat Rendah": (trapesium, (0, 0, 10, 30)),
    "Rendah":        (segitiga,  (10, 30, 50)),
    "Sedang":        (segitiga,  (30, 50, 70)),
    "Tinggi":        (segitiga,  (50, 70, 90)),
    "Sangat Tinggi": (trapesium, (70, 90, 100, 100)),
}
NK_MIN, NK_MAX = 0, 100

# Rule base 4 x 4 = 16 aturan:  IF IPK = i AND Gaji = g THEN NK = k
RULES = [
    ("Kurang",      "Kecil",        "Rendah"),
    ("Kurang",      "Sedang",       "Sangat Rendah"),
    ("Kurang",      "Besar",        "Sangat Rendah"),
    ("Kurang",      "Sangat Besar", "Sangat Rendah"),
    ("Cukup",       "Kecil",        "Sedang"),
    ("Cukup",       "Sedang",       "Rendah"),
    ("Cukup",       "Besar",        "Sangat Rendah"),
    ("Cukup",       "Sangat Besar", "Sangat Rendah"),
    ("Baik",        "Kecil",        "Tinggi"),
    ("Baik",        "Sedang",       "Sedang"),
    ("Baik",        "Besar",        "Rendah"),
    ("Baik",        "Sangat Besar", "Sangat Rendah"),
    ("Sangat Baik", "Kecil",        "Sangat Tinggi"),
    ("Sangat Baik", "Sedang",       "Tinggi"),
    ("Sangat Baik", "Besar",        "Sedang"),
    ("Sangat Baik", "Sangat Besar", "Rendah"),
]


def baca_data(path):
    """Membaca file Excel dan mengembalikan list of dict:
    [{'ID': ..., 'IPK': ..., 'Gaji': ...}, ...]"""
    df = pd.read_excel(path)
    kolom_id, kolom_ipk, kolom_gaji = df.columns[:3]   # ID, IPK, Penghasilan
    data = []
    for _, baris in df.iterrows():
        data.append({
            "ID": str(baris[kolom_id]),
            "IPK": float(baris[kolom_ipk]),
            "Gaji": float(baris[kolom_gaji]),
        })
    return data, (kolom_id, kolom_ipk, kolom_gaji)


def fuzzifikasi(nilai, himpunan):
    """Mengubah nilai crisp menjadi derajat keanggotaan untuk setiap
    nilai linguistik. Hasil: {'Kurang': 0.0, 'Cukup': 0.4, ...}"""
    return {label: fungsi(nilai, *param) for label, (fungsi, param) in himpunan.items()}


def inferensi(mu_ipk, mu_gaji):
    """Mengevaluasi seluruh rule. Untuk setiap rule, alpha = min(mu_ipk, mu_gaji).
    Rule-rule dengan konsekuen sama digabung dengan max.
    Hasil: (alpha per label output, daftar rule yang aktif)."""
    alpha_output = {label: 0.0 for label in MF_NK}
    rule_aktif = []
    for nomor, (ipk, gaji, nk) in enumerate(RULES, start=1):
        alpha = min(mu_ipk[ipk], mu_gaji[gaji])           # operator AND
        if alpha > 0:
            rule_aktif.append((nomor, ipk, gaji, nk, alpha))
        alpha_output[nk] = max(alpha_output[nk], alpha)   # agregasi OR
    return alpha_output, rule_aktif


def keanggotaan_output(y, alpha_output):
    """Derajat keanggotaan himpunan output hasil agregasi pada titik y:
    max_k ( min(alpha_k, mu_k(y)) )  -> implikasi min (clipping)."""
    nilai = 0.0
    for label, (fungsi, param) in MF_NK.items():
        nilai = max(nilai, min(alpha_output[label], fungsi(y, *param)))
    return nilai


def defuzzifikasi(alpha_output, langkah=LANGKAH_COG):
    """y* = sum(y * mu(y)) / sum(mu(y)) untuk y = 0, 0.1, ..., 100."""
    jumlah_titik = int(round((NK_MAX - NK_MIN) / langkah))
    pembilang, penyebut = 0.0, 0.0
    for i in range(jumlah_titik + 1):
        y = NK_MIN + i * langkah
        mu = keanggotaan_output(y, alpha_output)
        pembilang += y * mu
        penyebut += mu
    return pembilang / penyebut if penyebut > 0 else 0.0


def hitung_kelayakan(ipk, gaji):
    """Pipeline lengkap satu mahasiswa: fuzzifikasi -> inferensi -> defuzzifikasi."""
    mu_ipk = fuzzifikasi(ipk, MF_IPK)
    mu_gaji = fuzzifikasi(gaji, MF_GAJI)
    alpha_output, rule_aktif = inferensi(mu_ipk, mu_gaji)
    skor = defuzzifikasi(alpha_output)
    return skor, mu_ipk, mu_gaji, alpha_output, rule_aktif


def urutkan(data):
    """Urut skor terbesar. Jika skor sama (dibulatkan 4 desimal):
    penghasilan orang tua lebih kecil dulu, lalu IPK lebih tinggi."""
    return sorted(data, key=lambda d: (-round(d["Skor"], 4), d["Gaji"], -d["IPK"]))


def simpan_output(terbaik, nama_kolom, path):
    """Menyimpan 10 data terbaik ke peringkat.xlsx sesuai format soal."""
    kolom_id, kolom_ipk, kolom_gaji = nama_kolom
    baris = []
    for peringkat, d in enumerate(terbaik, start=1):
        baris.append({
            "Peringkat": peringkat,
            "ID": d["ID"],
            kolom_ipk: d["IPK"],
            kolom_gaji: d["Gaji"],
            "Skor (hasil defuzzification)": round(d["Skor"], 4),
        })
    pd.DataFrame(baris).to_excel(path, index=False)


def tampilkan_detail(d):
    """Mencetak jejak perhitungan satu mahasiswa (berguna untuk laporan)."""
    skor, mu_ipk, mu_gaji, alpha, rules = hitung_kelayakan(d["IPK"], d["Gaji"])
    print(f"\nDetail {d['ID']}  (IPK={d['IPK']}, Gaji={d['Gaji']} juta)")
    print("  Fuzzifikasi IPK :", {k: round(v, 4)
          for k, v in mu_ipk.items() if v > 0})
    print("  Fuzzifikasi Gaji:", {k: round(v, 4)
          for k, v in mu_gaji.items() if v > 0})
    for no, i, g, k, a in rules:
        print(f"  R{no:<2}: IF IPK={i} AND Gaji={g} THEN NK={k}  -> alpha={a:.4f}")
    print("  Agregasi output :", {k: round(v, 4)
          for k, v in alpha.items() if v > 0})
    print(f"  Skor COG        : {skor:.4f}")


def main():
    data, nama_kolom = baca_data(FILE_INPUT)

    for d in data:
        d["Skor"] = hitung_kelayakan(d["IPK"], d["Gaji"])[0]

    peringkat = urutkan(data)
    terbaik = peringkat[:JUMLAH_TERBAIK]

    print("=" * 66)
    print(f"{'Rank':<5}{'ID':<6}{'IPK':>6}{'Penghasilan (jt)':>18}{'Skor':>12}")
    print("-" * 66)
    for r, d in enumerate(terbaik, start=1):
        print(
            f"{r:<5}{d['ID']:<6}{d['IPK']:>6.2f}{d['Gaji']:>18.1f}{d['Skor']:>12.4f}")
    print("=" * 66)

    simpan_output(terbaik, nama_kolom, FILE_OUTPUT)
    print(f"Output disimpan ke: {FILE_OUTPUT}")

    if "--detail" in sys.argv:
        target = sys.argv[sys.argv.index("--detail") + 1]
        for d in data:
            if d["ID"] == target:
                tampilkan_detail(d)

    if "--semua" in sys.argv:
        for r, d in enumerate(peringkat, start=1):
            print(
                f"{r:<4}{d['ID']:<5}{d['IPK']:>6.2f}{d['Gaji']:>7.1f}{d['Skor']:>10.4f}")


if __name__ == "__main__":
    main()


"""
Membuat grafik fungsi keanggotaan (input & output) untuk laporan.
Script ini hanya untuk VISUALISASI; mengimpor definisi fungsi dari
fuzzy_beasiswa.py sehingga grafik selalu sama dengan kode program.
Butuh: pip install matplotlib
"""
matplotlib.use("Agg")


WARNA = ["#2a6f97", "#e07a2f", "#3a9d5d", "#b8336a", "#6c4ab6"]


def gambar(himpunan, x_min, x_max, judul, label_x, nama_file, titik_x):
    langkah = (x_max - x_min) / 1000
    xs = [x_min + i * langkah for i in range(1001)]
    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=150)
    for w, (label, (f, p)) in zip(WARNA, himpunan.items()):
        ax.plot(xs, [f(x, *p) for x in xs], lw=2.2, color=w, label=label)
    ax.set_xticks(titik_x)
    ax.set_yticks([0, 0.5, 1])
    ax.set_ylim(-0.03, 1.12)
    ax.set_xlim(x_min, x_max)
    ax.set_xlabel(label_x)
    ax.set_ylabel("Derajat keanggotaan μ")
    ax.set_title(judul, loc="left", fontsize=11, fontweight="bold")
    ax.grid(alpha=0.25)
    ax.legend(loc="upper center", bbox_to_anchor=(
        0.5, -0.22), ncol=5, frameon=False)
    fig.tight_layout()
    path = os.path.join(FOLDER, nama_file)
    fig.savefig(path)
    plt.close(fig)
    print("Tersimpan:", path)


if __name__ == "__main__":
    gambar(MF_IPK, 2.0, 4.0, "Fungsi keanggotaan input: IPK", "IPK",
           "grafik_ipk.png", [2.0, 2.5, 2.75, 3.0, 3.25, 3.5, 4.0])
    gambar(MF_GAJI, 0, 18, "Fungsi keanggotaan input: Penghasilan orang tua",
           "Penghasilan orang tua (juta rupiah/bulan)", "grafik_penghasilan.png",
           [0, 2, 4, 6, 8, 11, 13, 18])
    gambar(MF_NK, 0, 100, "Fungsi keanggotaan output: Nilai Kelayakan (NK)",
           "Nilai Kelayakan", "grafik_kelayakan.png", [0, 10, 30, 50, 70, 90, 100])
