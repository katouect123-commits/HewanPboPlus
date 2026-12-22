"""Paket layanan, kandang, dan tarif dasar."""

import tkinter as tk
from tkinter import messagebox, ttk

from models.hewan import JENIS_HEWAN, KELAS_HEWAN
from services.format import format_rupiah
from services.repositori import KandangRepo, LayananRepo, PengaturanService
from ui.komponen import Field, Halaman, Kolom, PanelCrud, aman


class LayananView(Halaman):
    judul = "Layanan & kandang"
    deskripsi = "Paket grooming, daftar kandang, dan tarif penginapan."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.layanan, self.kandang, self.pengaturan = LayananRepo(), KandangRepo(), PengaturanService()
        self.buat_header()
        tulis = app.sesi.bisa("ubah_master")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True)

        self.panel_layanan = PanelCrud(
            self.tabs, "Paket layanan", "paket layanan",
            [Field("nama", "Nama", lebar=22), Field("kategori", "Kategori", lebar=16),
             Field("harga", "Harga (Rp)", lebar=14), Field("deskripsi", "Deskripsi", lebar=30)],
            [Kolom("nama", "Nama", 180), Kolom("kategori", "Kategori", 120),
             Kolom("harga", "Harga", 120, format_rupiah, "e"), Kolom("deskripsi", "Deskripsi", 320)],
            self.layanan.daftar, self.layanan.tambah, self.layanan.ubah, self.layanan.hapus,
            bisa_tulis=tulis)
        self.panel_kandang = PanelCrud(
            self.tabs, "Kandang", "kandang",
            [Field("nomor", "Nomor", lebar=14), Field("jenis_hewan", "Jenis hewan", "pilihan", JENIS_HEWAN, 14),
             Field("status", "Status", "pilihan", ("Kosong", "Terisi"), 12)],
            [Kolom("nomor", "Nomor", 120), Kolom("jenis_hewan", "Jenis hewan", 160), Kolom("status", "Status", 120)],
            self.kandang.daftar, self.kandang.tambah, self.kandang.ubah, self.kandang.hapus,
            bisa_tulis=tulis, per_baris=3)
        self.tabs.add(self.panel_layanan, text="Paket layanan")
        self.tabs.add(self.panel_kandang, text="Kandang")
        self._buat_tab_tarif(app.sesi.bisa("atur_tarif"))
        self.tabs.bind("<<NotebookTabChanged>>", lambda _e: self.refresh())

    def _buat_tab_tarif(self, bisa_atur):
        tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(tab, text="Tarif penginapan")
        ttk.Label(tab, text="Tarif dasar per hari (Rp)").pack(anchor="w")
        baris = ttk.Frame(tab)
        baris.pack(anchor="w", pady=(2, 14))
        self.tarif_var = tk.StringVar()
        entry = ttk.Entry(baris, textvariable=self.tarif_var, width=18)
        entry.pack(side="left")
        tombol = ttk.Button(baris, text="Simpan tarif", style="Aksen.TButton", command=self._simpan_tarif)
        tombol.pack(side="left", padx=8)
        if not bisa_atur:
            entry.state(["disabled"])
            tombol.state(["disabled"])
            ttk.Label(tab, text="Tarif hanya bisa diubah oleh Admin.", style="Redup.TLabel").pack(anchor="w")
        ttk.Label(tab, text="Aturan tarif per jenis hewan", style="Bagian.TLabel").pack(anchor="w", pady=(10, 4))
        self.aturan = ttk.Label(tab, text="", justify="left")
        self.aturan.pack(anchor="w")

    def _tampilkan_tarif(self):
        harga = self.pengaturan.harga_dasar()
        self.tarif_var.set(str(harga))
        self.aturan.configure(text="\n".join(
            "{}: {}".format(jenis, KELAS_HEWAN[jenis].aturan_tarif(harga)) for jenis in JENIS_HEWAN))

    def _simpan_tarif(self):
        ok, harga = aman(self.pengaturan.atur_harga_dasar, self.tarif_var.get())
        if ok:
            messagebox.showinfo("Tarif disimpan", "Tarif dasar sekarang {} per hari.".format(format_rupiah(harga)))
        self._tampilkan_tarif()

    def refresh(self, **opsi):
        self.panel_layanan.muat()
        self.panel_kandang.muat()
        self._tampilkan_tarif()
