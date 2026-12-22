"""Beranda: papan kandang. Satu tatapan menunjukkan kandang kosong, terisi, dan terlambat."""

import tkinter as tk
from tkinter import ttk

from services.format import format_rupiah, format_tanggal
from services.transaksi_service import TransaksiService
from ui.hias import Kartu, Spanduk
from ui.komponen import FrameGulir, Halaman, aman
from ui.tema import JARAK, WARNA, huruf

LEBAR_KARTU_MIN = 210  # jumlah kolom papan mengikuti lebar jendela
KOLOM_MAKS = 6
JARAK_KARTU = 12


class BerandaView(Halaman):
    judul = "Beranda"
    deskripsi = "Klik kandang kosong untuk check-in, atau kandang terisi untuk check-out."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.servis = TransaksiService()
        self._kartu, self._kolom = [], 0
        self.spanduk = Spanduk(self, WARNA["embun"], tombol=("Check-in baru", lambda: self.app.navigasi("checkin")))
        self.spanduk.pack(fill="x", pady=(0, JARAK))
        ttk.Label(self, text="Papan kandang", style="Judul.TLabel", font=huruf(16, "bold", tampil=True)).pack(anchor="w")
        ttk.Label(self, text=self.deskripsi, style="Redup.TLabel").pack(anchor="w", pady=(2, 10))
        self._buat_legenda()  # dipasang sebelum papan supaya tidak terpotong saat jendela pendek

        self.papan = FrameGulir(self)
        self.papan.pack(fill="both", expand=True)
        self.papan._kanvas.bind("<Configure>", self._lebar_berubah, add="+")

    def _buat_legenda(self):
        legenda = ttk.Frame(self)
        legenda.pack(side="bottom", fill="x", pady=(10, 0))
        for warna, teks in ((WARNA["daun"], "Kosong"), (WARNA["kuningan"], "Menginap"),
                            (WARNA["bata"], "Melewati tanggal keluar"), (WARNA["abu"], "Ditandai terisi manual")):
            tk.Frame(legenda, width=14, height=14, bg=warna).pack(side="left")
            ttk.Label(legenda, text=teks).pack(side="left", padx=(6, 18))

    def refresh(self, **opsi):
        ok, hasil = aman(lambda: (self.servis.ringkasan(), self.servis.papan_kandang()))
        if not ok:
            return
        ringkasan, papan = hasil
        self.spanduk.atur(
            "Ringkasan\nOperasional", self._kalimat(ringkasan),
            (("Kandang terisi", "{} / {}".format(ringkasan["kandang_terisi"], ringkasan["kandang_total"])),
             ("Pendapatan hari ini", format_rupiah(ringkasan["pendapatan_hari_ini"]))))
        for anak in self.papan.isi.winfo_children():
            anak.destroy()
        self._kartu = []
        for urutan, item in enumerate(papan):
            self._buat_tile(item, urutan)
        self._susun()

    @staticmethod
    def _kalimat(r):
        if not r["kandang_total"]:
            return "Belum ada kandang. Tambahkan di halaman Layanan & kandang."
        bagian = ["{} dari {} kandang terisi.".format(r["kandang_terisi"], r["kandang_total"])]
        if r["keluar_hari_ini"]:
            bagian.append("{} hewan dijadwalkan keluar hari ini.".format(r["keluar_hari_ini"]))
        if r["terlambat"]:
            bagian.append("{} hewan melewati tanggal keluar.".format(r["terlambat"]))
        bagian.append("Pendapatan hari ini {}.".format(format_rupiah(r["pendapatan_hari_ini"])))
        return " ".join(bagian)

    @staticmethod
    def _isi_tile(item):
        """Mengembalikan (latar, huruf, judul, keterangan) untuk satu kandang."""
        kondisi = item["kondisi"]
        if kondisi == "kosong":
            return WARNA["daun"], WARNA["kertas"], "Kosong", "Siap check-in"
        if kondisi == "manual":
            return WARNA["abu"], WARNA["tinta"], "Terisi", "Ditandai manual"
        if kondisi == "terlambat":
            return (WARNA["bata"], WARNA["kertas"], item["hewan"],
                    "Terlambat {} hari".format(item["terlambat_hari"]))
        if kondisi == "keluar_hari_ini":
            return WARNA["kuningan"], WARNA["tinta"], item["hewan"], "Keluar hari ini"
        return (WARNA["kuningan"], WARNA["tinta"], item["hewan"],
                "Keluar {}".format(format_tanggal(item["tanggal_keluar"])))

    def _buat_tile(self, item, urutan):
        latar, tulisan, judul, keterangan = self._isi_tile(item)
        bisa_klik = item["kondisi"] != "manual"
        kartu = Kartu(self.papan.isi, latar, WARNA["embun"], tulisan,
                      saat_klik=(lambda data=item: self._buka(data)) if bisa_klik else None)
        kartu.isi(item["jenis_hewan"], item["nomor"], judul, keterangan)
        self._kartu.append(kartu)

    def _lebar_berubah(self, event):
        kolom = max(2, min(KOLOM_MAKS, (event.width + JARAK_KARTU) // (LEBAR_KARTU_MIN + JARAK_KARTU)))
        if kolom != self._kolom:
            self._susun(kolom)

    def _susun(self, kolom=None):
        """Menata kartu dalam grid. Tepi luar kartu rata dengan banner; celah hanya di antara kartu."""
        self._kolom = kolom or self._kolom or 4
        isi = self.papan.isi
        for k in range(KOLOM_MAKS):
            isi.columnconfigure(k, weight=1 if k < self._kolom else 0, uniform="kartu" if k < self._kolom else "")
        for urutan, kartu in enumerate(self._kartu):
            baris, kol = divmod(urutan, self._kolom)
            kartu.grid(row=baris, column=kol, sticky="nsew",
                       padx=(0 if kol == 0 else JARAK_KARTU // 2, 0 if kol == self._kolom - 1 else JARAK_KARTU // 2),
                       pady=(0 if baris == 0 else JARAK_KARTU // 2, JARAK_KARTU // 2))

    def _buka(self, item):
        if item["kondisi"] == "kosong":
            self.app.navigasi("checkin", kandang=item)
        else:
            self.app.navigasi("checkout", transaksi_id=item["transaksi_id"])
