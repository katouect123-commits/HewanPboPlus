"""Model paket layanan."""


class Layanan:
    def __init__(self, nama, kategori, harga, deskripsi="", layanan_id=None):
        self.__id = layanan_id
        self.set_nama(nama)
        self.set_kategori(kategori)
        self.set_harga(harga)
        self.set_deskripsi(deskripsi)

    def get_id(self):
        return self.__id

    def get_nama(self):
        return self.__nama

    def set_nama(self, nama):
        nama = str(nama or "").strip()
        if not nama:
            raise ValueError("Nama paket layanan wajib diisi.")
        self.__nama = nama

    def get_kategori(self):
        return self.__kategori

    def set_kategori(self, kategori):
        kategori = str(kategori or "").strip()
        if not kategori:
            raise ValueError("Kategori layanan wajib diisi.")
        self.__kategori = kategori

    def get_harga(self):
        return self.__harga

    def set_harga(self, harga):
        try:
            harga = int(harga)
        except (TypeError, ValueError) as error:
            raise ValueError("Harga harus berupa angka nol atau lebih.") from error
        if harga < 0:
            raise ValueError("Harga harus berupa angka nol atau lebih.")
        self.__harga = harga

    def get_deskripsi(self):
        return self.__deskripsi

    def set_deskripsi(self, deskripsi):
        self.__deskripsi = str(deskripsi or "").strip()
