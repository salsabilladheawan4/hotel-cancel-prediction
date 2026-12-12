"""Fungsi pembersihan data dan pembuatan fitur.
Dipakai bersama oleh latih_model.py (saat melatih) dan aplikasi (saat memprediksi),
sehingga langkah pengolahan data di keduanya selalu sama.
"""
import pandas as pd

# Kolom yang membocorkan target atau baru diketahui setelah pemesanan (lihat Laprak 3.2)
KOLOM_BOCOR = ['reservation_status', 'reservation_status_date', 'assigned_room_type', 'booking_changes']

BULAN_INGGRIS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
                 'August', 'September', 'October', 'November', 'December']
BULAN_ANGKA = {nama: i + 1 for i, nama in enumerate(BULAN_INGGRIS)}

# Kolom masukan mentah yang dibutuhkan pipeline (satu baris = satu pemesanan)
KOLOM_INPUT = [
    'hotel', 'lead_time', 'arrival_date_year', 'arrival_date_month', 'arrival_date_week_number',
    'arrival_date_day_of_month', 'stays_in_weekend_nights', 'stays_in_week_nights',
    'adults', 'children', 'babies', 'meal', 'country', 'market_segment', 'distribution_channel',
    'is_repeated_guest', 'previous_cancellations', 'previous_bookings_not_canceled',
    'reserved_room_type', 'deposit_type', 'days_in_waiting_list', 'customer_type', 'adr',
    'required_car_parking_spaces', 'total_of_special_requests', 'has_agent', 'has_company',
]

# Kolom yang masuk ke model setelah fitur baru dibuat
KOLOM_KATEGORIKAL = ['hotel', 'meal', 'market_segment', 'distribution_channel',
                     'reserved_room_type', 'deposit_type', 'customer_type', 'country_group']
KOLOM_NUMERIK = [
    'lead_time', 'arrival_date_week_number', 'arrival_date_day_of_month',
    'stays_in_weekend_nights', 'stays_in_week_nights', 'adults', 'children', 'babies',
    'is_repeated_guest', 'previous_cancellations', 'previous_bookings_not_canceled',
    'days_in_waiting_list', 'adr', 'required_car_parking_spaces', 'total_of_special_requests',
    'has_agent', 'has_company', 'total_nights', 'total_guests', 'has_children',
    'arrival_month_num', 'arrival_weekday',
]


def bersihkan_data(df):
    """Pembersihan data latih, sama dengan tahap Data Cleaning pada Laprak.
    Mengembalikan data bersih dan batas atas adr (metode IQR)."""
    d = df.drop(columns=KOLOM_BOCOR).drop_duplicates().reset_index(drop=True)
    d['children'] = d['children'].fillna(0).astype(int)
    d['country'] = d['country'].fillna('Unknown')
    d['has_agent'] = d['agent'].notnull().astype(int)
    d['has_company'] = d['company'].notnull().astype(int)
    d = d.drop(columns=['agent', 'company'])
    tanpa_tamu = (d['adults'] + d['children'] + d['babies']) == 0
    d = d[~tanpa_tamu & (d['adr'] >= 0)].reset_index(drop=True)
    q1, q3 = d['adr'].quantile([0.25, 0.75])
    batas_adr = float(q3 + 1.5 * (q3 - q1))
    d['adr'] = d['adr'].clip(upper=batas_adr)
    d['meal'] = d['meal'].replace('Undefined', 'SC')
    d = d.drop_duplicates().reset_index(drop=True)
    return d, batas_adr


def tambah_fitur(df, top_negara):
    """Membuat fitur turunan (feature engineering) dari kolom masukan mentah."""
    d = df.copy()
    d['total_nights'] = d['stays_in_weekend_nights'] + d['stays_in_week_nights']
    d['total_guests'] = d['adults'] + d['children'] + d['babies']
    d['has_children'] = ((d['children'] + d['babies']) > 0).astype(int)
    d['arrival_month_num'] = d['arrival_date_month'].map(BULAN_ANGKA)
    tanggal = pd.to_datetime(dict(year=d['arrival_date_year'],
                                  month=d['arrival_month_num'],
                                  day=d['arrival_date_day_of_month']))
    d['arrival_weekday'] = tanggal.dt.dayofweek          # 0 = Senin ... 6 = Minggu
    d['country_group'] = d['country'].where(d['country'].isin(top_negara), 'Other')
    return d
