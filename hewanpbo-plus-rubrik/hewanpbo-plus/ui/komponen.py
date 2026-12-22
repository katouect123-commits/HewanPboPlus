"""Komponen Tkinter yang dipakai bersama oleh semua halaman."""

import tkinter as tk
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import messagebox, ttk
from typing import Callable, Optional

from services.errors import AplikasiError
from ui.tema import JARAK, WARNA, huruf


def aman(fungsi, *args, **kwargs):
    """Menjalankan fungsi dan menampilkan AplikasiError sebagai pesan.

    Mengembalikan (berhasil, hasil). Kesalahan lain (bug) dibiarkan naik agar terlihat.
    """
    try:
        return True, fungsi(*args, **kwargs)
    except AplikasiError as error:
        messagebox.showwarning(error.judul, str(error))
        return False, None


class Halaman(ttk.Frame):
    """Induk semua halaman. refresh() dipanggil setiap halaman ditampilkan."""

    judul = ""
    deskripsi = ""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app

    def buat_header(self):
        """Judul halaman. Tombol aksi dipasang lebih dulu supaya tidak pernah terpotong."""
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, JARAK))
        aksi = ttk.Frame(header)
        aksi.pack(side="right", anchor="n")
        teks = ttk.Frame(header)
        teks.pack(side="left", fill="x", expand=True)
        ttk.Label(teks, text=self.judul, style="Judul.TLabel").pack(anchor="w")
        if self.deskripsi:
            keterangan = ttk.Label(teks, text=self.deskripsi, style="Redup.TLabel", justify="left")
            keterangan.pack(anchor="w", pady=(2, 0))
            header.bind("<Configure>", lambda e: keterangan.configure(
                wraplength=max(240, e.width - aksi.winfo_reqwidth() - 24)))
        return aksi

    def refresh(self, **opsi):
        """Memuat ulang data. Opsi dikirim dari halaman lain, misalnya dari papan kandang."""


@dataclass
class Kolom:
    kunci: str
    judul: str
    lebar: int = 120
    format: Optional[Callable] = None
    rata: str = "w"


@dataclass
class Field:
    kunci: str
    label: str
    jenis: str = "teks"      # teks, sandi, pilihan, atau pilihan_id
    pilihan: object = ()     # daftar teks, atau fungsi yang mengembalikan [(id, label)]
    lebar: int = 20


_CELAH = "\u00a0\u00a0"  # jarak di kanan kolom rata-kanan, supaya angka tidak menempel pada kolom sesudahnya


def buat_tabel(parent, kolom, tinggi=10, pilih="browse"):
    """Membuat Treeview dengan scrollbar. Mengembalikan (wadah, tabel).

    Scrollbar dipasang lebih dulu supaya tetap terlihat saat ruang sempit, dan lebar minimum
    tiap kolom dihitung dari judulnya supaya judul tidak terpotong.
    """
    wadah = ttk.Frame(parent)
    tabel = ttk.Treeview(wadah, columns=[k.kunci for k in kolom], show="headings",
                         height=tinggi, selectmode=pilih)
    ukur = tkfont.Font(font=huruf(10, "bold"))
    for k in kolom:
        minimal = max(ukur.measure(k.judul) + 28, k.lebar if k.format else 0)  # tanggal dan uang tidak boleh terpotong
        tabel.heading(k.kunci, text=k.judul + (_CELAH if k.rata == "e" else ""), anchor=k.rata)
        tabel.column(k.kunci, width=max(k.lebar, minimal), minwidth=minimal, anchor=k.rata, stretch=True)
    gulir = ttk.Scrollbar(wadah, orient="vertical", command=tabel.yview)
    tabel.configure(yscrollcommand=gulir.set)
    gulir.pack(side="right", fill="y")
    tabel.pack(side="left", fill="both", expand=True)
    minimal = [max(ukur.measure(k.judul) + 28, k.lebar if k.format else 0) for k in kolom]
    dasar = [max(k.lebar, m) for k, m in zip(kolom, minimal)]
    tabel.bind("<Configure>", lambda e: _sesuaikan_kolom(tabel, kolom, dasar, minimal, e.width))
    tabel.tag_configure("ganjil", background=WARNA["baris"])
    tabel.tag_configure("terlambat", foreground=WARNA["bata"])
    tabel.tag_configure("selesai", foreground=WARNA["redup"])
    return wadah, tabel


def _sesuaikan_kolom(tabel, kolom, dasar, minimal, tersedia):
    """Membagi lebar tabel ke semua kolom sebanding lebar dasarnya, tidak kurang dari minimumnya.

    Tanpa ini Treeview memotong kolom paling kanan saat jendela lebih sempit dari jumlah lebar kolom.
    """
    tersedia -= 2
    if tersedia < sum(minimal):
        tersedia = sum(minimal)
    lebar = [d * tersedia / sum(dasar) for d in dasar]
    tetap = set()
    for _ in range(len(kolom)):
        langgar = [i for i in range(len(kolom)) if i not in tetap and lebar[i] < minimal[i]]
        if not langgar:
            break
        for i in langgar:
            lebar[i] = minimal[i]
            tetap.add(i)
        sisa = tersedia - sum(lebar[i] for i in tetap)
        bebas = [i for i in range(len(kolom)) if i not in tetap]
        total = sum(dasar[i] for i in bebas)
        for i in bebas:
            lebar[i] = dasar[i] * sisa / total
    for k, w in zip(kolom, lebar):
        tabel.column(k.kunci, width=int(w))


def isi_tabel(tabel, baris, kolom, tag_fn=None):
    """Mengisi tabel. Setiap baris adalah dict dengan kunci 'id' yang menjadi iid."""
    tabel.delete(*tabel.get_children())
    for urutan, data in enumerate(baris):
        nilai = []
        for k in kolom:
            mentah = data.get(k.kunci)
            if k.format and mentah is not None:
                nilai.append(k.format(mentah) + (_CELAH if k.rata == "e" else ""))
            else:
                nilai.append("" if mentah is None else mentah)
        tag = list(tag_fn(data)) if tag_fn else []
        if urutan % 2:
            tag.append("ganjil")
        tabel.insert("", "end", iid=str(data["id"]), values=nilai, tags=tag)


class FrameGulir(ttk.Frame):
    """Frame dengan scrollbar vertikal. Letakkan widget anak di atribut `isi`.

    Scrollbar hanya muncul bila isi lebih tinggi dari area, jadi tepi kanan isi sejajar
    dengan elemen lain di halaman saat semua muat.
    """

    def __init__(self, parent):
        super().__init__(parent)
        self._kanvas = tk.Canvas(self, highlightthickness=0, bg=WARNA["embun"], width=10, height=10)
        self._bar = ttk.Scrollbar(self, orient="vertical", command=self._kanvas.yview)
        self._bar_tampil = False
        self._kanvas.configure(yscrollcommand=self._bar.set)
        self._kanvas.pack(side="left", fill="both", expand=True)
        self.isi = ttk.Frame(self._kanvas)
        self._jendela = self._kanvas.create_window((0, 0), window=self.isi, anchor="nw")
        self.isi.bind("<Configure>", self._atur_area)
        self._kanvas.bind("<Configure>", self._atur_lebar)
        for peristiwa in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind_all(peristiwa, self._roda, add="+")

    def _atur_area(self, _event):
        self._kanvas.configure(scrollregion=self._kanvas.bbox("all"))
        self.after_idle(self._periksa_bar)

    def _atur_lebar(self, event):
        self._kanvas.itemconfigure(self._jendela, width=event.width)
        self.after_idle(self._periksa_bar)

    def _periksa_bar(self):
        perlu = self.isi.winfo_reqheight() > self._kanvas.winfo_height() > 1
        if perlu and not self._bar_tampil:
            self._bar.pack(side="right", fill="y", before=self._kanvas)
        elif not perlu and self._bar_tampil:
            self._bar.pack_forget()
            self._kanvas.yview_moveto(0)
        self._bar_tampil = perlu

    def _roda(self, event):
        if not self.winfo_exists() or not self.winfo_viewable() or not self._bar_tampil:
            return
        if event.num == 4:
            arah = -1
        elif event.num == 5:
            arah = 1
        else:
            arah = -1 if event.delta > 0 else 1
        self._kanvas.yview_scroll(arah, "units")


class RincianBiaya(ttk.Frame):
    """Daftar rincian biaya dengan angka rata kanan dan total di bawahnya."""

    def __init__(self, parent):
        super().__init__(parent)
        self.columnconfigure(0, weight=1)
        self._lipat = []
        self.bind("<Configure>", self._atur_lipat)

    def _atur_lipat(self, event=None):
        """Teks panjang dilipat sesuai lebar yang tersedia, bukan dipotong."""
        lebar = event.width if event else max(self.winfo_width(), 300)
        angka_terlebar = max([w.winfo_reqwidth() for _, w in self._lipat if isinstance(w, ttk.Label)] or [0])
        for label, sisa in self._lipat:
            ruang = sisa if isinstance(sisa, int) else 16 + angka_terlebar
            label.configure(wraplength=max(120, lebar - ruang))

    def _kosongkan(self):
        for anak in self.winfo_children():
            anak.destroy()
        self._lipat = []

    def kosongkan(self, pesan):
        self._kosongkan()
        label = ttk.Label(self, text=pesan, style="Redup.TLabel", justify="left")
        label.grid(row=0, column=0, sticky="w")
        self._lipat.append((label, 4))
        self._atur_lipat()

    def tampilkan(self, baris, total, label_total="Total"):
        """baris berisi tuple (label, nilai) atau (label, nilai, gaya) dengan gaya 'redup' atau 'bahaya'."""
        self._kosongkan()
        gaya_label = {"": "TLabel", "redup": "Redup.TLabel", "bahaya": "Bahaya.TLabel"}
        for urutan, item in enumerate(baris):
            label, nilai = item[0], item[1]
            gaya = gaya_label[item[2] if len(item) > 2 else ""]
            teks = ttk.Label(self, text=label, style=gaya, justify="left")
            if nilai in ("", None):  # keterangan tanpa angka memakai seluruh lebar
                teks.grid(row=urutan, column=0, columnspan=2, sticky="w", pady=1)
                self._lipat.append((teks, 4))
                continue
            teks.grid(row=urutan, column=0, sticky="w", pady=1)
            angka = ttk.Label(self, text=nilai, style=gaya)
            angka.grid(row=urutan, column=1, sticky="ne", padx=(16, 0), pady=1)
            self._lipat.append((teks, angka))
        akhir = len(baris)
        ttk.Separator(self).grid(row=akhir, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Label(self, text=label_total, style="Bagian.TLabel").grid(row=akhir + 1, column=0, sticky="w")
        ttk.Label(self, text=total, style="Total.TLabel").grid(row=akhir + 1, column=1, sticky="e",
                                                               padx=(16, 0))
        self._atur_lipat()


class PanelCrud(ttk.Frame):
    """Form, tombol, pencarian, dan tabel untuk satu jenis data.

    Panel ini menggantikan form CRUD yang dulu ditulis ulang di setiap modul.
    Callback tambah, ubah, dan hapus boleh melempar AplikasiError.
    """

    def __init__(self, parent, judul, nama_objek, fields, kolom, ambil_data,
                 tambah, ubah, hapus, bisa_tulis=True, bisa_hapus=True,
                 tag_baris=None, tinggi_tabel=10, per_baris=4, padding=12):
        super().__init__(parent, padding=padding)
        self._fields, self._kolom = fields, kolom
        self._ambil_data, self._tambah, self._ubah, self._hapus = ambil_data, tambah, ubah, hapus
        self._nama_objek, self._tag_baris = nama_objek, tag_baris
        self._vars, self._combo = {}, {}
        self._peta, self._label_id = {}, {}
        self._semua, self._baris = [], {}

        form = ttk.LabelFrame(self, text=judul, padding=12)
        form.pack(fill="x")
        for urutan, f in enumerate(fields):
            baris, kol = divmod(urutan, per_baris)
            form.columnconfigure(kol, weight=1)
            ttk.Label(form, text=f.label).grid(row=baris * 2, column=kol, sticky="w", padx=6)
            var = tk.StringVar()
            self._vars[f.kunci] = var
            if f.jenis in ("pilihan", "pilihan_id"):
                widget = ttk.Combobox(form, textvariable=var, state="readonly", width=f.lebar)
                if f.jenis == "pilihan":
                    widget["values"] = list(f.pilihan)
                self._combo[f.kunci] = widget
            else:
                widget = ttk.Entry(form, textvariable=var, width=f.lebar,
                                   show="*" if f.jenis == "sandi" else "")
            widget.grid(row=baris * 2 + 1, column=kol, sticky="ew", padx=6, pady=(3, 8))
            if not bisa_tulis:
                widget.state(["disabled"])

        kontrol = ttk.Frame(self)
        kontrol.pack(fill="x", pady=(JARAK - 4, 0))
        if bisa_tulis:
            ttk.Button(kontrol, text="Tambah", style="Aksen.TButton",
                       command=self._aksi_tambah).pack(side="left", padx=(0, 8))
            ttk.Button(kontrol, text="Simpan perubahan", command=self._aksi_ubah).pack(side="left", padx=(0, 8))
            if bisa_hapus:
                ttk.Button(kontrol, text="Hapus", style="Bahaya.TButton",
                           command=self._aksi_hapus).pack(side="left", padx=(0, 8))
            ttk.Button(kontrol, text="Kosongkan form", command=self._bersihkan).pack(side="left")
        else:
            ttk.Label(kontrol, text="Data ini hanya bisa diubah oleh Admin.",
                      style="Redup.TLabel").pack(side="left")
        # Pencarian di barisnya sendiri, rata kanan tepat di atas tabel, supaya tidak
        # berebut ruang dengan tombol pada jendela sempit.
        cari = ttk.Frame(self)
        cari.pack(fill="x", pady=(10, 0))
        self.cari_var = tk.StringVar()
        ttk.Entry(cari, textvariable=self.cari_var, width=28).pack(side="right")
        ttk.Label(cari, text="Cari").pack(side="right", padx=(0, 8))
        self.cari_var.trace_add("write", lambda *_: self._tampilkan())

        wadah, self.tabel = buat_tabel(self, kolom, tinggi_tabel)
        wadah.pack(fill="both", expand=True, pady=(8, 0))
        self.tabel.bind("<<TreeviewSelect>>", self._pilih)

    # --- data -------------------------------------------------------------------

    def muat(self):
        """Memuat ulang pilihan combobox dan isi tabel."""
        for f in self._fields:
            if f.jenis == "pilihan_id":
                self._muat_pilihan(f)
        ok, data = aman(self._ambil_data)
        self._semua = data if ok else []
        self._tampilkan()

    def _muat_pilihan(self, f):
        peta, balik = {}, {}
        for nilai, label in f.pilihan():
            if label in peta:
                label = "{} #{}".format(label, nilai)
            peta[label] = nilai
            balik[nilai] = label
        self._peta[f.kunci], self._label_id[f.kunci] = peta, balik
        self._combo[f.kunci]["values"] = list(peta)
        if self._vars[f.kunci].get() not in peta:
            self._vars[f.kunci].set("")

    def _tampilkan(self):
        kata = self.cari_var.get().strip().lower()
        tampil = self._semua
        if kata:
            tampil = [r for r in self._semua
                      if any(kata in str(r.get(k.kunci, "")).lower() for k in self._kolom)]
        self._baris = {str(r["id"]): r for r in tampil}
        isi_tabel(self.tabel, tampil, self._kolom, self._tag_baris)

    # --- form -------------------------------------------------------------------

    def _nilai(self):
        hasil = {}
        for f in self._fields:
            teks = self._vars[f.kunci].get()
            if f.jenis == "pilihan_id":
                hasil[f.kunci] = self._peta.get(f.kunci, {}).get(teks)
            elif f.jenis == "sandi":
                hasil[f.kunci] = teks
            else:
                hasil[f.kunci] = teks.strip()
        return hasil

    def _pilih(self, _event):
        terpilih = self.tabel.selection()
        data = self._baris.get(terpilih[0]) if terpilih else None
        if data is None:
            return
        for f in self._fields:
            if f.jenis == "sandi":
                teks = ""
            elif f.jenis == "pilihan_id":
                teks = self._label_id.get(f.kunci, {}).get(data.get(f.kunci), "")
            else:
                nilai = data.get(f.kunci)
                teks = "" if nilai is None else str(nilai)
            self._vars[f.kunci].set(teks)

    def _bersihkan(self):
        for var in self._vars.values():
            var.set("")
        terpilih = self.tabel.selection()
        if terpilih:
            self.tabel.selection_remove(*terpilih)

    def _id_terpilih(self, aksi):
        terpilih = self.tabel.selection()
        if not terpilih:
            messagebox.showwarning("Pilih data", "Pilih {} yang akan {} di tabel.".format(self._nama_objek, aksi))
            return None
        return int(terpilih[0])

    # --- aksi -------------------------------------------------------------------

    def _selesai(self, ok):
        if ok:
            self._bersihkan()
            self.muat()

    def _aksi_tambah(self):
        ok, _ = aman(self._tambah, self._nilai())
        self._selesai(ok)

    def _aksi_ubah(self):
        objek_id = self._id_terpilih("diubah")
        if objek_id is None:
            return
        ok, _ = aman(self._ubah, objek_id, self._nilai())
        self._selesai(ok)

    def _aksi_hapus(self):
        objek_id = self._id_terpilih("dihapus")
        if objek_id is None:
            return
        if not messagebox.askyesno("Konfirmasi", "Hapus {} terpilih?".format(self._nama_objek)):
            return
        ok, _ = aman(self._hapus, objek_id)
        self._selesai(ok)
