"""Check-out: tagihan, keterlambatan, perpanjangan, status layanan, pembayaran, dan struk."""

import tkinter as tk
from tkinter import messagebox, ttk

from services.errors import ValidasiError
from services.format import format_rupiah, format_tanggal, parse_rupiah
from services.struk import buat_struk
from services.transaksi_service import PERPANJANG_MAKS, STATUS_LAYANAN, TransaksiService
from ui.komponen import Halaman, Kolom, RincianBiaya, aman, buat_tabel, isi_tabel
from ui.tema import JARAK, huruf
from views.struk_view import StrukView


def _rapat(teks):
    """Spasi tak terputus di dalam tanggal, supaya '22 Nov 2026' tidak pecah di akhir baris."""
    return teks.replace(" ", "\u00a0")


class CheckoutView(Halaman):
    judul = "Check-out"
    deskripsi = ("Pilih transaksi, periksa tagihan, lalu terima pembayaran. Centang kotak di samping nama "
                 "hewan untuk membayar beberapa hewan dalam satu struk.")

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.servis = TransaksiService()
        self._saat_ini = None  # daftar (Transaksi, layanan) yang sedang dibayar bersama
        self._total = None
        aksi = self.buat_header()
        # Rekap kasir (Anggota 5): total pendapatan dari semua transaksi yang sudah check-out.
        self.rekap_label = ttk.Label(aksi, text="", justify="right", font=huruf(10, "bold"))
        self.rekap_label.pack(anchor="e")

        self._kolom = [
            Kolom("hewan", "Hewan", 150), Kolom("pemilik", "Pemilik", 150), Kolom("kandang", "Kandang", 75),
            Kolom("masuk", "Masuk", 125, format_tanggal), Kolom("keluar", "Keluar", 125, format_tanggal),
            Kolom("hari", "Hari", 55, rata="center"), Kolom("layanan", "Layanan", 130),
            Kolom("total", "Total", 110, format_rupiah, "e"),
        ]
        self._buat_detail()  # dipasang lebih dulu di bawah, supaya tagihan tidak terpotong saat jendela pendek
        wadah, self.tabel = buat_tabel(self, self._kolom, tinggi=4, pilih="extended")
        wadah.pack(side="top", fill="both", expand=True)
        self.tabel.bind("<<TreeviewSelect>>", self._pilih)
        self.tabel.bind("<Button-1>", self._klik)

    def _buat_detail(self):
        detail = ttk.LabelFrame(self, text="Tagihan", padding=14)
        detail.pack(side="bottom", fill="x", pady=(JARAK, 0))
        self._detail = detail

        self.kiri = kiri = ttk.Frame(detail)
        self.info = ttk.Label(kiri, text="", justify="left")
        self.info.pack(anchor="w", pady=(0, 8))
        self.rincian = RincianBiaya(kiri)
        self.rincian.pack(fill="x")
        self.rincian.kosongkan("Pilih transaksi di tabel.")
        kiri.bind("<Configure>", lambda e: self.info.configure(wraplength=max(160, e.width - 4)))

        self.blok_status = status = ttk.Frame(detail)
        self.status_var = tk.StringVar()
        ttk.Label(status, text="Status layanan").pack(anchor="w")
        self.status_combo = ttk.Combobox(status, textvariable=self.status_var, values=STATUS_LAYANAN,
                                         state="readonly")
        self.status_combo.pack(fill="x", pady=(3, 8))
        ttk.Button(status, text="Simpan status", command=self._simpan_status).pack(anchor="w")

        self.blok_perpanjang = tengah = ttk.Frame(detail)
        ttk.Separator(tengah).pack(fill="x", pady=(0, 14))
        ttk.Label(tengah, text="Tambah hari menginap").pack(anchor="w")
        self.hari_var = tk.StringVar(value="1")
        baris = ttk.Frame(tengah)
        baris.pack(fill="x", pady=(3, 0))
        ttk.Spinbox(baris, from_=1, to=PERPANJANG_MAKS, width=6, textvariable=self.hari_var).pack(side="left")
        ttk.Button(baris, text="Perpanjang", command=self._perpanjang).pack(side="left", padx=8)

        self.kanan = kanan = ttk.Frame(detail)
        self.bayar_var = tk.StringVar()
        ttk.Label(kanan, text="Jumlah pembayaran (Rp)").pack(anchor="w")
        ttk.Entry(kanan, textvariable=self.bayar_var).pack(fill="x", pady=(3, 8))
        self.kembalian_label = ttk.Label(kanan, text="", font=huruf(10, "bold"))
        self.kembalian_label.pack(anchor="w")
        catatan = ttk.Label(kanan, text="Check-out lebih awal tidak mengurangi tagihan.",
                            style="Redup.TLabel", justify="left")
        catatan.pack(anchor="w", pady=(6, 14))
        kanan.bind("<Configure>", lambda e: catatan.configure(wraplength=max(160, e.width - 4)))
        ttk.Button(kanan, text="Proses check-out", style="Aksen.TButton",
                   command=self._checkout).pack(fill="x")
        self.bayar_var.trace_add("write", lambda *_: self._hitung_kembalian())

        self._susun_detail()

    def _susun_detail(self, event=None):
        """Tiga kolom: tagihan | status dan perpanjangan | pembayaran."""
        for kolom, bobot in enumerate((4, 3, 3)):
            self._detail.columnconfigure(kolom, weight=bobot)
        self.kiri.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, JARAK))
        self.blok_status.grid(row=0, column=1, sticky="nsew", padx=(0, JARAK))
        self.blok_perpanjang.grid(row=1, column=1, sticky="nsew", padx=(0, JARAK), pady=(14, 0))
        self.kanan.grid(row=0, column=2, rowspan=2, sticky="nsew")

    # --- data -------------------------------------------------------------------

    def refresh(self, transaksi_id=None, **opsi):
        if transaksi_id is None and self._saat_ini:
            transaksi_id = self._saat_ini[0][0].id
        ok_rekap, rekap = aman(self.servis.rekap_pendapatan)
        if ok_rekap:
            self.rekap_label.configure(text="Rekap pendapatan\nHari ini: {}\nTotal: {} ({} transaksi)".format(
                format_rupiah(rekap["pendapatan_hari_ini"]), format_rupiah(rekap["total_pendapatan"]),
                rekap["jumlah_selesai"]))
        ok, aktif = aman(self.servis.daftar_aktif)
        hari = self.servis.hari_ini()
        self._baris = {}
        for t in (aktif if ok else []):
            self._baris[str(t.id)] = {
                "id": t.id, "hewan": t.nama_hewan, "pemilik": t.nama_pemilik,
                "kandang": t.nomor_kandang, "masuk": t.tanggal_masuk, "keluar": t.tanggal_keluar,
                "hari": t.lama_hari, "layanan": t.status_layanan, "total": t.total_biaya,
                "kondisi": t.kondisi(hari), "pemilik_id": t.owner_id,
            }
        isi_tabel(self.tabel, list(self._baris.values()), self._kolom,
                  lambda b: ("terlambat",) if b["kondisi"] == "terlambat" else ())
        self._kosongkan_detail()
        self._tandai()
        if transaksi_id is not None and str(transaksi_id) in self._baris:
            self.tabel.selection_set(str(transaksi_id))
            self.tabel.see(str(transaksi_id))
            self._pilih()

    def _kosongkan_detail(self):
        self._saat_ini = self._total = None
        self.info.configure(text="")
        self.rincian.kosongkan("Pilih transaksi di tabel.")
        self.status_var.set("")
        self.bayar_var.set("")
        self.kembalian_label.configure(text="")

    def _klik(self, event):
        """Klik pada kotak centang di kiri nama hewan menambah atau mengurangi hewan dari satu struk."""
        baris = self.tabel.identify_row(event.y)
        if baris and self.tabel.identify_column(event.x) == "#1" and event.x - self.tabel.bbox(baris, "#1")[0] < 30:
            self.tabel.selection_toggle(baris)
            return "break"

    def _tandai(self):
        """Kotak centang mengikuti baris yang terpilih."""
        terpilih = set(self.tabel.selection())
        for iid, b in self._baris.items():
            self.tabel.set(iid, "hewan", ("\u2611 " if iid in terpilih else "\u2610 ") + b["hewan"])

    def _pilih(self, _event=None):
        self._tandai()
        terpilih = self.tabel.selection()
        if len(terpilih) == 1:
            pemilik = self._baris[terpilih[0]]["pemilik_id"]
            sedang = self._saat_ini and self._saat_ini[0][0].owner_id
            # Klik pertama pada satu hewan ikut memilih hewan lain milik pemilik yang sama (satu struk).
            # Bila pemilik itu sudah tampil, klik berikutnya memilih hewan itu saja.
            sama = [i for i, b in self._baris.items() if b["pemilik_id"] == pemilik]
            if len(sama) > 1 and sedang != pemilik:
                self.tabel.selection_set(sama)
                return
        if terpilih:
            self._tampilkan([int(i) for i in terpilih])

    def _tampilkan(self, ids):
        hasil = []
        for transaksi_id in ids:
            ok, data = aman(self.servis.ambil, transaksi_id)
            if not ok:
                return
            hasil.append(data)
        self._saat_ini = hasil
        tagihan = [self.servis.hitung_tagihan(t) for t, _ in hasil]
        self._total = sum(g.total for g in tagihan)
        banyak = len(hasil) > 1
        baris = []
        for (t, item), g in zip(hasil, tagihan):
            awal = t.nama_hewan + ": " if banyak else ""
            baris.append((awal + "Menginap {} hari x {}".format(t.lama_hari, format_rupiah(t.tarif_per_hari)),
                          format_rupiah(t.biaya_menginap)))
            if g.hari_terlambat:
                baris.append((awal + "Terlambat {} hari x {}".format(g.hari_terlambat, format_rupiah(t.tarif_per_hari)),
                              format_rupiah(g.biaya_telat), "bahaya"))
            baris += [(awal + l["nama"], format_rupiah(l["harga"])) for l in item]
        self.rincian.tampilkan(baris, format_rupiah(self._total))
        t = hasil[0][0]
        if banyak:
            pemilik = ", ".join(dict.fromkeys(h.nama_pemilik for h, _ in hasil))
            info = "Struk gabungan {} hewan: {}\nPemilik {}".format(
                len(hasil), ", ".join(h.nama_hewan for h, _ in hasil), pemilik)
        else:
            info = "{} ({}), pemilik {}\nKandang {}, masuk {}, keluar {}".format(
                t.nama_hewan, t.jenis_hewan, t.nama_pemilik, t.nomor_kandang,
                _rapat(format_tanggal(t.tanggal_masuk)), _rapat(format_tanggal(t.tanggal_keluar)))
        catatan = "; ".join(h.catatan for h, _ in hasil if h.catatan)
        if catatan:
            info += "\nCatatan: " + catatan
        self.info.configure(text=info)
        self.status_var.set(t.status_layanan)
        self.bayar_var.set(str(self._total))

    def _hitung_kembalian(self):
        if self._total is None:
            self.kembalian_label.configure(text="")
            return
        try:
            bayar = parse_rupiah(self.bayar_var.get())
        except ValidasiError:
            self.kembalian_label.configure(text="")
            return
        selisih = bayar - self._total
        self.kembalian_label.configure(
            text=("Kembalian {}".format(format_rupiah(selisih)) if selisih >= 0
                  else "Kurang {}".format(format_rupiah(-selisih))))

    # --- aksi -------------------------------------------------------------------

    def _wajib_terpilih(self):
        if not self._saat_ini:
            messagebox.showwarning("Pilih data", "Pilih transaksi yang akan diproses.")
            return None
        return [t for t, _ in self._saat_ini]

    def _simpan_status(self):
        ts = self._wajib_terpilih()
        if ts is None:
            return
        # Hewan tanpa paket layanan dilewati; bila tak satu pun punya paket, pesan galat tetap muncul.
        for t in [t for t in ts if t.jumlah_layanan] or ts[:1]:
            aman(self.servis.ubah_status_layanan, t.id, self.status_var.get())
        self.refresh(transaksi_id=ts[0].id)

    def _perpanjang(self):
        ts = self._wajib_terpilih()
        if ts is None:
            return
        try:
            hari = int(self.hari_var.get())
        except ValueError:
            messagebox.showwarning("Validasi", "Jumlah hari harus berupa bilangan bulat.")
            return
        for t in ts:
            aman(self.servis.perpanjang, t.id, hari)
        self.refresh(transaksi_id=ts[0].id)

    def _checkout(self):
        ts = self._wajib_terpilih()
        if ts is None:
            return
        try:
            bayar = parse_rupiah(self.bayar_var.get(), "Jumlah pembayaran")
        except ValidasiError as error:
            messagebox.showwarning(error.judul, str(error))
            return
        total = self._total
        if bayar < total:
            messagebox.showwarning("Pembayaran kurang",
                                   "Total tagihan {}. Pembayaran belum mencukupi.".format(format_rupiah(total)))
            return
        belum = [t for t in ts if t.layanan_belum_selesai()]
        if belum and not messagebox.askyesno(
                "Layanan belum selesai",
                "Layanan {} belum selesai. Lanjutkan check-out?".format(", ".join(t.nama_hewan for t in belum))):
            return
        if not messagebox.askyesno(
                "Konfirmasi check-out",
                "{}\nTagihan {}\nDibayar {}\nKembalian {}\nLanjutkan?".format(
                    ", ".join(t.nama_hewan for t in ts), format_rupiah(total), format_rupiah(bayar),
                    format_rupiah(bayar - total))):
            return
        ok, detail = aman(self.servis.checkout_gabungan, [t.id for t in ts], bayar, self.app.sesi.user.get_nama())
        self._saat_ini = None
        self.refresh()
        if ok:
            StrukView(self.winfo_toplevel(), buat_struk(detail), "struk-{}.txt".format(ts[0].id))
