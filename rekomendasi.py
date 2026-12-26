
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

# Kriteria kompetensi
KRITERIA = [
    "Komunikasi",
    "Public_Speaking",
    "Desain_Grafis",
    "Editing_Video",
    "Administrasi",
    "Manajemen_Acara",
    "Negosiasi",
    "Dokumentasi"
]


def hitung_similarity(anggota, divisi):
    """Menghitung Cosine Similarity antara kompetensi anggota dan kebutuhan divisi."""

    X_anggota = anggota[KRITERIA].fillna(0)
    X_divisi = divisi[KRITERIA].fillna(0)

    hasil = cosine_similarity(X_anggota, X_divisi)

    return pd.DataFrame(
        hasil,
        index=anggota["Nama"],
        columns=divisi["Divisi"]
    )


def tentukan_status(jumlah):
    """Menentukan status berdasarkan jumlah kepanitiaan aktif."""

    if jumlah == 0:
        return "Senggang"
    elif jumlah == 1:
        return "Sedang"
    else:
        return "Padat"


def proses_alokasi(anggota, divisi, aktivitas, kuota):
    """
    Menghasilkan rekomendasi dan alokasi anggota
    dengan memperhatikan kuota dan ketersediaan.
    """

    similarity = hitung_similarity(anggota, divisi)

    aktivitas = aktivitas.copy()
    aktivitas["Status_Ketersediaan"] = (
        aktivitas["Jumlah_Kepanitiaan_Aktif"]
        .apply(tentukan_status)
    )

    # Membuat kandidat setiap anggota untuk setiap divisi
    kandidat = []

    for _, orang in anggota.iterrows():
        nama = orang["Nama"]

        data_aktivitas = aktivitas[
            aktivitas["Nama"] == nama
        ]

        if data_aktivitas.empty:
            continue

        jumlah_aktif = int(
            data_aktivitas.iloc[0]["Jumlah_Kepanitiaan_Aktif"]
        )

        status = tentukan_status(jumlah_aktif)

        for nama_divisi in divisi["Divisi"]:
            nilai = similarity.loc[nama, nama_divisi]

            # Penyesuaian prioritas ketersediaan
            penyesuaian = {
                "Senggang": 0.02,
                "Sedang": 0.00,
                "Padat": -0.10
            }[status]

            kandidat.append({
                "Nama": nama,
                "Divisi": nama_divisi,
                "Nilai_CBF": nilai,
                "Nilai_Prioritas": nilai + penyesuaian,
                "Jumlah_Kepanitiaan_Aktif": jumlah_aktif,
                "Status_Ketersediaan": status
            })

    df_kandidat = pd.DataFrame(kandidat)

    # Validasi kuota
    if sum(kuota.values()) > len(anggota):
        raise ValueError(
            "Total kuota melebihi jumlah fungsionaris."
        )

    if set(kuota.keys()) != set(divisi["Divisi"]):
        raise ValueError(
            "Nama divisi pada kuota tidak sesuai dengan dataset."
        )

    # Alokasi dengan optimasi global menggunakan algoritma Hungarian
    from scipy.optimize import linear_sum_assignment
    import numpy as np

    nama_anggota = anggota["Nama"].tolist()
    nama_divisi = divisi["Divisi"].tolist()

    slot_divisi = []
    for nama_divisi_item in nama_divisi:
        slot_divisi.extend(
            [nama_divisi_item] * int(kuota[nama_divisi_item])
        )

    matriks = np.zeros((len(nama_anggota), len(slot_divisi)))

    for i, nama in enumerate(nama_anggota):
        for j, nama_divisi_item in enumerate(slot_divisi):
            matriks[i, j] = similarity.loc[nama, nama_divisi_item]

            status = aktivitas.loc[
                aktivitas["Nama"] == nama,
                "Status_Ketersediaan"
            ].iloc[0]

            if status == "Senggang":
                matriks[i, j] += 0.02
            elif status == "Padat":
                matriks[i, j] -= 0.10

    baris, kolom = linear_sum_assignment(
        matriks,
        maximize=True
    )

    hasil = []

    for i, j in zip(baris, kolom):
        nama = nama_anggota[i]
        nama_divisi_item = slot_divisi[j]

        data_aktivitas = aktivitas[
            aktivitas["Nama"] == nama
        ].iloc[0]

        hasil.append({
            "Nama": nama,
            "Divisi": nama_divisi_item,
            "Nilai_CBF": similarity.loc[nama, nama_divisi_item],
            "Nilai_Prioritas": matriks[i, j],
            "Jumlah_Kepanitiaan_Aktif":
                data_aktivitas["Jumlah_Kepanitiaan_Aktif"],
            "Status_Ketersediaan":
                data_aktivitas["Status_Ketersediaan"]
        })

    df_alokasi = pd.DataFrame(hasil)

    return similarity, df_kandidat, df_alokasi
