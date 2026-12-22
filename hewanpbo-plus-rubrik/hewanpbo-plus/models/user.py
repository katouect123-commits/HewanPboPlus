"""Model pegawai. Password tidak pernah disimpan sebagai teks biasa."""

import re

from services.keamanan import hash_password, verifikasi_password

_POLA_USERNAME = re.compile(r"^[A-Za-z0-9_.-]{3,20}$")


class User:
    ROLE = ("Admin", "Pegawai")
    PANJANG_MIN_PASSWORD = 6

    def __init__(self, nama, username, role="Pegawai", user_id=None, password_hash=""):
        self.__id = user_id
        self.__password_hash = password_hash
        self.set_nama(nama)
        self.set_username(username)
        self.set_role(role)

    @classmethod
    def dari_row(cls, row):
        return cls(row["nama"], row["username"], row["role"], row["id"], row["password"])

    def get_id(self):
        return self.__id

    def get_nama(self):
        return self.__nama

    def set_nama(self, nama):
        nama = str(nama or "").strip()
        if not nama:
            raise ValueError("Nama pegawai wajib diisi.")
        self.__nama = nama

    def get_username(self):
        return self.__username

    def set_username(self, username):
        username = str(username or "").strip()
        if not _POLA_USERNAME.match(username):
            raise ValueError("Username berisi 3 sampai 20 karakter: huruf, angka, titik, garis bawah, atau strip.")
        self.__username = username

    def get_role(self):
        return self.__role

    def set_role(self, role):
        if role not in self.ROLE:
            raise ValueError("Role harus Admin atau Pegawai.")
        self.__role = role

    def is_admin(self):
        return self.__role == "Admin"

    def set_password(self, password):
        if len(password or "") < self.PANJANG_MIN_PASSWORD:
            raise ValueError(
                "Password minimal {} karakter.".format(self.PANJANG_MIN_PASSWORD)
            )
        self.__password_hash = hash_password(password)

    def get_password_hash(self):
        return self.__password_hash

    def cocok_password(self, password):
        return verifikasi_password(password or "", self.__password_hash)
