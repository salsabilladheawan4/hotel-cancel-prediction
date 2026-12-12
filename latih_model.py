"""Melatih pipeline Random Forest dan menyimpannya untuk aplikasi.

Cara pakai:  python latih_model.py [lokasi_hotel_bookings.csv]
Keluaran  :  model.joblib, meta.json, requirements.txt
"""
import sys, json, datetime
import numpy as np
import pandas as pd
import joblib
import sklearn

from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, FunctionTransformer, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score, roc_auc_score)

import fitur
from fitur import KOLOM_INPUT, KOLOM_KATEGORIKAL, KOLOM_NUMERIK

# ---------------------------------------------------------------------------------------
# GANTI nilai di bawah ini dengan best_params_ hasil RandomizedSearchCV (sel D.1 di notebook
# Pemodelan) jika sudah ada. Nilai awal ini dipilih agar ukuran model tetap kecil.
PARAMS_RF = dict(n_estimators=200, max_depth=20, min_samples_leaf=3,
                 max_features='sqrt', class_weight='balanced')
# ---------------------------------------------------------------------------------------
SEED = 42
BATAS_RENDAH, BATAS_TINGGI = 0.35, 0.65

PETA_NEGARA = {'PRT': 'Portugal', 'GBR': 'Britania Raya', 'FRA': 'Prancis', 'ESP': 'Spanyol',
               'DEU': 'Jerman', 'ITA': 'Italia', 'IRL': 'Irlandia', 'BEL': 'Belgia',
               'BRA': 'Brasil', 'NLD': 'Belanda', 'USA': 'Amerika Serikat', 'CHE': 'Swiss',
               'CHN': 'Tiongkok', 'AUT': 'Austria', 'SWE': 'Swedia', 'POL': 'Polandia',
               'CN': 'Tiongkok', 'RUS': 'Rusia', 'NOR': 'Norwegia'}


def metrik(y, pred, proba):
    return {'Accuracy': accuracy_score(y, pred), 'Precision': precision_score(y, pred, zero_division=0),
            'Recall': recall_score(y, pred), 'F1-score': f1_score(y, pred), 'ROC-AUC': roc_auc_score(y, proba)}


def bangun_pipeline(top_negara, params):
    pra = ColumnTransformer([
        ('kat', OneHotEncoder(handle_unknown='ignore'), KOLOM_KATEGORIKAL),
        ('num', 'passthrough', KOLOM_NUMERIK)])
    return Pipeline([
        ('fitur', FunctionTransformer(fitur.tambah_fitur, kw_args={'top_negara': top_negara}, validate=False)),
        ('pra', pra),
        ('rf', RandomForestClassifier(random_state=SEED, n_jobs=-1, **params))])


def main(path):
    print('Membaca', path)
    mentah = pd.read_csv(path)
    data, batas_adr = fitur.bersihkan_data(mentah)
    print('Data bersih:', data.shape, '| proporsi batal {:.2f}%'.format(data['is_canceled'].mean() * 100))

    top_negara = data['country'].value_counts().head(10).index.tolist()
    X = data[KOLOM_INPUT]
    y = data['is_canceled']
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)

    # --- model utama --------------------------------------------------------------------
    pipe = bangun_pipeline(top_negara, PARAMS_RF)
    pipe.fit(X_tr, y_tr)
    proba = pipe.predict_proba(X_te)[:, 1]
    hasil = metrik(y_te, (proba >= 0.5).astype(int), proba)
    print('Metrik data uji:', {k: round(v, 4) for k, v in hasil.items()})
    proba_tr = pipe.predict_proba(X_tr)[:, 1]
    hasil_latih = metrik(y_tr, (proba_tr >= 0.5).astype(int), proba_tr)

    # --- pembanding ---------------------------------------------------------------------
    pembanding = {}
    dummy = Pipeline([('fitur', FunctionTransformer(fitur.tambah_fitur, kw_args={'top_negara': top_negara})),
                      ('pra', ColumnTransformer([('num', 'passthrough', KOLOM_NUMERIK)])),
                      ('m', DummyClassifier(strategy='most_frequent'))]).fit(X_tr, y_tr)
    pembanding['Dummy (kelas mayoritas)'] = metrik(y_te, dummy.predict(X_te), dummy.predict_proba(X_te)[:, 1])
    lr = Pipeline([('fitur', FunctionTransformer(fitur.tambah_fitur, kw_args={'top_negara': top_negara})),
                   ('pra', ColumnTransformer([('kat', OneHotEncoder(handle_unknown='ignore'), KOLOM_KATEGORIKAL),
                                              ('num', StandardScaler(), KOLOM_NUMERIK)])),
                   ('m', LogisticRegression(max_iter=1000, random_state=SEED))]).fit(X_tr, y_tr)
    pembanding['Logistic Regression'] = metrik(y_te, lr.predict(X_te), lr.predict_proba(X_te)[:, 1])

    # --- skenario waktu: latih 2015-2016, uji 2017 ---------------------------------------
    tahun = data['arrival_date_year']
    p_waktu = bangun_pipeline(top_negara, PARAMS_RF).fit(X[tahun <= 2016], y[tahun <= 2016])
    pr_w = p_waktu.predict_proba(X[tahun == 2017])[:, 1]
    hasil_waktu = metrik(y[tahun == 2017], (pr_w >= 0.5).astype(int), pr_w)

    # --- kalibrasi sederhana: berapa persen yang benar-benar batal pada tiap kisaran skor ---
    kal = []
    for nama, lo, hi in [('Rendah', 0, BATAS_RENDAH), ('Sedang', BATAS_RENDAH, BATAS_TINGGI), ('Tinggi', BATAS_TINGGI, 1.0001)]:
        m = (proba >= lo) & (proba < hi)
        kal.append({'label': nama, 'batas_bawah': lo, 'batas_atas': min(hi, 1.0), 'jumlah': int(m.sum()),
                    'persen_batal': float(y_te.values[m].mean() * 100) if m.sum() else None})

    # kalibrasi rinci: persentase batal sebenarnya pada tiap kisaran skor 0,1
    detail = []
    ind = np.minimum((proba * 10).astype(int), 9)
    for b in range(10):
        m = ind == b
        detail.append({'dari': round(b / 10, 1), 'sampai': round((b + 1) / 10, 1), 'jumlah': int(m.sum()),
                       'persen_batal': float(y_te.values[m].mean() * 100) if m.sum() else None})

    # --- fitur penting ------------------------------------------------------------------
    nama_fitur = pipe.named_steps['pra'].get_feature_names_out()
    nama_fitur = [n.split('__', 1)[1] for n in nama_fitur]
    penting = pd.Series(pipe.named_steps['rf'].feature_importances_, index=nama_fitur).sort_values(ascending=False)

    # --- pilihan formulir ---------------------------------------------------------------
    def pilihan(k):
        return sorted(data[k].unique().tolist())
    meta = {
        'dibuat': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        'versi': {'scikit-learn': sklearn.__version__, 'pandas': pd.__version__, 'numpy': np.__version__},
        'params_rf': PARAMS_RF,
        'jumlah_data': int(len(data)), 'jumlah_latih': int(len(X_tr)), 'jumlah_uji': int(len(X_te)),
        'proporsi_batal_pct': float(y.mean() * 100),
        'metrik_uji': hasil, 'metrik_latih': hasil_latih, 'metrik_pembanding': pembanding,
        'metrik_split_waktu': hasil_waktu,
        'ambang': {'rendah': BATAS_RENDAH, 'tinggi': BATAS_TINGGI}, 'kalibrasi': kal, 'kalibrasi_detail': detail,
        'batas': {'adr_maks': batas_adr, 'lead_time_maks': int(data['lead_time'].max())},
        'top_negara': top_negara, 'peta_negara': {k: PETA_NEGARA.get(k, k) for k in top_negara},
        'pilihan': {k: pilihan(k) for k in ['hotel', 'meal', 'market_segment', 'distribution_channel',
                                            'reserved_room_type', 'deposit_type', 'customer_type']},
        'fitur_penting': [{'fitur': k, 'nilai': float(v)} for k, v in penting.head(15).items()],
        'contoh_baris': X_te.iloc[0].to_dict(),
    }
    joblib.dump(pipe, 'model.joblib', compress=3)
    with open('meta.json', 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    with open('requirements.txt', 'w') as f:
        f.write('streamlit\nscikit-learn=={}\npandas=={}\nnumpy=={}\njoblib=={}\n'.format(
            sklearn.__version__, pd.__version__, np.__version__, joblib.__version__))
    print('Tersimpan: model.joblib, meta.json, requirements.txt')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'hotel_bookings.csv')
