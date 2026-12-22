"""Logika check-in, check-out, perpanjangan, papan kandang, dan riwayat."""

import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from database import get_connection
from models.hewan import buat_model_hewan
from models.transaksi import Transaksi
from services.errors import ValidasiError, lindungi_db
from services.repositori import PengaturanService

STATUS_LAYANAN = Transaksi.STATUS_LAYANAN
LAMA_MAKS = 90
PERPANJANG_MAKS = 30

_SQL_TRANSAKSI = """
SELECT t.*, p.owner_id, p.nama AS nama_hewan, p.jenis AS jenis_hewan, p.ras, p.umur, p.berat_kg,
       o.nama AS nama_pemilik, o.telepon, c.nomor AS nomor_kandang,
       (SELECT COUNT(*) FROM transaction_services x WHERE x.transaction_id = t.id) AS jumlah_layanan
FROM transactions t
JOIN pets p ON p.id = t.pet_id
JOIN owners o ON o.id = p.owner_id
JOIN cages c ON c.id = t.cage_id
"""


@dataclass(frozen=True)
class Rincian:
    """Estimasi biaya sebelum check-in diproses."""
    lama_hari: int
    tarif_per_hari: int
    aturan_tarif: str
    biaya_menginap: int
    layanan: tuple
    biaya_layanan: int

    @property
    def total(self):
        return self.biaya_menginap + self.biaya_layanan


@dataclass(frozen=True)
class Tagihan:
    """Tagihan check-out, sudah termasuk biaya hari tambahan bila terlambat."""
    lama_hari: int
    tanggal_keluar: date
    hari_terlambat: int
    biaya_menginap: int
    biaya_telat: int
    biaya_layanan: int

    @property
    def total(self):
        return self.biaya_menginap + self.biaya_telat + self.biaya_layanan


def _aman_csv(nilai):
    """Teks berawalan = + - @ dibaca Excel sebagai rumus; awali dengan petik."""
    return "'" + nilai if isinstance(nilai, str) and nilai[:1] in ("=", "+", "-", "@") else nilai


class TransaksiService:
    def __init__(self, pengaturan=None, hari_ini=None):
        self._pengaturan = pengaturan or PengaturanService()
        self._hari_ini = hari_ini or date.today

    def hari_ini(self):
        return self._hari_ini()

    # --- check-in ---------------------------------------------------------------

    @lindungi_db
    def pilihan_checkin(self):
        """Hewan yang belum menginap, kandang kosong, dan seluruh paket layanan."""
        with get_connection() as koneksi:
            hewan = [dict(b) for b in koneksi.execute(
                """SELECT p.*, o.nama AS pemilik FROM pets p JOIN owners o ON o.id = p.owner_id
                   WHERE NOT EXISTS (SELECT 1 FROM transactions t
                                     WHERE t.pet_id = p.id AND t.status = 'Menginap')
                   ORDER BY p.nama COLLATE NOCASE""")]
            kandang = [dict(b) for b in koneksi.execute(
                "SELECT * FROM cages WHERE status = 'Kosong' ORDER BY nomor")]
            layanan = [dict(b) for b in koneksi.execute(
                "SELECT * FROM services ORDER BY nama COLLATE NOCASE")]
        return hewan, kandang, layanan

    @staticmethod
    def _cek_lama(lama_hari):
        if not 1 <= lama_hari <= LAMA_MAKS:
            raise ValidasiError("Lama menginap harus antara 1 dan {} hari.".format(LAMA_MAKS))

    @staticmethod
    def _model_hewan(pet):
        try:
            return buat_model_hewan(pet["nama"], pet["jenis"], pet["ras"], pet["umur"], pet["berat_kg"])
        except ValueError as error:
            raise ValidasiError(str(error)) from error

    def estimasi(self, pet, lama_hari, layanan):
        """Menghitung biaya tanpa menyimpan apa pun. Dipakai untuk pratinjau di form."""
        self._cek_lama(lama_hari)
        hewan = self._model_hewan(pet)
        harga_dasar = self._pengaturan.harga_dasar()
        item = tuple((l["nama"], l["harga"]) for l in layanan)
        return Rincian(
            lama_hari=lama_hari,
            tarif_per_hari=hewan.tarif_per_hari(harga_dasar),
            aturan_tarif=type(hewan).aturan_tarif(harga_dasar),
            biaya_menginap=hewan.hitung_biaya(harga_dasar, lama_hari),
            layanan=item,
            biaya_layanan=sum(harga for _, harga in item),
        )

    @lindungi_db
    def checkin(self, pet_id, kandang_id, tanggal_masuk, lama_hari, layanan_ids, catatan=""):
        self._cek_lama(lama_hari)
        catatan = (catatan or "").strip()
        if len(catatan) > 300:
            raise ValidasiError("Catatan maksimal 300 karakter.")
        harga_dasar = self._pengaturan.harga_dasar()
        with get_connection() as koneksi:
            pet = koneksi.execute("SELECT * FROM pets WHERE id = ?", (pet_id,)).fetchone()
            kandang = koneksi.execute("SELECT * FROM cages WHERE id = ?", (kandang_id,)).fetchone()
            if pet is None or kandang is None:
                raise ValidasiError("Pilih hewan dan kandang kosong terlebih dahulu.")
            if pet["jenis"] != kandang["jenis_hewan"]:
                raise ValidasiError("Jenis kandang harus sesuai dengan jenis hewan.")
            aktif = koneksi.execute(
                "SELECT COUNT(*) FROM transactions WHERE pet_id = ? AND status = 'Menginap'",
                (pet_id,),
            ).fetchone()[0]
            if aktif:
                raise ValidasiError("Hewan ini masih menginap dan belum dapat check-in lagi.")
            layanan = []
            for layanan_id in dict.fromkeys(layanan_ids):
                baris = koneksi.execute("SELECT * FROM services WHERE id = ?", (layanan_id,)).fetchone()
                if baris is None:
                    raise ValidasiError("Paket layanan yang dipilih sudah dihapus. Muat ulang pilihan.")
                layanan.append(baris)
            hewan = self._model_hewan(dict(pet))
            biaya_menginap = hewan.hitung_biaya(harga_dasar, lama_hari)
            biaya_layanan = sum(l["harga"] for l in layanan)
            hasil = koneksi.execute(
                "UPDATE cages SET status = 'Terisi' WHERE id = ? AND status = 'Kosong'", (kandang_id,)
            )
            if hasil.rowcount != 1:
                raise ValidasiError("Kandang sudah tidak kosong. Muat ulang pilihan.")
            keluar = tanggal_masuk + timedelta(days=lama_hari)
            transaksi_id = koneksi.execute(
                """INSERT INTO transactions
                   (pet_id, cage_id, service_id, tanggal_masuk, tanggal_keluar, lama_hari,
                    biaya_menginap, biaya_layanan, total_biaya, status, status_layanan, catatan)
                   VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, 'Menginap', ?, ?)""",
                (pet_id, kandang_id, tanggal_masuk.isoformat(), keluar.isoformat(), lama_hari,
                 biaya_menginap, biaya_layanan, biaya_menginap + biaya_layanan,
                 Transaksi.STATUS_LAYANAN[0] if layanan else Transaksi.TANPA_LAYANAN, catatan),
            ).lastrowid
            koneksi.executemany(
                "INSERT INTO transaction_services (transaction_id, service_id, nama, harga) "
                "VALUES (?, ?, ?, ?)",
                [(transaksi_id, l["id"], l["nama"], l["harga"]) for l in layanan],
            )
        return transaksi_id

    # --- membaca transaksi ------------------------------------------------------

    @lindungi_db
    def daftar_aktif(self):
        with get_connection() as koneksi:
            baris = koneksi.execute(
                _SQL_TRANSAKSI + " WHERE t.status = 'Menginap' ORDER BY t.tanggal_keluar, t.id"
            ).fetchall()
        return [Transaksi.dari_row(dict(b)) for b in baris]

    @lindungi_db
    def detail(self, transaksi_id):
        """Baris transaksi lengkap beserta rincian layanan, untuk struk dan ekspor."""
        with get_connection() as koneksi:
            baris = koneksi.execute(_SQL_TRANSAKSI + " WHERE t.id = ?", (transaksi_id,)).fetchone()
            if baris is None:
                raise ValidasiError("Transaksi tidak ditemukan.")
            item = [dict(b) for b in koneksi.execute(
                "SELECT nama, harga FROM transaction_services WHERE transaction_id = ? ORDER BY id",
                (transaksi_id,))]
        data = dict(baris)
        data["layanan_items"] = item
        return data

    def ambil(self, transaksi_id):
        """Mengembalikan (Transaksi, daftar_layanan) untuk satu transaksi."""
        data = self.detail(transaksi_id)
        return Transaksi.dari_row(data), data["layanan_items"]

    # --- tagihan, perpanjangan, check-out ---------------------------------------

    def hitung_tagihan(self, transaksi, hari_ini=None):
        hari_ini = hari_ini or self.hari_ini()
        telat = transaksi.hari_terlambat(hari_ini)
        return Tagihan(
            lama_hari=transaksi.lama_hari + telat,
            tanggal_keluar=hari_ini if telat else transaksi.tanggal_keluar,
            hari_terlambat=telat,
            biaya_menginap=transaksi.biaya_menginap,
            biaya_telat=telat * transaksi.tarif_per_hari,
            biaya_layanan=transaksi.biaya_layanan,
        )

    @lindungi_db
    def perpanjang(self, transaksi_id, tambah_hari):
        if not 1 <= tambah_hari <= PERPANJANG_MAKS:
            raise ValidasiError("Perpanjangan harus antara 1 dan {} hari.".format(PERPANJANG_MAKS))
        with get_connection() as koneksi:
            baris = koneksi.execute(_SQL_TRANSAKSI + " WHERE t.id = ?", (transaksi_id,)).fetchone()
            if baris is None or baris["status"] != "Menginap":
                raise ValidasiError("Transaksi tidak lagi aktif. Muat ulang daftar.")
            t = Transaksi.dari_row(dict(baris))
            tambahan = tambah_hari * t.tarif_per_hari
            koneksi.execute(
                """UPDATE transactions SET lama_hari = ?, tanggal_keluar = ?,
                          biaya_menginap = ?, total_biaya = ? WHERE id = ?""",
                (t.lama_hari + tambah_hari,
                 (t.tanggal_keluar + timedelta(days=tambah_hari)).isoformat(),
                 t.biaya_menginap + tambahan, t.total_biaya + tambahan, transaksi_id),
            )

    @lindungi_db
    def ubah_status_layanan(self, transaksi_id, status):
        with get_connection() as koneksi:
            baris = koneksi.execute(_SQL_TRANSAKSI + " WHERE t.id = ?", (transaksi_id,)).fetchone()
            if baris is None or baris["status"] != "Menginap":
                raise ValidasiError("Transaksi tidak lagi aktif. Muat ulang daftar.")
            if not baris["jumlah_layanan"]:
                raise ValidasiError("Transaksi ini tidak memiliki paket layanan.")
            try:  # aturan urutan status ada di models/transaksi.py
                Transaksi.dari_row(dict(baris)).cek_status_layanan_baru(status)
            except ValueError as error:
                raise ValidasiError(str(error)) from error
            koneksi.execute(
                "UPDATE transactions SET status_layanan = ? WHERE id = ?", (status, transaksi_id)
            )

    def checkout(self, transaksi_id, jumlah_bayar, kasir="", hari_ini=None):
        return self.checkout_gabungan([transaksi_id], jumlah_bayar, kasir, hari_ini)[0]

    @lindungi_db
    def checkout_gabungan(self, ids, jumlah_bayar, kasir="", hari_ini=None):
        """Check-out satu atau beberapa hewan (boleh beda pemilik) dalam satu pembayaran dan satu struk.

        Kembalian dicatat pada transaksi pertama, jadi jumlah Dibayar dan Kembalian seluruh
        kelompok sama dengan yang diterima kasir.
        """
        hari_ini = hari_ini or self.hari_ini()
        ids = list(dict.fromkeys(ids))
        if not ids:
            raise ValidasiError("Pilih transaksi yang akan diproses.")
        waktu = datetime.combine(hari_ini, datetime.now().time()).isoformat(timespec="seconds")
        with get_connection() as koneksi:
            daftar = []
            for transaksi_id in ids:
                baris = koneksi.execute(_SQL_TRANSAKSI + " WHERE t.id = ?", (transaksi_id,)).fetchone()
                if baris is None:
                    raise ValidasiError("Transaksi tidak ditemukan.")
                t = Transaksi.dari_row(dict(baris))
                if t.status != "Menginap":
                    raise ValidasiError("Transaksi ini sudah selesai.")
                daftar.append((t, self.hitung_tagihan(t, hari_ini)))
            total = sum(tagihan.total for _, tagihan in daftar)
            try:
                kembalian_total = Transaksi.hitung_kembalian(total, jumlah_bayar)
            except ValueError as error:
                raise ValidasiError(str(error)) from error
            for urutan, (t, tagihan) in enumerate(daftar):
                kembalian = kembalian_total if urutan == 0 else 0
                hasil = koneksi.execute(
                    """UPDATE transactions
                       SET status = 'Selesai', lama_hari = ?, tanggal_keluar = ?, biaya_menginap = ?,
                           total_biaya = ?, jumlah_bayar = ?, kembalian = ?, waktu_checkout = ?, kasir = ?,
                           struk_id = ?
                       WHERE id = ? AND status = 'Menginap'""",
                    (tagihan.lama_hari, tagihan.tanggal_keluar.isoformat(),
                     tagihan.biaya_menginap + tagihan.biaya_telat, tagihan.total,
                     tagihan.total + kembalian, kembalian, waktu, kasir, ids[0], t.id),
                )
                if hasil.rowcount != 1:
                    raise ValidasiError("Transaksi tidak lagi aktif. Muat ulang daftar.")
                koneksi.execute("UPDATE cages SET status = 'Kosong' WHERE id = ?", (t.cage_id,))
        return [self.detail(i) for i in ids]

    @lindungi_db
    def kelompok_struk(self, transaksi_id):
        """Semua transaksi yang dibayar dalam struk yang sama dengan transaksi ini."""
        d = self.detail(transaksi_id)
        if d["struk_id"] is None:
            return [d]
        with get_connection() as koneksi:
            ids = [b["id"] for b in koneksi.execute(
                "SELECT id FROM transactions WHERE struk_id = ? ORDER BY id", (d["struk_id"],))]
        return [self.detail(i) for i in ids]

    # --- beranda ---------------------------------------------------------------

    @lindungi_db
    def papan_kandang(self):
        hari = self.hari_ini()
        with get_connection() as koneksi:
            baris = koneksi.execute(
                """SELECT c.id, c.nomor, c.jenis_hewan, c.status,
                          t.id AS transaksi_id, t.tanggal_keluar, p.nama AS hewan
                   FROM cages c
                   LEFT JOIN transactions t ON t.cage_id = c.id AND t.status = 'Menginap'
                   LEFT JOIN pets p ON p.id = t.pet_id
                   ORDER BY c.nomor"""
            ).fetchall()
        papan = []
        for b in baris:
            item = dict(b)
            if item["transaksi_id"] is None:
                item["kondisi"] = "manual" if item["status"] == "Terisi" else "kosong"
            else:
                keluar = date.fromisoformat(item["tanggal_keluar"])
                item["terlambat_hari"] = max(0, (hari - keluar).days)
                item["kondisi"] = ("terlambat" if keluar < hari
                                   else "keluar_hari_ini" if keluar == hari else "menginap")
            papan.append(item)
        return papan

    @lindungi_db
    def ringkasan(self):
        hari = self.hari_ini().isoformat()
        with get_connection() as koneksi:
            baris = koneksi.execute(
                """SELECT
                     (SELECT COUNT(*) FROM cages) AS kandang_total,
                     (SELECT COUNT(*) FROM cages WHERE status = 'Terisi') AS kandang_terisi,
                     (SELECT COUNT(*) FROM transactions
                       WHERE status = 'Menginap' AND tanggal_keluar = ?) AS keluar_hari_ini,
                     (SELECT COUNT(*) FROM transactions
                       WHERE status = 'Menginap' AND tanggal_keluar < ?) AS terlambat,
                     (SELECT COALESCE(SUM(total_biaya), 0) FROM transactions
                       WHERE status = 'Selesai'
                         AND substr(COALESCE(waktu_checkout, tanggal_keluar), 1, 10) = ?
                     ) AS pendapatan_hari_ini""",
                (hari, hari, hari),
            ).fetchone()
        return dict(baris)

    @lindungi_db
    def rekap_pendapatan(self):
        """Rekap kasir: pendapatan hari ini, total seluruh pendapatan, dan jumlah transaksi selesai."""
        hari = self.hari_ini().isoformat()
        with get_connection() as koneksi:
            baris = koneksi.execute(
                """SELECT COUNT(*) AS jumlah_selesai,
                          COALESCE(SUM(total_biaya), 0) AS total_pendapatan,
                          COALESCE(SUM(CASE WHEN substr(COALESCE(waktu_checkout, tanggal_keluar), 1, 10) = ?
                                            THEN total_biaya END), 0) AS pendapatan_hari_ini
                   FROM transactions WHERE status = 'Selesai'""",
                (hari,),
            ).fetchone()
        return dict(baris)

    # --- riwayat dan ekspor -----------------------------------------------------

    @lindungi_db
    def riwayat(self, status=None, dari=None, sampai=None, kata=""):
        """Mengembalikan (daftar_baris, total_pendapatan_selesai) sesuai filter."""
        kondisi, param = [], []
        if status in ("Menginap", "Selesai"):
            kondisi.append("t.status = ?")
            param.append(status)
        if dari:
            kondisi.append("t.tanggal_masuk >= ?")
            param.append(dari.isoformat())
        if sampai:
            kondisi.append("t.tanggal_masuk <= ?")
            param.append(sampai.isoformat())
        kata = (kata or "").strip()
        if kata:
            kondisi.append("(p.nama LIKE ? OR o.nama LIKE ? OR c.nomor LIKE ?)")
            param.extend(["%{}%".format(kata)] * 3)
        sql = _SQL_TRANSAKSI
        if kondisi:
            sql += " WHERE " + " AND ".join(kondisi)
        sql += " ORDER BY t.id DESC"
        with get_connection() as koneksi:
            baris = [dict(b) for b in koneksi.execute(sql, param)]
        total = sum(b["total_biaya"] for b in baris if b["status"] == "Selesai")
        return baris, total

    @staticmethod
    def ekspor_csv(baris, path):
        kepala = ("ID", "Hewan", "Jenis", "Pemilik", "Kandang", "Masuk", "Keluar", "Hari",
                  "Biaya menginap", "Biaya layanan", "Total", "Status", "Status layanan",
                  "Dibayar", "Kembalian", "Waktu check-out", "Kasir", "Catatan")
        with open(path, "w", newline="", encoding="utf-8-sig") as berkas:
            penulis = csv.writer(berkas)
            penulis.writerow(kepala)
            for b in baris:
                penulis.writerow(_aman_csv(v) for v in (
                    b["id"], b["nama_hewan"], b["jenis_hewan"], b["nama_pemilik"],
                    b["nomor_kandang"], b["tanggal_masuk"], b["tanggal_keluar"], b["lama_hari"],
                    b["biaya_menginap"], b["biaya_layanan"], b["total_biaya"], b["status"],
                    b["status_layanan"], b["jumlah_bayar"] if b["jumlah_bayar"] is not None else "",
                    b["kembalian"] if b["kembalian"] is not None else "",
                    b["waktu_checkout"] or "", b["kasir"], b["catatan"],
                ))
        return len(baris)
