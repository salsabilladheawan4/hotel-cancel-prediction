# Prediksi Risiko Pembatalan Pemesanan Hotel (Prototipe Demo)

Aplikasi web sederhana untuk proyek Machine Learning **Prediksi Pembatalan Pemesanan Hotel
Menggunakan Random Forest pada Dataset Hotel Booking Demand**.
Pengguna mengisi formulir pemesanan, lalu aplikasi menampilkan skor risiko pembatalan, kategori
risiko (Rendah / Sedang / Tinggi), dan persentase batal sebenarnya pada data uji untuk kisaran skor itu.

> Ini **prototipe demo** untuk keperluan belajar. Model hanya alat bantu analisis, bukan penentu keputusan.

## Isi folder

| Berkas | Fungsi |
|---|---|
| `app.py` | Tampilan aplikasi (Streamlit): formulir, prediksi CSV, halaman tentang model |
| `inti.py` | Logika aplikasi: memuat model, menyusun masukan, kategori risiko |
| `fitur.py` | Pembersihan data dan pembuatan fitur (dipakai saat melatih dan saat memprediksi) |
| `latih_model.py` | Melatih pipeline Random Forest dan menyimpan `model.joblib`, `meta.json`, `requirements.txt` |
| `model.joblib` | Pipeline terlatih (pembuatan fitur + one-hot encoding + Random Forest) |
| `meta.json` | Metrik, kalibrasi skor, pilihan formulir, dan fitur penting |
| `requirements.txt` | Daftar library beserta versinya |

## 1. Menjalankan di komputer sendiri

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate        Mac/Linux:  source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Browser akan terbuka di `http://localhost:8501`.

## 2. Melatih ulang model (disarankan)

Lakukan ini jika (a) muncul peringatan versi scikit-learn, atau (b) Anda ingin memakai parameter
terbaik dari tuning di Colab.

1. Letakkan `hotel_bookings.csv` di folder ini.
2. Buka `latih_model.py`, ganti nilai `PARAMS_RF` dengan `pencarian.best_params_` dari sel D.1
   notebook pemodelan (contoh: `dict(n_estimators=200, max_depth=20, min_samples_leaf=2, max_features='sqrt', class_weight='balanced')`).
3. Jalankan `python latih_model.py`. Berkas `model.joblib`, `meta.json`, dan `requirements.txt` akan dibuat ulang.
4. Jalankan lagi `streamlit run app.py`.

Pelatihan juga bisa dilakukan di Google Colab: unggah `fitur.py`, `latih_model.py`, dan `hotel_bookings.csv`,
jalankan `!python latih_model.py`, lalu unduh tiga berkas keluarannya.
Pastikan versi library di tempat aplikasi dijalankan sama dengan versi saat melatih.

## 3. Menayangkan online (Streamlit Community Cloud, gratis)

1. Buat repositori di GitHub, lalu unggah: `app.py`, `inti.py`, `fitur.py`, `latih_model.py`,
   `model.joblib`, `meta.json`, `requirements.txt`, `README.md`, `.gitignore`.
   Jangan unggah `hotel_bookings.csv` (tidak dibutuhkan aplikasi). Batas ukuran berkas GitHub 100 MB.
2. Buka `share.streamlit.io`, masuk dengan akun GitHub, pilih **New app**.
3. Pilih repositori dan cabang, isi *Main file path* dengan `app.py`.
4. Pada *Advanced settings*, pilih Python 3.12 atau yang kompatibel dengan versi di `requirements.txt`.
5. Klik **Deploy**. Hasilnya berupa tautan yang bisa dibagikan.

## Alur sistem

```
Formulir / CSV  ->  fitur.tambah_fitur  ->  OneHotEncoder + angka  ->  Random Forest  ->  skor risiko
                    (total malam, bulan,     (kategori baru tidak                          + kategori
                     hari, grup negara)       membuat error)                               + kalibrasi
```

## Batasan

- Data hanya dari dua hotel di Portugal pada 2015-2017; hasil belum tentu berlaku di hotel atau periode lain.
- Skor model bukan peluang pasti. Gunakan persentase batal sebenarnya pada kisaran skor (tabel kalibrasi) sebagai gambaran.
- Kinerja pada data periode terbaru (split waktu) lebih rendah daripada pembagian acak.
- Fitur negara asal berpotensi bias; jangan dijadikan dasar tunggal kebijakan.
- Hampir semua pemesanan `Non Refund` pada dataset berstatus batal (pola janggal), sehingga pilihan itu sangat memengaruhi skor.

## Pemecahan masalah

- `ModuleNotFoundError: fitur`: jalankan aplikasi dari dalam folder ini dan pastikan `fitur.py` ikut diunggah.
- Peringatan versi scikit-learn / error saat memuat model: jalankan ulang `python latih_model.py` di lingkungan yang sama.
- Model terlalu besar (>100 MB): kecilkan `n_estimators`, batasi `max_depth`, atau naikkan `min_samples_leaf`.
