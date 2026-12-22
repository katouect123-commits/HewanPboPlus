"""Model hewan: abstraksi, inheritance, dan polymorphism untuk tarif penginapan."""

from abc import ABC, abstractmethod

from services.format import format_rupiah


class HewanPeliharaan(ABC):
    """ABSTRACTION: kelas induk abstrak, tidak bisa dibuat objeknya langsung.

    ENCAPSULATION: atribut privat (self.__nama, dst.) hanya diakses lewat getter/setter.
    """

    def __init__(self, nama, jenis, ras, umur, berat_kg):
        self.__jenis = jenis
        self.set_nama(nama)
        self.set_ras(ras)
        self.set_umur(umur)
        self.set_berat_kg(berat_kg)

    def get_nama(self):
        return self.__nama

    def set_nama(self, nama):
        nama = str(nama or "").strip()
        if not nama:
            raise ValueError("Nama hewan wajib diisi.")
        self.__nama = nama

    def get_jenis(self):
        return self.__jenis

    def get_ras(self):
        return self.__ras

    def set_ras(self, ras):
        ras = str(ras or "").strip()
        if not ras:
            raise ValueError("Ras hewan wajib diisi.")
        self.__ras = ras

    def get_umur(self):
        return self.__umur

    def set_umur(self, umur):
        try:
            umur = int(str(umur).strip())
        except ValueError as error:
            raise ValueError("Umur harus berupa bilangan bulat.") from error
        if umur < 0:
            raise ValueError("Umur tidak boleh negatif.")
        self.__umur = umur

    def get_berat_kg(self):
        return self.__berat_kg

    def set_berat_kg(self, berat_kg):
        try:
            berat = float(str(berat_kg).strip().replace(",", "."))
        except ValueError as error:
            raise ValueError("Berat harus berupa angka lebih dari 0.") from error
        if berat <= 0:
            raise ValueError("Berat harus berupa angka lebih dari 0.")
        self.__berat_kg = berat

    @abstractmethod
    def hitung_biaya(self, harga_dasar, lama_hari):
        """POLYMORPHISM: setiap jenis hewan WAJIB menulis rumus biayanya sendiri.

        harga_dasar : tarif dasar penginapan per hari (Rp), diatur Admin.
        lama_hari   : jumlah hari menginap.
        """

    def tarif_per_hari(self, harga_dasar):
        """Tarif satu hari = hitung_biaya untuk 1 hari (dipakai untuk denda terlambat & perpanjangan)."""
        return self.hitung_biaya(harga_dasar, 1)

    @classmethod
    @abstractmethod
    def aturan_tarif(cls, harga_dasar):
        """Kalimat singkat yang menjelaskan aturan tarif jenis ini."""


class Kucing(HewanPeliharaan):
    def __init__(self, nama, ras, umur, berat_kg):
        super().__init__(nama, "Kucing", ras, umur, berat_kg)

    def hitung_biaya(self, harga_dasar, lama_hari):
        # Kucing: tarif standar dikalikan lama hari.
        return int(harga_dasar * lama_hari)

    @classmethod
    def aturan_tarif(cls, harga_dasar):
        return "{} per hari, sama dengan tarif dasar.".format(format_rupiah(harga_dasar))


class Anjing(HewanPeliharaan):
    BATAS_BERAT_KG = 10
    TAMBAHAN = 25000

    def __init__(self, nama, ras, umur, berat_kg):
        super().__init__(nama, "Anjing", ras, umur, berat_kg)

    def hitung_biaya(self, harga_dasar, lama_hari):
        # Anjing: berat > 10 kg kena biaya perawatan tambahan Rp 25.000/hari.
        if self.get_berat_kg() > self.BATAS_BERAT_KG:
            return int((harga_dasar + self.TAMBAHAN) * lama_hari)
        return int(harga_dasar * lama_hari)

    @classmethod
    def aturan_tarif(cls, harga_dasar):
        return "{} per hari, ditambah {} bila berat di atas {} kg.".format(
            format_rupiah(harga_dasar), format_rupiah(cls.TAMBAHAN), cls.BATAS_BERAT_KG
        )


class Kelinci(HewanPeliharaan):
    POTONGAN = 5000

    def __init__(self, nama, ras, umur, berat_kg):
        super().__init__(nama, "Kelinci", ras, umur, berat_kg)

    def hitung_biaya(self, harga_dasar, lama_hari):
        # Kelinci: potongan ukuran kecil Rp 5.000/hari (tarif tidak pernah di bawah 0).
        return int(max(0, harga_dasar - self.POTONGAN) * lama_hari)

    @classmethod
    def aturan_tarif(cls, harga_dasar):
        return "{} per hari, tarif dasar dikurangi {}.".format(
            format_rupiah(max(0, harga_dasar - cls.POTONGAN)), format_rupiah(cls.POTONGAN)
        )


KELAS_HEWAN = {"Kucing": Kucing, "Anjing": Anjing, "Kelinci": Kelinci}
JENIS_HEWAN = tuple(KELAS_HEWAN)


def buat_model_hewan(nama, jenis, ras, umur, berat_kg):
    """Membuat objek hewan dari data yang tersimpan di database."""
    if jenis not in KELAS_HEWAN:
        raise ValueError("Jenis hewan harus {}.".format(", ".join(JENIS_HEWAN)))
    return KELAS_HEWAN[jenis](nama, ras, umur, berat_kg)
