"""Sesi login dan hak akses berdasarkan role."""


class Sesi:
    IZIN = {
        "Admin": frozenset({"kelola_pegawai", "ubah_master", "hapus_data", "atur_tarif"}),
        "Pegawai": frozenset(),
    }

    def __init__(self, user):
        self.__user = user

    @property
    def user(self):
        return self.__user

    def bisa(self, izin):
        return izin in self.IZIN.get(self.__user.get_role(), frozenset())
