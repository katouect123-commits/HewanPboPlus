"""Model data pemilik hewan."""

import re

_POLA_TELEPON = re.compile(r"^[0-9+\-\s()]+$")


class Pemilik:
    def __init__(self, nama, telepon, alamat="", pemilik_id=None):
        self.__id = pemilik_id
        self.set_nama(nama)
        self.set_telepon(telepon)
        self.set_alamat(alamat)

    def get_id(self):
        return self.__id

    def get_nama(self):
        return self.__nama

    def set_nama(self, nama):
        nama = str(nama or "").strip()
        if not nama:
            raise ValueError("Nama pemilik wajib diisi.")
        self.__nama = nama

    def get_telepon(self):
        return self.__telepon

    def set_telepon(self, telepon):
        telepon = str(telepon or "").strip()
        jumlah_angka = len(re.sub(r"\D", "", telepon))
        if not _POLA_TELEPON.match(telepon) or not 8 <= jumlah_angka <= 15:
            raise ValueError("Telepon harus berisi 8 sampai 15 angka, misalnya 081234567890.")
        self.__telepon = telepon

    def get_alamat(self):
        return self.__alamat

    def set_alamat(self, alamat):
        self.__alamat = str(alamat or "").strip()
