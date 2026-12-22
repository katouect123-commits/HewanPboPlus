"""Pemilik dan hewan."""

from tkinter import ttk

from models.hewan import JENIS_HEWAN
from services.repositori import HewanRepo, PemilikRepo
from ui.komponen import Field, Halaman, Kolom, PanelCrud


class HewanView(Halaman):
    judul = "Pemilik & hewan"
    deskripsi = "Data pelanggan dan hewan yang bisa dititipkan."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.pemilik, self.hewan = PemilikRepo(), HewanRepo()
        self.buat_header()
        hapus = app.sesi.bisa("hapus_data")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True)

        self.panel_pemilik = PanelCrud(
            self.tabs, "Data pemilik", "pemilik",
            [Field("nama", "Nama", lebar=26), Field("telepon", "Telepon", lebar=20),
             Field("alamat", "Alamat", lebar=34)],
            [Kolom("nama", "Nama", 200), Kolom("telepon", "Telepon", 140), Kolom("alamat", "Alamat", 380)],
            self.pemilik.daftar, self.pemilik.tambah, self.pemilik.ubah, self.pemilik.hapus,
            bisa_hapus=hapus, per_baris=3)
        self.panel_hewan = PanelCrud(
            self.tabs, "Data hewan", "hewan",
            [Field("owner_id", "Pemilik", "pilihan_id", self._opsi_pemilik, 24),
             Field("nama", "Nama hewan", lebar=18),
             Field("jenis", "Jenis", "pilihan", JENIS_HEWAN, 14),
             Field("ras", "Ras", lebar=18),
             Field("umur", "Umur (tahun)", lebar=10),
             Field("berat_kg", "Berat (kg)", lebar=10)],
            [Kolom("nama", "Nama", 130), Kolom("jenis", "Jenis", 90), Kolom("ras", "Ras", 150),
             Kolom("umur", "Umur", 60), Kolom("berat_kg", "Berat kg", 80),
             Kolom("nama_pemilik", "Pemilik", 190), Kolom("status", "Status", 90)],
            self.hewan.daftar, self.hewan.tambah, self.hewan.ubah, self.hewan.hapus,
            bisa_hapus=hapus, per_baris=3,
            tag_baris=lambda b: ("terlambat",) if b.get("status") == "Menginap" else ())
        self.tabs.add(self.panel_pemilik, text="Pemilik")
        self.tabs.add(self.panel_hewan, text="Hewan")
        self.tabs.bind("<<NotebookTabChanged>>", lambda _e: self.refresh())

    def _opsi_pemilik(self):
        return [(p["id"], "{}, {}".format(p["nama"], p["telepon"])) for p in self.pemilik.daftar()]

    def refresh(self, **opsi):
        self.panel_pemilik.muat()
        self.panel_hewan.muat()
