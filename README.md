# Tubes AI Reasoning: Seleksi Beasiswa UKT dengan Logika Fuzzy

Program Python untuk menyeleksi penerima beasiswa UKT dengan **fuzzy inference system (FIS) metode Mamdani**. Setiap mahasiswa dinilai dari **IPK** dan **penghasilan orang tua**, lalu dihitung **Nilai Kelayakan (NK)** berskala 0-100. Program mengambil **10 mahasiswa dengan NK tertinggi**.

## Fitur

- Fuzzifikasi dengan fungsi keanggotaan trapesium dan segitiga
- 16 aturan fuzzy (4 label IPK x 4 label penghasilan)
- Inferensi Mamdani: AND = `min`, agregasi = `max`, implikasi = clipping
- Defuzzifikasi dengan Center of Gravity (COG), langkah 0.1
- Tie-breaker: penghasilan lebih kecil diprioritaskan, lalu IPK lebih tinggi
- Mode `--detail` untuk melihat jejak perhitungan satu mahasiswa
- Visualisasi fungsi keanggotaan ke 3 file PNG

## Struktur Proyek

```
.
├── fuzzy_beasiswa.py      # program utama (fuzzifikasi → inferensi → defuzzifikasi → ranking)
├── visualisasi.py         # pembuat grafik fungsi keanggotaan
├── beasiswa_ukt.xlsx      # INPUT: data 50 mahasiswa
├── peringkat.xlsx         # OUTPUT: 10 terbaik (dibuat otomatis)
├── grafik_ipk.png         # OUTPUT: grafik MF IPK
├── grafik_penghasilan.png # OUTPUT: grafik MF penghasilan
└── grafik_kelayakan.png   # OUTPUT: grafik MF nilai kelayakan
```

## Instalasi

Butuh Python 3.8+.

```bash
git clone https://github.com/faeezzy/Tubes-AI-Reasoning.git
cd Tubes-AI-Reasoning/Tubes
pip install pandas openpyxl matplotlib
```

## Cara Menjalankan

```bash
# 1. Hitung kelayakan dan buat peringkat (menghasilkan peringkat.xlsx)
python fuzzy_beasiswa.py

# 2. Lihat detail perhitungan satu mahasiswa
python fuzzy_beasiswa.py --detail M01

# 3. Tampilkan peringkat seluruh mahasiswa
python fuzzy_beasiswa.py --semua

# 4. Buat 3 grafik fungsi keanggotaan
python visualisasi.py
```

## Format Data

**Input** (`beasiswa_ukt.xlsx`): 3 kolom pertama dibaca berdasarkan urutan.

| ID  | IPK  | Penghasilan orang tua (juta rupiah/bulan) |
| --- | ---- | ----------------------------------------- |
| M01 | 3.64 | 4.9                                       |
| M02 | 2.99 | 15.9                                      |
| M03 | 3.90 | 3.3                                       |

**Output** (`peringkat.xlsx`): kolom `Peringkat`, `ID`, `IPK`, `Penghasilan orang tua (juta rupiah/bulan)`, dan `Skor (hasil defuzzification)`.

## Desain Sistem Fuzzy

### Himpunan fuzzy

| Variabel                      | Label (titik a, b, c, d)                                                                                                                           |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **IPK** (0-4)                 | Kurang (0, 0, 2.75, 3.0), Cukup (2.75, 3.0, 3.25), Baik (3.0, 3.25, 3.5), Sangat Baik (3.25, 3.5, 4.0, 4.0)                                       |
| **Penghasilan** (juta Rp/bln) | Kecil (0, 0, 2, 4), Sedang (2, 4, 6, 8), Besar (6, 8, 11, 13), Sangat Besar (11, 13, ∞, ∞)                                                        |
| **NK** (0-100)                | Sangat Rendah (0, 0, 10, 30), Rendah (10, 30, 50), Sedang (30, 50, 70), Tinggi (50, 70, 90), Sangat Tinggi (70, 90, 100, 100)                      |

### Rule base

Format: `IF IPK = i AND Penghasilan = g THEN NK = k`

| IPK \ Penghasilan | Kecil         | Sedang        | Besar         | Sangat Besar  |
| ----------------- | ------------- | ------------- | ------------- | ------------- |
| **Kurang**        | Rendah        | Sangat Rendah | Sangat Rendah | Sangat Rendah |
| **Cukup**         | Sedang        | Rendah        | Sangat Rendah | Sangat Rendah |
| **Baik**          | Tinggi        | Sedang        | Rendah        | Sangat Rendah |
| **Sangat Baik**   | Sangat Tinggi | Tinggi        | Sedang        | Rendah        |

### Alur proses

1. **Fuzzifikasi**: IPK dan penghasilan diubah menjadi derajat keanggotaan tiap label.
2. **Inferensi**: tiap rule dihitung `α = min(μ_IPK, μ_Gaji)`, lalu rule dengan konsekuen sama digabung dengan `max`.
3. **Defuzzifikasi (COG)**: `y* = Σ(y · μ(y)) / Σ μ(y)` untuk `y = 0, 0.1, ..., 100`.
4. **Ranking**: urut berdasarkan skor terbesar, ambil 10 teratas.

## Contoh Output Terminal
```
==================================================================
Rank ID       IPK  Penghasilan (jt)        Skor
------------------------------------------------------------------
1    M42     3.90               1.4     89.1938
2    M49     3.82               1.5     89.1938
3    M24     3.86               1.7     89.1938
4    M41     3.94               2.0     89.1938
5    M12     3.59               2.3     84.8861
6    M46     3.92               2.4     83.6353
7    M03     3.90               3.3     74.9195
8    M30     3.48               3.1     74.1864
9    M06     3.57               3.7     71.9735
10   M01     3.64               4.9     70.0000
==================================================================
```

Output disimpan ke: .../peringkat.xlsx

## Anggota Kelompok

- Faizah Zahra Aqilah (103052500092)
- Rahmawati Kusuma Dewi (103052500017)
- Nasyifa Ameila Zahwa (103052500010)



## Lisensi

Proyek tugas besar mata kuliah Kecerdasan Buatan. Gunakan untuk keperluan belajar.
