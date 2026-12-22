"""Model transaksi penitipan dengan aturan tanggal dan tarif."""

from datetime import date


class Transaksi:
    """Data transaksi yang hanya bisa dibaca dari luar (properti read-only).

    Aturan status layanan (Anggota 5): Menunggu -> Dikerjakan -> Selesai, hanya boleh maju.
    """

    STATUS_LAYANAN = ("Menunggu", "Dikerjakan", "Selesai")
    TANPA_LAYANAN = "Tidak Ada"

    def __init__(self, transaksi_id, pet_id, cage_id, tanggal_masuk, tanggal_keluar,
                 lama_hari, biaya_menginap, biaya_layanan, status, status_layanan,
                 catatan="", jumlah_layanan=0, nama_hewan="", jenis_hewan="",
                 nama_pemilik="", nomor_kandang="", owner_id=None):
        self.__id = transaksi_id
        self.__pet_id = pet_id
        self.__cage_id = cage_id
        self.__tanggal_masuk = tanggal_masuk
        self.__tanggal_keluar = tanggal_keluar
        self.__lama_hari = int(lama_hari)
        self.__biaya_menginap = int(biaya_menginap)
        self.__biaya_layanan = int(biaya_layanan)
        self.__status = status
        self.__status_layanan = status_layanan
        self.__catatan = catatan or ""
        self.__jumlah_layanan = int(jumlah_layanan)
        self.__nama_hewan = nama_hewan
        self.__jenis_hewan = jenis_hewan
        self.__nama_pemilik = nama_pemilik
        self.__nomor_kandang = nomor_kandang
        self.__owner_id = owner_id

    @classmethod
    def dari_row(cls, row):
        return cls(
            row["id"], row["pet_id"], row["cage_id"],
            date.fromisoformat(row["tanggal_masuk"]), date.fromisoformat(row["tanggal_keluar"]),
            row["lama_hari"], row["biaya_menginap"], row["biaya_layanan"],
            row["status"], row["status_layanan"], row.get("catatan", ""),
            row.get("jumlah_layanan", 0), row.get("nama_hewan", ""), row.get("jenis_hewan", ""),
            row.get("nama_pemilik", ""), row.get("nomor_kandang", ""), row.get("owner_id"),
        )

    id = property(lambda self: self.__id)
    pet_id = property(lambda self: self.__pet_id)
    cage_id = property(lambda self: self.__cage_id)
    tanggal_masuk = property(lambda self: self.__tanggal_masuk)
    tanggal_keluar = property(lambda self: self.__tanggal_keluar)
    lama_hari = property(lambda self: self.__lama_hari)
    biaya_menginap = property(lambda self: self.__biaya_menginap)
    biaya_layanan = property(lambda self: self.__biaya_layanan)
    status = property(lambda self: self.__status)
    status_layanan = property(lambda self: self.__status_layanan)
    catatan = property(lambda self: self.__catatan)
    jumlah_layanan = property(lambda self: self.__jumlah_layanan)
    nama_hewan = property(lambda self: self.__nama_hewan)
    jenis_hewan = property(lambda self: self.__jenis_hewan)
    nama_pemilik = property(lambda self: self.__nama_pemilik)
    nomor_kandang = property(lambda self: self.__nomor_kandang)
    owner_id = property(lambda self: self.__owner_id)

    @property
    def total_biaya(self):
        return self.__biaya_menginap + self.__biaya_layanan

    @property
    def tarif_per_hari(self):
        """Tarif harian yang berlaku saat check-in. Biaya menginap selalu kelipatan tarif ini."""
        return self.__biaya_menginap // self.__lama_hari

    def hari_terlambat(self, hari_ini):
        if self.__status != "Menginap":
            return 0
        return max(0, (hari_ini - self.__tanggal_keluar).days)

    def kondisi(self, hari_ini):
        """Salah satu dari 'terlambat', 'keluar_hari_ini', atau 'menginap'."""
        if self.hari_terlambat(hari_ini):
            return "terlambat"
        if self.__tanggal_keluar == hari_ini:
            return "keluar_hari_ini"
        return "menginap"

    def cek_status_layanan_baru(self, status_baru):
        """Memastikan status layanan hanya bergerak maju: Menunggu -> Dikerjakan -> Selesai."""
        if status_baru not in self.STATUS_LAYANAN:
            raise ValueError("Status layanan harus Menunggu, Dikerjakan, atau Selesai.")
        if self.__status_layanan in self.STATUS_LAYANAN:
            sekarang = self.STATUS_LAYANAN.index(self.__status_layanan)
            if self.STATUS_LAYANAN.index(status_baru) < sekarang:
                raise ValueError("Status layanan tidak bisa mundur dari {} ke {}.".format(
                    self.__status_layanan, status_baru))
        return status_baru

    @staticmethod
    def hitung_kembalian(total_tagihan, jumlah_bayar):
        """Kembalian pembayaran. Pembayaran kurang dari tagihan ditolak."""
        if jumlah_bayar < total_tagihan:
            raise ValueError("Pembayaran kurang dari total tagihan.")
        return jumlah_bayar - total_tagihan

    def layanan_belum_selesai(self):
        return self.__jumlah_layanan > 0 and self.__status_layanan != "Selesai"
