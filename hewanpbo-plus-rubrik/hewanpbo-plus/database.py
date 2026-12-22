"""Koneksi SQLite, skema, migrasi dari versi awal, dan data contoh."""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from services.errors import lindungi_db
from services.keamanan import hash_password, sudah_di_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("PETHOTEL_DB", BASE_DIR / "pethotel.db"))
VERSI_SKEMA = 4
HARGA_DASAR_AWAL = 30000


@contextmanager
def get_connection():
    """Membuka koneksi yang otomatis commit, rollback, dan ditutup."""
    koneksi = sqlite3.connect(DB_PATH)
    koneksi.row_factory = sqlite3.Row
    koneksi.execute("PRAGMA foreign_keys = ON")
    try:
        yield koneksi
        koneksi.commit()
    except Exception:
        koneksi.rollback()
        raise
    finally:
        koneksi.close()


SKEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Pegawai'
);
CREATE TABLE IF NOT EXISTS owners (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    telepon TEXT NOT NULL,
    alamat TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    nama TEXT NOT NULL,
    jenis TEXT NOT NULL CHECK (jenis IN ('Kucing', 'Anjing', 'Kelinci')),
    ras TEXT NOT NULL,
    umur INTEGER NOT NULL CHECK (umur >= 0),
    berat_kg REAL NOT NULL CHECK (berat_kg > 0),
    FOREIGN KEY (owner_id) REFERENCES owners(id) ON DELETE RESTRICT
);
CREATE TABLE IF NOT EXISTS services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    kategori TEXT NOT NULL,
    harga INTEGER NOT NULL CHECK (harga >= 0),
    deskripsi TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS cages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nomor TEXT NOT NULL UNIQUE,
    jenis_hewan TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Kosong' CHECK (status IN ('Kosong', 'Terisi'))
);
CREATE TABLE IF NOT EXISTS settings (
    kunci TEXT PRIMARY KEY,
    nilai TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL,
    cage_id INTEGER NOT NULL,
    service_id INTEGER,
    tanggal_masuk TEXT NOT NULL,
    tanggal_keluar TEXT NOT NULL,
    lama_hari INTEGER NOT NULL CHECK (lama_hari > 0),
    biaya_menginap INTEGER NOT NULL,
    biaya_layanan INTEGER NOT NULL DEFAULT 0,
    total_biaya INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'Menginap' CHECK (status IN ('Menginap', 'Selesai')),
    status_layanan TEXT NOT NULL DEFAULT 'Menunggu',
    jumlah_bayar INTEGER,
    kembalian INTEGER,
    catatan TEXT NOT NULL DEFAULT '',
    waktu_checkout TEXT,
    kasir TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE RESTRICT,
    FOREIGN KEY (cage_id) REFERENCES cages(id) ON DELETE RESTRICT,
    FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL
);
CREATE TABLE IF NOT EXISTS transaction_services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id INTEGER NOT NULL,
    service_id INTEGER,
    nama TEXT NOT NULL,
    harga INTEGER NOT NULL CHECK (harga >= 0),
    FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
    FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_transaksi_status ON transactions(status);
CREATE INDEX IF NOT EXISTS idx_transaksi_pet ON transactions(pet_id, status);
CREATE INDEX IF NOT EXISTS idx_layanan_transaksi ON transaction_services(transaction_id);
"""


def _kolom(koneksi, tabel):
    return {baris["name"] for baris in koneksi.execute("PRAGMA table_info({})".format(tabel))}


def _migrasi(koneksi):
    """Menyesuaikan database buatan versi awal tanpa menghapus datanya."""
    kolom = _kolom(koneksi, "transactions")
    tambahan = (
        ("catatan", "TEXT NOT NULL DEFAULT ''"),
        ("waktu_checkout", "TEXT"),
        ("kasir", "TEXT NOT NULL DEFAULT ''"),
        ("struk_id", "INTEGER"),  # id transaksi pertama dalam satu struk gabungan
    )
    for nama, definisi in tambahan:
        if nama not in kolom:
            koneksi.execute("ALTER TABLE transactions ADD COLUMN {} {}".format(nama, definisi))
    # Nama status layanan mengikuti rubrik: Menunggu -> Dikerjakan -> Selesai.
    koneksi.execute("UPDATE transactions SET status_layanan = 'Menunggu' WHERE status_layanan = 'Belum Diproses'")
    koneksi.execute("UPDATE transactions SET status_layanan = 'Dikerjakan' WHERE status_layanan = 'Dalam Proses'")
    # Satu paket layanan per transaksi (versi awal) menjadi satu baris rincian.
    koneksi.execute(
        """INSERT INTO transaction_services (transaction_id, service_id, nama, harga)
           SELECT t.id, t.service_id, s.nama, t.biaya_layanan
           FROM transactions t JOIN services s ON s.id = t.service_id
           WHERE t.service_id IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM transaction_services x WHERE x.transaction_id = t.id)"""
    )


def _hash_password_lama(koneksi):
    for baris in koneksi.execute("SELECT id, password FROM users").fetchall():
        if not sudah_di_hash(baris["password"]):
            koneksi.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (hash_password(baris["password"]), baris["id"]),
            )


def _data_contoh(koneksi):
    kosong = lambda tabel: koneksi.execute("SELECT COUNT(*) FROM {}".format(tabel)).fetchone()[0] == 0
    if kosong("users"):
        koneksi.executemany(
            "INSERT INTO users (nama, username, password, role) VALUES (?, ?, ?, ?)",
            [
                ("Administrator", "admin", hash_password("admin123"), "Admin"),
                ("Pegawai Contoh", "pegawai", hash_password("pegawai123"), "Pegawai"),
            ],
        )
    if kosong("owners"):
        koneksi.executemany(
            "INSERT INTO owners (nama, telepon, alamat) VALUES (?, ?, ?)",
            [
                ("Ayu Lestari", "081234567890", "Jl. Melati No. 10"),
                ("Budi Santoso", "082233445566", "Jl. Kenanga No. 5"),
            ],
        )
    if kosong("pets"):
        koneksi.executemany(
            "INSERT INTO pets (owner_id, nama, jenis, ras, umur, berat_kg) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, "Milo", "Kucing", "Domestik", 2, 4.2),
                (2, "Bruno", "Anjing", "Golden Retriever", 3, 18.0),
                (1, "Mochi", "Kelinci", "Mini Rex", 1, 1.5),
            ],
        )
    if kosong("services"):
        koneksi.executemany(
            "INSERT INTO services (nama, kategori, harga, deskripsi) VALUES (?, ?, ?, ?)",
            [
                ("Mandi & Sisir", "Grooming", 50000, "Mandi, pengeringan, dan sisir."),
                ("Potong Kuku", "Perawatan", 20000, "Perawatan kuku hewan."),
                ("Paket Lengkap", "Grooming", 85000, "Mandi, sisir, dan potong kuku."),
            ],
        )
    if kosong("cages"):
        koneksi.executemany(
            "INSERT INTO cages (nomor, jenis_hewan) VALUES (?, ?)",
            [("K-01", "Kucing"), ("K-02", "Kucing"), ("A-01", "Anjing"),
             ("A-02", "Anjing"), ("L-01", "Kelinci"), ("L-02", "Kelinci")],
        )
    koneksi.execute(
        "INSERT OR IGNORE INTO settings (kunci, nilai) VALUES ('harga_dasar_hari', ?)",
        (str(HARGA_DASAR_AWAL),),
    )


def init_db():
    """Membuat tabel, menjalankan migrasi, dan mengisi data contoh bila kosong."""
    with get_connection() as koneksi:
        koneksi.executescript(SKEMA)
        versi = koneksi.execute("PRAGMA user_version").fetchone()[0]
        if versi < VERSI_SKEMA:
            _migrasi(koneksi)
            koneksi.execute("PRAGMA user_version = {}".format(VERSI_SKEMA))
            if versi == 0:  # hanya database baru atau versi awal; data yang sengaja dikosongkan tidak diisi lagi
                _data_contoh(koneksi)
                _hash_password_lama(koneksi)


@lindungi_db
def cadangkan(folder=None):
    """Menyalin database ke folder cadangan dan mengembalikan path file hasilnya."""
    folder = Path(folder) if folder else DB_PATH.parent / "cadangan"
    folder.mkdir(parents=True, exist_ok=True)
    tujuan = folder / "pethotel-{:%Y%m%d-%H%M%S}.db".format(datetime.now())
    sumber = sqlite3.connect(DB_PATH)
    salinan = sqlite3.connect(tujuan)
    try:
        sumber.backup(salinan)
    finally:
        salinan.close()
        sumber.close()
    return tujuan
