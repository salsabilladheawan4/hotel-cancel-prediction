"""Logika aplikasi (tanpa Streamlit) agar mudah diuji: memuat model, menyusun masukan,
menghitung prediksi, dan menentukan kategori risiko."""
import json
import pathlib
import datetime as dt

import joblib
import pandas as pd
import sklearn

import fitur  # harus diimpor agar joblib dapat memuat fungsi tambah_fitur
from fitur import KOLOM_INPUT, BULAN_INGGRIS

BASE = pathlib.Path(__file__).parent


def muat_model():
    model = joblib.load(BASE / 'model.joblib')
    with open(BASE / 'meta.json', encoding='utf-8') as f:
        meta = json.load(f)
    return model, meta


def peringatan_versi(meta):
    """Pesan jika versi scikit-learn berbeda dari saat model dilatih."""
    dilatih = meta.get('versi', {}).get('scikit-learn')
    if dilatih and dilatih != sklearn.__version__:
        return ('Versi scikit-learn saat ini ({}) berbeda dari saat model dilatih ({}). '
                'Jalankan ulang latih_model.py di lingkungan ini agar hasil tetap benar.').format(
                    sklearn.__version__, dilatih)
    return None


def hitung_malam(tgl_datang, jumlah_malam):
    """Memecah lama menginap menjadi malam akhir pekan (Sabtu/Minggu) dan hari kerja,
    mengikuti definisi kolom stays_in_weekend_nights dan stays_in_week_nights."""
    akhir_pekan = 0
    for i in range(int(jumlah_malam)):
        if (tgl_datang + dt.timedelta(days=i)).weekday() >= 5:
            akhir_pekan += 1
    return akhir_pekan, int(jumlah_malam) - akhir_pekan


def bangun_baris(i, meta):
    """Mengubah isian formulir (dict) menjadi DataFrame satu baris dengan kolom KOLOM_INPUT."""
    datang, pesan = i['tgl_datang'], i['tgl_pesan']
    weekend, week = hitung_malam(datang, i['jumlah_malam'])
    negara = i['negara'] if i['negara'] in meta['top_negara'] else 'Other'
    baris = {
        'hotel': i['hotel'],
        'lead_time': (datang - pesan).days,
        'arrival_date_year': datang.year,
        'arrival_date_month': BULAN_INGGRIS[datang.month - 1],
        'arrival_date_week_number': datang.isocalendar()[1],
        'arrival_date_day_of_month': datang.day,
        'stays_in_weekend_nights': weekend,
        'stays_in_week_nights': week,
        'adults': i['adults'], 'children': i['children'], 'babies': i['babies'],
        'meal': i['meal'], 'country': negara,
        'market_segment': i['market_segment'], 'distribution_channel': i['distribution_channel'],
        'is_repeated_guest': int(i['is_repeated_guest']),
        'previous_cancellations': i['previous_cancellations'],
        'previous_bookings_not_canceled': i['previous_bookings_not_canceled'],
        'reserved_room_type': i['reserved_room_type'], 'deposit_type': i['deposit_type'],
        'days_in_waiting_list': i['days_in_waiting_list'], 'customer_type': i['customer_type'],
        'adr': min(float(i['adr']), meta['batas']['adr_maks']),   # dibatasi seperti saat pelatihan
        'required_car_parking_spaces': i['parking'],
        'total_of_special_requests': i['special_requests'],
        'has_agent': int(i['has_agent']), 'has_company': int(i['has_company']),
    }
    return pd.DataFrame([baris], columns=KOLOM_INPUT)


def validasi(i, meta):
    """Mengembalikan (daftar_error, daftar_peringatan)."""
    error, info = [], []
    if i['tgl_datang'] < i['tgl_pesan']:
        error.append('Tanggal kedatangan tidak boleh lebih awal dari tanggal pemesanan.')
    if i['adults'] + i['children'] + i['babies'] == 0:
        error.append('Jumlah tamu minimal 1 orang.')
    if i['jumlah_malam'] < 1:
        error.append('Lama menginap minimal 1 malam.')
    lead = (i['tgl_datang'] - i['tgl_pesan']).days
    if lead > meta['batas']['lead_time_maks']:
        info.append('Selang pemesanan ke kedatangan ({} hari) melebihi data latih (maks {} hari); '
                    'hasil kurang dapat diandalkan.'.format(lead, meta['batas']['lead_time_maks']))
    if float(i['adr']) > meta['batas']['adr_maks']:
        info.append('Tarif per malam dibatasi ke {:.0f} (batas data latih) saat dihitung.'.format(
            meta['batas']['adr_maks']))
    if i['deposit_type'] == 'Non Refund':
        info.append('Pada dataset, hampir semua pemesanan "Non Refund" berstatus batal. Pola ini janggal '
                    'dan sangat memengaruhi skor, jadi tafsirkan dengan hati-hati.')
    return error, info


def prediksi(model, df):
    return model.predict_proba(df)[:, 1]


def kategori_risiko(p, meta):
    """Kategori risiko dan keterangan kalibrasi pada data uji untuk kisaran skor tersebut."""
    a = meta['ambang']
    label = 'Rendah' if p < a['rendah'] else ('Sedang' if p < a['tinggi'] else 'Tinggi')
    kal = next((k for k in meta['kalibrasi'] if k['label'] == label), None)
    return label, kal


def kalibrasi_skor(p, meta):
    """Persentase pemesanan yang benar-benar batal pada data uji untuk kisaran skor p."""
    b = min(int(p * 10), 9)
    k = meta['kalibrasi_detail'][b]
    return k if k['jumlah'] >= 30 and k['persen_batal'] is not None else None


def saran(label):
    if label == 'Tinggi':
        return ['Pertimbangkan konfirmasi ulang dan pengingat sebelum tanggal kedatangan.',
                'Tinjau kebijakan jaminan pembayaran atau deposit sesuai aturan hotel.',
                'Jangan menetapkan overbooking hanya berdasarkan skor ini; gabungkan dengan data lain.']
    if label == 'Sedang':
        return ['Pantau pemesanan ini dan kirim pengingat mendekati tanggal kedatangan.']
    return ['Tidak perlu tindakan khusus; risiko pembatalan tampak rendah.']


def template_batch(meta):
    """Contoh berkas CSV untuk prediksi banyak pemesanan sekaligus."""
    baris = dict(meta['contoh_baris'])
    return pd.DataFrame([baris], columns=KOLOM_INPUT)


def prediksi_batch(model, df_unggah, meta):
    """Prediksi untuk banyak pemesanan. Mengembalikan (hasil_df, daftar_kolom_hilang)."""
    hilang = [k for k in KOLOM_INPUT if k not in df_unggah.columns]
    if hilang:
        return None, hilang
    data = df_unggah[KOLOM_INPUT].copy()
    data['adr'] = data['adr'].clip(upper=meta['batas']['adr_maks'])
    p = prediksi(model, data)
    hasil = df_unggah.copy()
    hasil['probabilitas_batal'] = p.round(4)
    hasil['kategori_risiko'] = [kategori_risiko(x, meta)[0] for x in p]
    return hasil, []


def analisis_sensitivitas(model, isian, meta, skor_dasar):
    """Simulasi What-If satu kali batch untuk melihat faktor yang paling memengaruhi skor pemesanan ini."""
    lead = (isian['tgl_datang'] - isian['tgl_pesan']).days
    kandidat = []

    if lead > 14:
        alt = dict(isian, tgl_datang=isian['tgl_pesan'] + dt.timedelta(days=7))
        kandidat.append(('Lead time dipersingkat', f'{lead} hari → 7 hari', alt))
    elif lead < 30:
        alt = dict(isian, tgl_datang=isian['tgl_pesan'] + dt.timedelta(days=90))
        kandidat.append(('Lead time lebih jauh', f'{lead} hari → 90 hari', alt))

    if isian['special_requests'] == 0:
        alt = dict(isian, special_requests=2)
        kandidat.append(('Ada permintaan khusus', '0 → 2 permintaan', alt))
    else:
        alt = dict(isian, special_requests=0)
        kandidat.append(('Tanpa permintaan khusus', f"{isian['special_requests']} → 0", alt))

    if isian['parking'] == 0:
        alt = dict(isian, parking=1)
        kandidat.append(('Menambah fasilitas parkir', '0 → 1 slot', alt))

    if isian['market_segment'] != 'Direct':
        alt = dict(isian, market_segment='Direct', distribution_channel='Direct', has_agent=False)
        kandidat.append(('Pemesanan langsung (Direct)', f"{isian['market_segment']} → Direct", alt))
    else:
        alt = dict(isian, market_segment='Online TA', distribution_channel='TA/TO', has_agent=True)
        kandidat.append(('Via Online TA', 'Direct → Online TA', alt))

    if not isian['is_repeated_guest']:
        alt = dict(isian, is_repeated_guest=True, previous_bookings_not_canceled=max(1, isian['previous_bookings_not_canceled']))
        kandidat.append(('Status tamu berulang', 'Baru → Tamu berulang', alt))

    if isian['previous_cancellations'] > 0:
        alt = dict(isian, previous_cancellations=0)
        kandidat.append(('Tanpa riwayat pembatalan', f"{isian['previous_cancellations']} → 0", alt))

    if not kandidat:
        return []

    df_sim = pd.concat([bangun_baris(k[2], meta) for k in kandidat], ignore_index=True)
    skor_sim = prediksi(model, df_sim)
    hasil = []
    for (judul, ubah, _), s_baru in zip(kandidat, skor_sim):
        s_baru = float(s_baru)
        delta_pct = (s_baru - skor_dasar) * 100.0
        hasil.append({
            'faktor': judul,
            'perubahan': ubah,
            'skor_baru': s_baru,
            'delta_pct': delta_pct,
        })
    hasil.sort(key=lambda x: abs(x['delta_pct']), reverse=True)
    return hasil


def contoh_batch_demo(meta):
    """Membuat 15 baris contoh pemesanan yang beragam untuk uji coba prediksi massal (CSV)."""
    dasar = dict(meta['contoh_baris'])
    variasi = [
        {'hotel': 'Resort Hotel', 'lead_time': 5, 'stays_in_weekend_nights': 1, 'stays_in_week_nights': 2, 'country': 'GBR', 'market_segment': 'Direct', 'distribution_channel': 'Direct', 'is_repeated_guest': 1, 'previous_cancellations': 0, 'total_of_special_requests': 2, 'required_car_parking_spaces': 1, 'adr': 115.0, 'has_agent': 0},
        {'hotel': 'City Hotel', 'lead_time': 185, 'stays_in_weekend_nights': 2, 'stays_in_week_nights': 3, 'country': 'PRT', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 2, 'total_of_special_requests': 0, 'required_car_parking_spaces': 0, 'adr': 142.0, 'has_agent': 1},
        {'hotel': 'City Hotel', 'lead_time': 28, 'stays_in_weekend_nights': 0, 'stays_in_week_nights': 3, 'country': 'FRA', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 1, 'required_car_parking_spaces': 0, 'adr': 125.0, 'has_agent': 1},
        {'hotel': 'Resort Hotel', 'lead_time': 60, 'stays_in_weekend_nights': 2, 'stays_in_week_nights': 4, 'country': 'ESP', 'market_segment': 'Offline TA/TO', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 1, 'required_car_parking_spaces': 0, 'adr': 108.0, 'has_agent': 1},
        {'hotel': 'City Hotel', 'lead_time': 12, 'stays_in_weekend_nights': 0, 'stays_in_week_nights': 2, 'country': 'DEU', 'market_segment': 'Corporate', 'distribution_channel': 'Corporate', 'is_repeated_guest': 1, 'previous_cancellations': 0, 'total_of_special_requests': 1, 'required_car_parking_spaces': 1, 'adr': 95.0, 'has_agent': 0, 'has_company': 1},
        {'hotel': 'City Hotel', 'lead_time': 240, 'stays_in_weekend_nights': 1, 'stays_in_week_nights': 2, 'country': 'PRT', 'market_segment': 'Groups', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 1, 'total_of_special_requests': 0, 'required_car_parking_spaces': 0, 'adr': 130.0, 'has_agent': 1},
        {'hotel': 'Resort Hotel', 'lead_time': 14, 'stays_in_weekend_nights': 2, 'stays_in_week_nights': 1, 'country': 'IRL', 'market_segment': 'Direct', 'distribution_channel': 'Direct', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 2, 'required_car_parking_spaces': 1, 'adr': 165.0, 'has_agent': 0},
        {'hotel': 'City Hotel', 'lead_time': 95, 'stays_in_weekend_nights': 1, 'stays_in_week_nights': 3, 'country': 'ITA', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 0, 'required_car_parking_spaces': 0, 'adr': 138.0, 'has_agent': 1},
        {'hotel': 'Resort Hotel', 'lead_time': 42, 'stays_in_weekend_nights': 2, 'stays_in_week_nights': 5, 'country': 'GBR', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 1, 'required_car_parking_spaces': 0, 'adr': 152.0, 'has_agent': 1},
        {'hotel': 'City Hotel', 'lead_time': 3, 'stays_in_weekend_nights': 0, 'stays_in_week_nights': 1, 'country': 'NLD', 'market_segment': 'Direct', 'distribution_channel': 'Direct', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 1, 'required_car_parking_spaces': 0, 'adr': 110.0, 'has_agent': 0},
        {'hotel': 'City Hotel', 'lead_time': 150, 'stays_in_weekend_nights': 2, 'stays_in_week_nights': 2, 'country': 'BRA', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 0, 'required_car_parking_spaces': 0, 'adr': 160.0, 'has_agent': 1},
        {'hotel': 'Resort Hotel', 'lead_time': 80, 'stays_in_weekend_nights': 2, 'stays_in_week_nights': 3, 'country': 'PRT', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 1, 'total_of_special_requests': 0, 'required_car_parking_spaces': 0, 'adr': 175.0, 'has_agent': 1},
        {'hotel': 'City Hotel', 'lead_time': 20, 'stays_in_weekend_nights': 1, 'stays_in_week_nights': 2, 'country': 'BEL', 'market_segment': 'Offline TA/TO', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 2, 'required_car_parking_spaces': 0, 'adr': 102.0, 'has_agent': 1},
        {'hotel': 'Resort Hotel', 'lead_time': 7, 'stays_in_weekend_nights': 1, 'stays_in_week_nights': 1, 'country': 'FRA', 'market_segment': 'Direct', 'distribution_channel': 'Direct', 'is_repeated_guest': 1, 'previous_cancellations': 0, 'total_of_special_requests': 1, 'required_car_parking_spaces': 1, 'adr': 128.0, 'has_agent': 0},
        {'hotel': 'City Hotel', 'lead_time': 120, 'stays_in_weekend_nights': 0, 'stays_in_week_nights': 4, 'country': 'ESP', 'market_segment': 'Online TA', 'distribution_channel': 'TA/TO', 'is_repeated_guest': 0, 'previous_cancellations': 0, 'total_of_special_requests': 0, 'required_car_parking_spaces': 0, 'adr': 148.0, 'has_agent': 1},
    ]
    baris_list = []
    for v in variasi:
        row = dict(dasar)
        row.update(v)
        baris_list.append(row)
    return pd.DataFrame(baris_list, columns=KOLOM_INPUT)


def ringkasan_batch(hasil_df):
    """Menghitung statistik bisnis dan distribusi risiko untuk hasil prediksi batch."""
    malam = (hasil_df['stays_in_weekend_nights'] + hasil_df['stays_in_week_nights']).clip(lower=1)
    nilai_booking = hasil_df['adr'].clip(lower=0) * malam
    tinggi_mask = hasil_df['kategori_risiko'] == 'Tinggi'
    sedang_mask = hasil_df['kategori_risiko'] == 'Sedang'
    rendah_mask = hasil_df['kategori_risiko'] == 'Rendah'
    return {
        'total': int(len(hasil_df)),
        'tinggi': int(tinggi_mask.sum()),
        'sedang': int(sedang_mask.sum()),
        'rendah': int(rendah_mask.sum()),
        'rata_skor': float(hasil_df['probabilitas_batal'].mean() * 100),
        'total_nilai': float(nilai_booking.sum()),
        'nilai_berisiko_tinggi': float(nilai_booking[tinggi_mask].sum()),
    }
