"""Akses data untuk data master: pemilik, hewan, layanan, kandang, pegawai, pengaturan.

RepositoriDasar memegang alur CRUD yang sama (template method). Setiap turunan hanya
mengisi aturan validasi dan pemeriksaan khusus miliknya.
"""

import sqlite3
from abc import ABC, abstractmethod

from database import HARGA_DASAR_AWAL, get_connection
from models.hewan import JENIS_HEWAN, buat_model_hewan
from models.layanan import Layanan
from models.pemilik import Pemilik
from models.user import User
from services.errors import (
    AutentikasiError, ValidasiError, lindungi_db, terjemahkan_integritas,
)
from services.format import parse_rupiah


class RepositoriDasar(ABC):
    tabel = ""
    urutan = "id"
    pesan_terpakai = "Data masih dipakai data lain."
    pesan_duplikat = "Data sudah ada."

    @abstractmethod
    def bersihkan(self, nilai, objek_id=None):
        """Memvalidasi isian form dan mengembalikan dict kolom -> nilai siap simpan."""

    def _periksa_ubah(self, koneksi, objek_id, data):
        """Titik masuk untuk aturan khusus sebelum UPDATE."""

    def _periksa_hapus(self, koneksi, objek_id):
        """Titik masuk untuk aturan khusus sebelum DELETE."""

    @lindungi_db
    def daftar(self):
        with get_connection() as koneksi:
            sql = "SELECT * FROM {} ORDER BY {}".format(self.tabel, self.urutan)
            return [dict(baris) for baris in koneksi.execute(sql)]

    @lindungi_db
    def tambah(self, nilai):
        data = self.bersihkan(nilai)
        kolom = list(data)
        sql = "INSERT INTO {} ({}) VALUES ({})".format(
            self.tabel, ", ".join(kolom), ", ".join("?" for _ in kolom)
        )
        try:
            with get_connection() as koneksi:
                return koneksi.execute(sql, [data[k] for k in kolom]).lastrowid
        except sqlite3.IntegrityError as error:
            raise terjemahkan_integritas(error, self.pesan_terpakai, self.pesan_duplikat) from error

    @lindungi_db
    def ubah(self, objek_id, nilai):
        data = self.bersihkan(nilai, objek_id)
        kolom = list(data)
        sql = "UPDATE {} SET {} WHERE id = ?".format(
            self.tabel, ", ".join("{} = ?".format(k) for k in kolom)
        )
        try:
            with get_connection() as koneksi:
                self._periksa_ubah(koneksi, objek_id, data)
                hasil = koneksi.execute(sql, [data[k] for k in kolom] + [objek_id])
                if hasil.rowcount != 1:
                    raise ValidasiError("Data tidak ditemukan. Muat ulang daftar.")
        except sqlite3.IntegrityError as error:
            raise terjemahkan_integritas(error, self.pesan_terpakai, self.pesan_duplikat) from error

    @lindungi_db
    def hapus(self, objek_id):
        try:
            with get_connection() as koneksi:
                self._periksa_hapus(koneksi, objek_id)
                koneksi.execute("DELETE FROM {} WHERE id = ?".format(self.tabel), (objek_id,))
        except sqlite3.IntegrityError as error:
            raise terjemahkan_integritas(error, self.pesan_terpakai, self.pesan_duplikat) from error


class PemilikRepo(RepositoriDasar):
    tabel = "owners"
    urutan = "nama COLLATE NOCASE"
    pesan_terpakai = "Hapus data hewan milik pemilik ini terlebih dahulu."

    def bersihkan(self, nilai, objek_id=None):
        try:
            pemilik = Pemilik(nilai.get("nama"), nilai.get("telepon"), nilai.get("alamat"))
        except ValueError as error:
            raise ValidasiError(str(error)) from error
        return {"nama": pemilik.get_nama(), "telepon": pemilik.get_telepon(),
                "alamat": pemilik.get_alamat()}


class HewanRepo(RepositoriDasar):
    tabel = "pets"
    pesan_terpakai = "Hewan ini sudah punya transaksi penitipan."

    @lindungi_db
    def daftar(self):
        with get_connection() as koneksi:
            baris = koneksi.execute(
                """SELECT p.*, o.nama AS nama_pemilik,
                          CASE WHEN EXISTS (SELECT 1 FROM transactions t
                                            WHERE t.pet_id = p.id AND t.status = 'Menginap')
                               THEN 'Menginap' ELSE '' END AS status
                   FROM pets p JOIN owners o ON o.id = p.owner_id
                   ORDER BY p.nama COLLATE NOCASE"""
            )
            return [dict(b) for b in baris]

    def bersihkan(self, nilai, objek_id=None):
        if not nilai.get("owner_id"):
            raise ValidasiError("Pilih pemilik hewan.")
        try:
            hewan = buat_model_hewan(
                nilai.get("nama"), nilai.get("jenis"), nilai.get("ras"),
                nilai.get("umur"), nilai.get("berat_kg"),
            )
        except ValueError as error:
            raise ValidasiError(str(error)) from error
        return {"owner_id": int(nilai["owner_id"]), "nama": hewan.get_nama(),
                "jenis": hewan.get_jenis(), "ras": hewan.get_ras(),
                "umur": hewan.get_umur(), "berat_kg": hewan.get_berat_kg()}

    def _periksa_ubah(self, koneksi, objek_id, data):
        lama = koneksi.execute("SELECT jenis FROM pets WHERE id = ?", (objek_id,)).fetchone()
        if lama is None or lama["jenis"] == data["jenis"]:
            return
        menginap = koneksi.execute(
            "SELECT COUNT(*) FROM transactions WHERE pet_id = ? AND status = 'Menginap'",
            (objek_id,),
        ).fetchone()[0]
        if menginap:
            raise ValidasiError("Jenis hewan tidak dapat diubah selama hewan masih menginap.")


class LayananRepo(RepositoriDasar):
    tabel = "services"
    urutan = "nama COLLATE NOCASE"

    def bersihkan(self, nilai, objek_id=None):
        harga = parse_rupiah(nilai.get("harga"), "Harga")
        try:
            layanan = Layanan(nilai.get("nama"), nilai.get("kategori"), harga, nilai.get("deskripsi"))
        except ValueError as error:
            raise ValidasiError(str(error)) from error
        return {"nama": layanan.get_nama(), "kategori": layanan.get_kategori(),
                "harga": layanan.get_harga(), "deskripsi": layanan.get_deskripsi()}


class KandangRepo(RepositoriDasar):
    tabel = "cages"
    urutan = "nomor"
    pesan_terpakai = "Kandang sudah tercatat pada transaksi."
    pesan_duplikat = "Nomor kandang sudah digunakan."

    def bersihkan(self, nilai, objek_id=None):
        nomor = str(nilai.get("nomor") or "").strip().upper()
        jenis = nilai.get("jenis_hewan")
        status = nilai.get("status") or "Kosong"
        if not nomor:
            raise ValidasiError("Nomor kandang wajib diisi.")
        if jenis not in JENIS_HEWAN:
            raise ValidasiError("Pilih jenis hewan untuk kandang ini.")
        if status not in ("Kosong", "Terisi"):
            raise ValidasiError("Status kandang harus Kosong atau Terisi.")
        return {"nomor": nomor, "jenis_hewan": jenis, "status": status}

    @staticmethod
    def _transaksi_aktif(koneksi, objek_id):
        return koneksi.execute(
            "SELECT COUNT(*) FROM transactions WHERE cage_id = ? AND status = 'Menginap'",
            (objek_id,),
        ).fetchone()[0]

    def _periksa_ubah(self, koneksi, objek_id, data):
        if not self._transaksi_aktif(koneksi, objek_id):
            return
        if data["status"] == "Kosong":
            raise ValidasiError("Check-out transaksi aktif terlebih dahulu sebelum mengosongkan kandang.")
        lama = koneksi.execute("SELECT jenis_hewan FROM cages WHERE id = ?", (objek_id,)).fetchone()
        if lama and lama["jenis_hewan"] != data["jenis_hewan"]:
            raise ValidasiError("Jenis kandang tidak dapat diubah selama kandang dipakai.")

    def _periksa_hapus(self, koneksi, objek_id):
        if self._transaksi_aktif(koneksi, objek_id):
            raise ValidasiError("Kandang sedang dipakai. Check-out hewannya terlebih dahulu.")


class PegawaiRepo(RepositoriDasar):
    tabel = "users"
    urutan = "nama COLLATE NOCASE"
    pesan_duplikat = "Username sudah digunakan."

    @lindungi_db
    def daftar(self):
        with get_connection() as koneksi:
            baris = koneksi.execute(
                "SELECT id, nama, username, role FROM users ORDER BY nama COLLATE NOCASE"
            )
            return [dict(b) for b in baris]

    def bersihkan(self, nilai, objek_id=None):
        sandi = nilai.get("password") or ""
        ganti_sandi = bool(sandi) or objek_id is None
        try:
            user = User(nilai.get("nama"), nilai.get("username"), nilai.get("role") or "Pegawai")
            if ganti_sandi:
                user.set_password(sandi)
        except ValueError as error:
            raise ValidasiError(str(error)) from error
        data = {"nama": user.get_nama(), "username": user.get_username(), "role": user.get_role()}
        if ganti_sandi:
            data["password"] = user.get_password_hash()
        return data

    @staticmethod
    def _admin_terakhir(koneksi, objek_id):
        baris = koneksi.execute("SELECT role FROM users WHERE id = ?", (objek_id,)).fetchone()
        if baris is None or baris["role"] != "Admin":
            return False
        return koneksi.execute("SELECT COUNT(*) FROM users WHERE role = 'Admin'").fetchone()[0] == 1

    def _periksa_ubah(self, koneksi, objek_id, data):
        if data["role"] != "Admin" and self._admin_terakhir(koneksi, objek_id):
            raise ValidasiError("Minimal satu akun Admin harus ada.")

    def _periksa_hapus(self, koneksi, objek_id):
        if self._admin_terakhir(koneksi, objek_id):
            raise ValidasiError("Minimal satu akun Admin harus ada.")

    @lindungi_db
    def hapus(self, objek_id, oleh_id=None):
        if oleh_id is not None and int(objek_id) == int(oleh_id):
            raise ValidasiError("Akun yang sedang dipakai tidak dapat dihapus.")
        super().hapus(objek_id)


class AuthService:
    @staticmethod
    @lindungi_db
    def masuk(username, password):
        username = (username or "").strip()
        if not username or not password:
            raise ValidasiError("Username dan password wajib diisi.")
        with get_connection() as koneksi:
            baris = koneksi.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        user = User.dari_row(baris) if baris else None
        if user is None or not user.cocok_password(password):
            raise AutentikasiError("Username atau password tidak sesuai.")
        return user


class PengaturanService:
    KUNCI_HARGA_DASAR = "harga_dasar_hari"

    @lindungi_db
    def ambil(self, kunci, bawaan=None):
        with get_connection() as koneksi:
            baris = koneksi.execute("SELECT nilai FROM settings WHERE kunci = ?", (kunci,)).fetchone()
        return baris["nilai"] if baris else bawaan

    @lindungi_db
    def atur(self, kunci, nilai):
        with get_connection() as koneksi:
            koneksi.execute(
                "INSERT INTO settings (kunci, nilai) VALUES (?, ?) "
                "ON CONFLICT(kunci) DO UPDATE SET nilai = excluded.nilai",
                (kunci, str(nilai)),
            )

    def harga_dasar(self):
        return int(self.ambil(self.KUNCI_HARGA_DASAR, HARGA_DASAR_AWAL))

    def atur_harga_dasar(self, teks):
        harga = parse_rupiah(teks, "Tarif dasar")
        if not 1000 <= harga <= 10_000_000:
            raise ValidasiError("Tarif dasar harus antara Rp 1.000 dan Rp 10.000.000.")
        self.atur(self.KUNCI_HARGA_DASAR, harga)
        return harga
