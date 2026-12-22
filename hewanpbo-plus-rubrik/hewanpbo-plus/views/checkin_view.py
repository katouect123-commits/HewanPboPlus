"""Check-in: pilih hewan, kandang, lama menginap, dan layanan. Biaya dihitung langsung."""

import tkinter as tk
from datetime import timedelta
from tkinter import messagebox, ttk

from services.errors import AplikasiError, ValidasiError
from services.format import format_rupiah, format_tanggal, parse_tanggal
from services.transaksi_service import LAMA_MAKS, TransaksiService
from ui.komponen import Halaman, Kolom, RincianBiaya, aman, buat_tabel, isi_tabel
from ui.tema import JARAK


class CheckinView(Halaman):
    judul = "Check-in"
    deskripsi = "Catat hewan yang masuk, pilih kandang, dan lihat biaya sebelum menyimpan."

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.servis = TransaksiService()
        self.pet_map, self.kandang_semua, self.layanan = {}, [], []
        self.pet_semua, self.kandang_map = [], {}
        self._filter_jenis = None
        self.buat_header()

        atas = ttk.Frame(self)
        atas.pack(fill="x")
        atas.columnconfigure(0, weight=5)
        atas.columnconfigure(1, weight=3)
        self._buat_form(atas)
        self._buat_estimasi(atas)
        self._buat_daftar()

        self.masuk_var.trace_add("write", lambda *_: self._hitung())
        self.lama_var.trace_add("write", lambda *_: self._hitung())

    # --- susunan ----------------------------------------------------------------

    def _buat_form(self, induk):
        form = ttk.LabelFrame(induk, text="Data check-in", padding=14)
        form.grid(row=0, column=0, sticky="nsew", padx=(0, JARAK))
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        self.petunjuk = ttk.Label(form, text="", style="Redup.TLabel", justify="left")
        self.petunjuk.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.petunjuk.grid_remove()  # baris ini hanya muncul bila ada petunjuk dari beranda
        form.bind("<Configure>", lambda e: self.petunjuk.configure(wraplength=max(200, e.width - 40)))

        ttk.Label(form, text="Hewan").grid(row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 3))
        self.pet_combo = ttk.Combobox(form, state="readonly")
        self.pet_combo.grid(row=2, column=0, sticky="ew", padx=(0, 12))
        ttk.Label(form, text="Kandang kosong").grid(row=1, column=1, sticky="w", pady=(0, 3))
        self.kandang_combo = ttk.Combobox(form, state="readonly")
        self.kandang_combo.grid(row=2, column=1, sticky="ew")
        self.pet_combo.bind("<<ComboboxSelected>>", lambda _e: self._pet_berubah())

        hari_ini = self.servis.hari_ini()
        self.masuk_var = tk.StringVar(value=hari_ini.isoformat())
        self.lama_var = tk.StringVar(value="1")
        ttk.Label(form, text="Tanggal masuk (YYYY-MM-DD)").grid(row=3, column=0, sticky="w", padx=(0, 12), pady=(12, 3))
        ttk.Entry(form, textvariable=self.masuk_var).grid(row=4, column=0, sticky="ew", padx=(0, 12))
        ttk.Label(form, text="Lama menginap (hari)").grid(row=3, column=1, sticky="w", pady=(12, 3))
        lama = ttk.Frame(form)
        lama.grid(row=4, column=1, sticky="ew")
        ttk.Spinbox(lama, from_=1, to=LAMA_MAKS, width=6, textvariable=self.lama_var,
                    command=self._hitung).pack(side="left")
        self.keluar_label = ttk.Label(lama, text="", style="Redup.TLabel")
        self.keluar_label.pack(side="left", padx=(10, 0))

        ttk.Label(form, text="Layanan tambahan (boleh pilih lebih dari satu)").grid(
            row=5, column=0, columnspan=2, sticky="w", pady=(12, 3))
        daftar = ttk.Frame(form)
        daftar.grid(row=6, column=0, columnspan=2, sticky="ew")
        daftar.columnconfigure(0, weight=1)
        self.layanan_list = tk.Listbox(daftar, selectmode="multiple", height=4, exportselection=False,
                                       activestyle="none", relief="flat", highlightthickness=1)
        gulir = ttk.Scrollbar(daftar, orient="vertical", command=self.layanan_list.yview)
        self.layanan_list.configure(yscrollcommand=gulir.set)
        self.layanan_list.grid(row=0, column=0, sticky="ew")
        gulir.grid(row=0, column=1, sticky="ns")
        self.layanan_list.bind("<<ListboxSelect>>", lambda _e: self._hitung())

        ttk.Label(form, text="Catatan untuk petugas (opsional)").grid(
            row=7, column=0, columnspan=2, sticky="w", pady=(12, 3))
        self.catatan_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.catatan_var).grid(row=8, column=0, columnspan=2, sticky="ew")

    def _buat_estimasi(self, induk):
        panel = ttk.LabelFrame(induk, text="Estimasi biaya", padding=14)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        self.rincian = RincianBiaya(panel)
        self.rincian.grid(row=0, column=0, sticky="new")
        panel.rowconfigure(0, weight=1)
        ttk.Button(panel, text="Proses check-in", style="Aksen.TButton",
                   command=self._proses).grid(row=1, column=0, sticky="ew", pady=(14, 0))

    def _buat_daftar(self):
        frame = ttk.LabelFrame(self, text="Sedang menginap", padding=10)
        frame.pack(fill="both", expand=True, pady=(JARAK, 0))
        self._kolom = [
            Kolom("nama_hewan", "Hewan", 130), Kolom("nama_pemilik", "Pemilik", 160),
            Kolom("nomor_kandang", "Kandang", 80), Kolom("tanggal_masuk", "Masuk", 125, format_tanggal),
            Kolom("tanggal_keluar", "Keluar", 125, format_tanggal), Kolom("lama_hari", "Hari", 60, rata="center"),
            Kolom("total", "Total", 120, format_rupiah, "e"),
        ]
        wadah, self.tabel = buat_tabel(frame, self._kolom, tinggi=5)
        wadah.pack(fill="both", expand=True)

    # --- data -------------------------------------------------------------------

    def refresh(self, kandang=None, **opsi):
        self._filter_jenis = kandang["jenis_hewan"] if kandang else None
        ok, hasil = aman(self.servis.pilihan_checkin)
        if not ok:
            return
        self.pet_semua, self.kandang_semua, self.layanan = hasil
        self.petunjuk.configure(
            text=("Kandang {} dipilih dari beranda. Hanya hewan jenis {} yang tampil."
                  .format(kandang["nomor"], kandang["jenis_hewan"]) if kandang else ""))
        if kandang:
            self.petunjuk.grid()
        else:
            self.petunjuk.grid_remove()
        self._isi_pet()
        self._isi_kandang(pilih_id=kandang["id"] if kandang else None)
        self.layanan_list.delete(0, "end")
        for l in self.layanan:
            self.layanan_list.insert("end", "{}  ({})".format(l["nama"], format_rupiah(l["harga"])))
        self._muat_aktif()
        self._hitung()

    def _isi_pet(self):
        sebelumnya = self.pet_combo.get()
        pets = [p for p in self.pet_semua
                if not self._filter_jenis or p["jenis"] == self._filter_jenis]
        self.pet_map = {"{}, {} ({})".format(p["nama"], p["jenis"], p["pemilik"]): p for p in pets}
        label = list(self.pet_map)
        self.pet_combo["values"] = label
        self.pet_combo.set(sebelumnya if sebelumnya in self.pet_map else (label[0] if label else ""))

    def _isi_kandang(self, pilih_id=None):
        sebelumnya = self.kandang_combo.get()
        pet = self.pet_map.get(self.pet_combo.get())
        jenis = pet["jenis"] if pet else self._filter_jenis
        kandang = [k for k in self.kandang_semua if not jenis or k["jenis_hewan"] == jenis]
        self.kandang_map = {"{} ({})".format(k["nomor"], k["jenis_hewan"]): k for k in kandang}
        label = list(self.kandang_map)
        self.kandang_combo["values"] = label
        if pilih_id is not None:
            dipilih = next((l for l, k in self.kandang_map.items() if k["id"] == pilih_id), "")
        else:
            dipilih = sebelumnya if sebelumnya in self.kandang_map else (label[0] if label else "")
        self.kandang_combo.set(dipilih)

    def _muat_aktif(self):
        ok, aktif = aman(self.servis.daftar_aktif)
        baris = []
        for t in (aktif if ok else []):
            baris.append({"id": t.id, "nama_hewan": t.nama_hewan, "nama_pemilik": t.nama_pemilik,
                          "nomor_kandang": t.nomor_kandang, "tanggal_masuk": t.tanggal_masuk,
                          "tanggal_keluar": t.tanggal_keluar, "lama_hari": t.lama_hari,
                          "total": t.total_biaya})
        isi_tabel(self.tabel, baris, self._kolom)

    # --- interaksi --------------------------------------------------------------

    def _pet_berubah(self):
        self._isi_kandang()
        self._hitung()

    def _layanan_terpilih(self):
        return [self.layanan[i] for i in self.layanan_list.curselection()]

    def _baca_tanggal_dan_lama(self):
        masuk = parse_tanggal(self.masuk_var.get(), "Tanggal masuk")
        try:
            lama = int(self.lama_var.get())
        except ValueError as error:
            raise ValidasiError("Lama menginap harus berupa bilangan bulat.") from error
        return masuk, lama

    def _hitung(self):
        try:
            masuk, lama = self._baca_tanggal_dan_lama()
        except ValidasiError as error:
            self.keluar_label.configure(text="")
            self.rincian.kosongkan(str(error))
            return
        if 1 <= lama <= LAMA_MAKS:
            self.keluar_label.configure(text="Keluar {}".format(format_tanggal(masuk + timedelta(days=lama))))
        pet = self.pet_map.get(self.pet_combo.get())
        if not pet:
            self.rincian.kosongkan("Pilih hewan untuk melihat estimasi biaya.")
            return
        try:
            r = self.servis.estimasi(pet, lama, self._layanan_terpilih())
        except AplikasiError as error:
            self.rincian.kosongkan(str(error))
            return
        baris = [("Menginap {} hari x {}".format(r.lama_hari, format_rupiah(r.tarif_per_hari)),
                  format_rupiah(r.biaya_menginap)),
                 (r.aturan_tarif, "", "redup")]
        baris += [(nama, format_rupiah(harga)) for nama, harga in r.layanan]
        self.rincian.tampilkan(baris, format_rupiah(r.total))

    def _proses(self):
        pet = self.pet_map.get(self.pet_combo.get())
        kandang = self.kandang_map.get(self.kandang_combo.get())
        if not pet or not kandang:
            messagebox.showwarning("Validasi", "Pilih hewan dan kandang kosong terlebih dahulu.")
            return
        try:
            masuk, lama = self._baca_tanggal_dan_lama()
        except ValidasiError as error:
            messagebox.showwarning(error.judul, str(error))
            return
        ids = [l["id"] for l in self._layanan_terpilih()]
        ok, transaksi_id = aman(self.servis.checkin, pet["id"], kandang["id"], masuk, lama, ids,
                                self.catatan_var.get())
        if not ok:
            self.refresh()
            return
        t, item = self.servis.ambil(transaksi_id)
        messagebox.showinfo(
            "Check-in berhasil",
            "{} masuk ke kandang {}.\nKeluar {} ({} hari).\nTotal {}.".format(
                t.nama_hewan, t.nomor_kandang, format_tanggal(t.tanggal_keluar),
                t.lama_hari, format_rupiah(t.total_biaya)),
        )
        self.catatan_var.set("")
        self.refresh()
