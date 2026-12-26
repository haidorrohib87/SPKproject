
from pathlib import Path
import pandas as pd
import streamlit as st
import sys

# Lokasi folder proyek
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

sys.path.insert(0, str(ROOT))

from rekomendasi import proses_alokasi

st.set_page_config(
    page_title="Sistem Rekomendasi Fungsionaris",
    page_icon="📊",
    layout="wide"
)

st.title("Sistem Rekomendasi Penempatan Fungsionaris")
st.subheader(
    "Menggunakan Content-Based Filtering dan Cosine Similarity"
)

st.write(
    "Aplikasi pendukung keputusan untuk merekomendasikan "
    "penempatan fungsionaris ke dalam divisi kepanitiaan."
)

# Membaca dataset
@st.cache_data
def baca_data():
    anggota = pd.read_csv(DATA / "data_fungsionaris_simulasi_93.csv")
    divisi = pd.read_csv(DATA / "kebutuhan_divisi_simulasi.csv")
    aktivitas = pd.read_csv(DATA / "data_aktivitas_fungsionaris.csv")
    return anggota, divisi, aktivitas

try:
    anggota, divisi, aktivitas = baca_data()
except Exception as e:
    st.error(f"Gagal membaca dataset: {e}")
    st.stop()

# Kuota awal
st.header("1. Pengaturan Kuota Divisi")

kuota_awal = {
    "Acara": 6,
    "Humas": 4,
    "Publikasi_dan_Dokumentasi": 6,
    "Perlengkapan": 6,
    "Kesekretariatan": 3,
    "Konsumsi": 6,
    "Bendahara": 2
}

kuota = {}

kolom = st.columns(4)

for i, nama_divisi in enumerate(divisi["Divisi"]):
    with kolom[i % 4]:
        kuota[nama_divisi] = st.number_input(
            nama_divisi.replace("_", " "),
            min_value=0,
            max_value=len(anggota),
            value=kuota_awal.get(nama_divisi, 0),
            step=1
        )

st.write("Total kuota:", sum(kuota.values()))


# Pengaturan aktivitas
st.header("2. Data Aktivitas Fungsionaris")

# Tampilkan hanya kolom yang bisa diedit
data_edit = aktivitas[
    ["ID", "Nama", "Jumlah_Kepanitiaan_Aktif"]
].copy()

data_edit["Jumlah_Kepanitiaan_Aktif"] = pd.to_numeric(
    data_edit["Jumlah_Kepanitiaan_Aktif"],
    errors="coerce"
).fillna(0).clip(lower=0).astype(int)

data_edit = st.data_editor(
    data_edit,
    use_container_width=True,
    hide_index=True,
    disabled=["ID", "Nama"],
    column_config={
        "Jumlah_Kepanitiaan_Aktif": st.column_config.NumberColumn(
            "Jumlah Kepanitiaan Aktif",
            min_value=0,
            step=1
        )
    },
    key="editor_aktivitas"
)

# Hitung status secara otomatis
aktivitas_edit = data_edit.copy()

def status_ketersediaan(jumlah):
    if jumlah == 0:
        return "Senggang"
    elif jumlah == 1:
        return "Sedang"
    else:
        return "Padat"

aktivitas_edit["Status_Ketersediaan"] = (
    aktivitas_edit["Jumlah_Kepanitiaan_Aktif"]
    .apply(status_ketersediaan)
)

st.subheader("Status Ketersediaan Terbaru")
st.dataframe(
    aktivitas_edit,
    use_container_width=True,
    hide_index=True
)

# Menjalankan rekomendasi
st.header("3. Hasil Rekomendasi")

if st.button("Proses Rekomendasi", type="primary"):
    try:
        if sum(kuota.values()) == 0:
            st.warning("Masukkan kuota minimal satu orang.")
            st.stop()

        if sum(kuota.values()) > len(anggota):
            st.error("Total kuota melebihi jumlah fungsionaris.")
            st.stop()

        _, _, hasil = proses_alokasi(
            anggota,
            divisi,
            aktivitas_edit,
            kuota
        )

        st.success("Rekomendasi berhasil diproses!")

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Fungsionaris", len(anggota))
        col2.metric("Total Dialokasikan", len(hasil))
        col3.metric("Belum Dialokasikan", len(anggota) - len(hasil))

        st.dataframe(hasil, use_container_width=True)

        st.subheader("Jumlah Penempatan per Divisi")
        ringkasan = hasil["Divisi"].value_counts().reindex(
            divisi["Divisi"], fill_value=0
        )
        st.bar_chart(ringkasan)

        csv = hasil.to_csv(index=False).encode("utf-8-sig")

        st.download_button(
            "Unduh Hasil Rekomendasi CSV",
            data=csv,
            file_name="hasil_rekomendasi_fungsionaris.csv",
            mime="text/csv"
        )

    except Exception as e:
        st.error(f"Terjadi kesalahan saat memproses rekomendasi: {e}")

st.caption(
    "Catatan: Dataset kompetensi yang digunakan masih berupa data simulasi. "
    "Hasil merupakan rekomendasi pendukung keputusan, bukan keputusan mutlak."
)
