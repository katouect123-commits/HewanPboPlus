"""Kesalahan yang dipahami aplikasi.

Service melempar kelas turunan AplikasiError. View menampilkannya sebagai pesan
singkat, sehingga tidak ada blok try/except sqlite3 yang berulang di setiap tombol.
"""

import functools
import sqlite3


class AplikasiError(Exception):
    judul = "Kesalahan"


class ValidasiError(AplikasiError):
    judul = "Validasi"


class DuplikatError(AplikasiError):
    judul = "Data duplikat"


class DataTerpakaiError(AplikasiError):
    judul = "Tidak dapat dihapus"


class AutentikasiError(AplikasiError):
    judul = "Login gagal"


def lindungi_db(fungsi):
    """Mengubah sqlite3.Error yang tidak dikenal menjadi AplikasiError."""

    @functools.wraps(fungsi)
    def bungkus(*args, **kwargs):
        try:
            return fungsi(*args, **kwargs)
        except AplikasiError:
            raise
        except sqlite3.Error as error:
            raise AplikasiError("Operasi database gagal: {}".format(error)) from error

    return bungkus


def terjemahkan_integritas(error, pesan_terpakai="Data masih dipakai data lain.",
                           pesan_duplikat="Data sudah ada."):
    """Memetakan sqlite3.IntegrityError ke kesalahan aplikasi yang jelas."""
    teks = str(error).upper()
    if "UNIQUE" in teks:
        return DuplikatError(pesan_duplikat)
    if "FOREIGN KEY" in teks:
        return DataTerpakaiError(pesan_terpakai)
    return AplikasiError("Data ditolak database: {}".format(error))
