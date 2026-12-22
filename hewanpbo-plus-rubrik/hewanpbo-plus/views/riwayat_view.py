"""Riwayat transaksi dengan filter, ringkasan pendapatan, ekspor CSV, dan struk."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from services.errors import ValidasiError
from services.format import format_rupiah, format_tanggal, parse_tanggal
from services.struk import buat_struk
from services.transaksi_service import TransaksiService
from ui.komponen import Halaman, Kolom, aman, buat_tabel, isi_tabel
from ui.tema import JARAK
from views.struk_view import StrukView


class RiwayatView(Halaman):
    judul = "Riwayat"
    deskripsi = "Semua transaksi. Klik dua kali baris yang selesai untuk membuka struknya."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.servis = TransaksiService()
        self._baris = []
        aksi = self.buat_header()
        ttk.Button(aksi, text="Ekspor CSV", command=self._ekspor).pack()

        filter_ = ttk.LabelFrame(self, text="Filter", padding=10)
        filter_.pack(fill="x")
        self.status_var = tk.StringVar(value="Semua")
        self.dari_var, self.sampai_var, self.kata_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        isian = (("Status", ttk.Combobox(filter_, textvariable=self.status_var, state="readonly", width=12,
                                         values=("Semua", "Menginap", "Selesai"))),
                 ("Masuk dari (YYYY-MM-DD)", ttk.Entry(filter_, textvariable=self.dari_var, width=16)),
                 ("Sampai", ttk.Entry(filter_, textvariable=self.sampai_var, width=16)),
                 ("Hewan, pemilik, atau kandang", ttk.Entry(filter_, textvariable=self.kata_var, width=26)))
        ukur = tkfont.nametofont("TkDefaultFont")
        for kolom, bobot in enumerate((0, 1, 1, 2)):
            filter_.columnconfigure(kolom, weight=bobot, minsize=ukur.measure(isian[kolom][0]) + 24)
        for kolom, (label, widget) in enumerate(isian):
            ttk.Label(filter_, text=label).grid(row=0, column=kolom, sticky="w", padx=6)
            widget.grid(row=1, column=kolom, sticky="ew", padx=6, pady=(3, 0))
            if isinstance(widget, ttk.Entry):
                widget.bind("<Return>", lambda _e: self.refresh())
        ttk.Button(filter_, text="Terapkan", style="Aksen.TButton", command=self.refresh).grid(
            row=1, column=len(isian), padx=(10, 6), pady=(3, 0))

        self._kolom = [
            Kolom("nama_hewan", "Hewan", 120), Kolom("nama_pemilik", "Pemilik", 150),
            Kolom("nomor_kandang", "Kandang", 75), Kolom("tanggal_masuk", "Masuk", 125, format_tanggal),
            Kolom("tanggal_keluar", "Keluar", 125, format_tanggal), Kolom("lama_hari", "Hari", 55, rata="center"),
            Kolom("total_biaya", "Total", 110, format_rupiah, "e"), Kolom("status", "Status", 90, rata="center"),
        ]
        wadah, self.tabel = buat_tabel(self, self._kolom, tinggi=12)
        wadah.pack(fill="both", expand=True, pady=(JARAK, 0))
        self.tabel.bind("<Double-1>", lambda _e: self._buka_struk())
        self.ringkasan = ttk.Label(self, text="", style="Bagian.TLabel")
        self.ringkasan.pack(anchor="w", pady=(10, 0))

    def _baca_filter(self):
        dari = parse_tanggal(self.dari_var.get(), "Tanggal awal") if self.dari_var.get().strip() else None
        sampai = parse_tanggal(self.sampai_var.get(), "Tanggal akhir") if self.sampai_var.get().strip() else None
        if dari and sampai and dari > sampai:
            raise ValidasiError("Tanggal awal tidak boleh setelah tanggal akhir.")
        return dari, sampai

    def refresh(self, **opsi):
        def muat():
            dari, sampai = self._baca_filter()
            return self.servis.riwayat(self.status_var.get(), dari, sampai, self.kata_var.get())
        ok, hasil = aman(muat)
        if not ok:
            return
        self._baris, total = hasil
        isi_tabel(self.tabel, self._baris, self._kolom,
                  lambda b: ("selesai",) if b["status"] == "Selesai" else ())
        self.ringkasan.configure(text="{} transaksi. Pendapatan dari transaksi selesai: {}.".format(
            len(self._baris), format_rupiah(total)))

    def _buka_struk(self):
        terpilih = self.tabel.selection()
        if not terpilih:
            return
        ok, detail = aman(self.servis.kelompok_struk, int(terpilih[0]))
        if not ok:
            return
        if detail[0]["status"] != "Selesai":
            messagebox.showinfo("Belum selesai", "Struk tersedia setelah transaksi di-check-out.")
            return
        StrukView(self.winfo_toplevel(), buat_struk(detail), "struk-{}.txt".format(detail[0]["id"]))

    def _ekspor(self):
        if not self._baris:
            messagebox.showinfo("Tidak ada data", "Terapkan filter yang menghasilkan data terlebih dahulu.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="riwayat-pethotel.csv",
            filetypes=[("CSV", "*.csv"), ("Semua file", "*.*")])
        if not path:
            return
        try:
            jumlah = self.servis.ekspor_csv(self._baris, path)
        except OSError as error:
            messagebox.showerror("Gagal menyimpan", str(error))
            return
        messagebox.showinfo("Ekspor selesai", "{} transaksi disimpan di:\n{}".format(jumlah, path))
