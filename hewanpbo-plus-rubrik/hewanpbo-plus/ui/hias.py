"""Hiasan bergaya kartu bulat: logo, cap kaki, kartu kandang, dan spanduk."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from ui.bulat import campur, gambar_bulat
from ui.gambar import avatar_hewan
from ui.tema import WARNA, huruf


def cap_kaki(kanvas, x, y, s, warna, tag=""):
    """Gambar cap kaki. (x, y) adalah titik tengah bantalan, s adalah lebar bantalan."""
    kanvas.create_oval(x - s * .5, y - s * .1, x + s * .5, y + s * .6, fill=warna, outline="", tags=tag)
    for dx, dy in ((-.62, -.28), (-.22, -.62), (.22, -.62), (.62, -.28)):
        kanvas.create_oval(x + (dx - .17) * s, y + (dy - .22) * s, x + (dx + .17) * s,
                           y + (dy + .22) * s, fill=warna, outline="", tags=tag)


POSISI_BANNER = ((.58, .66, .16), (.78, .30, .10), (.90, .72, .12), (.34, .86, .08))
POSISI_LOGIN = ((.70, .26, .13), (.66, .80, .17), (.28, .90, .09), (.90, .56, .10))  # jauh dari teks


def hamparan_kaki(kanvas, lebar, tinggi, warna, tag="kaki", posisi=POSISI_BANNER):
    """Cap kaki besar dan samar di latar, selalu di dalam area gambar."""
    for fx, fy, s in posisi:
        cap_kaki(kanvas, lebar * fx, tinggi * fy, min(lebar, tinggi * 1.6) * s, warna, tag)


class Logo(tk.Canvas):
    """Kotak kuningan membulat dengan cap kaki putih."""

    def __init__(self, parent, latar, ukuran=52):
        super().__init__(parent, width=ukuran, height=ukuran, bg=latar, highlightthickness=0, bd=0)
        self._gambar = gambar_bulat(ukuran, ukuran, ukuran // 6, WARNA["kuningan"], latar)
        self.create_image(0, 0, image=self._gambar, anchor="nw")
        cap_kaki(self, ukuran / 2, ukuran * .54, ukuran * .42, WARNA["kertas"])


class Kartu(tk.Canvas):
    """Kartu kandang berwarna dengan label kecil, nomor besar, dan keterangan."""

    TINGGI = 150

    def __init__(self, parent, warna, latar, tulisan, saat_klik=None, radius=12):
        super().__init__(parent, height=self.TINGGI, bg=latar, highlightthickness=0, bd=0,
                         cursor="hand2" if saat_klik else "")
        self.warna, self.latar, self.tulisan, self.radius = warna, latar, tulisan, radius
        self._isi, self._gambar = None, []
        self.bind("<Configure>", lambda _e: self._buat())
        if saat_klik:
            self.bind("<Button-1>", lambda _e: saat_klik())

    def isi(self, label, nomor, judul, keterangan):
        """`label` adalah jenis hewan kandang; ia juga menentukan gambar hewan di kartu."""
        self._isi = (label, nomor, judul, keterangan)
        self._buat()

    def _buat(self):
        lebar = self.winfo_width()
        if lebar < 60 or not self._isi:
            return
        self.delete("all")
        label, nomor, judul, keterangan = self._isi
        tinggi = self.TINGGI
        latar = gambar_bulat(lebar, tinggi, self.radius, self.warna, self.latar)
        self.create_image(0, 0, image=latar, anchor="nw")
        ukuran = max(48, min(72, lebar - 132))  # tidak boleh menimpa nomor kandang
        avatar = avatar_hewan(label, self.tulisan, campur(self.tulisan, self.warna, .16), self.warna, ukuran)
        self.create_image(lebar - 16, 14, image=avatar, anchor="ne")

        font_label = huruf(8, "bold")
        teks_label = label.upper()
        lebar_label = tkfont.Font(font=font_label).measure(teks_label) + 22
        chip = gambar_bulat(lebar_label, 22, 6, WARNA["kertas"], self.warna)
        self.create_image(18, 16, image=chip, anchor="nw")
        warna_label = self.warna if self.tulisan == WARNA["kertas"] else WARNA["tinta"]
        self.create_text(18 + lebar_label / 2, 27, text=teks_label, font=font_label, fill=warna_label)
        self.create_text(18, 46, text=nomor, anchor="nw", font=huruf(22, "bold", tampil=True), fill=self.tulisan)
        self.create_text(18, 90, text=judul, anchor="nw", font=huruf(11, "bold"), fill=self.tulisan)
        self.create_text(18, 112, text=keterangan, anchor="nw", font=huruf(10), fill=self.tulisan)
        self._gambar = [latar, chip, avatar]


class Spanduk(tk.Canvas):
    """Banner biru besar di atas halaman: judul, kalimat ringkasan, tombol, dan kotak angka."""

    TINGGI = 204

    def __init__(self, parent, latar, tombol=None, radius=14):
        super().__init__(parent, height=self.TINGGI, bg=latar, highlightthickness=0, bd=0)
        self.latar, self.radius = latar, radius
        self._judul, self._teks, self._angka, self._gambar = "", "", (), []
        self._tombol = None
        if tombol:
            self._tombol = ttk.Button(self, text=tombol[0], style="Cta.TButton", command=tombol[1],
                                      cursor="hand2")
        self.bind("<Configure>", lambda _e: self._buat())

    def atur(self, judul, teks, angka=()):
        self._judul, self._teks, self._angka = judul, teks, tuple(angka)
        self._buat()

    def _buat(self):
        lebar, tinggi = self.winfo_width(), self.TINGGI
        if lebar < 200:
            return
        self.delete("all")
        latar = gambar_bulat(lebar, tinggi, self.radius, WARNA["laut"], self.latar)
        self.create_image(0, 0, image=latar, anchor="nw")
        lebar_angka = 170 if self._angka and lebar > 820 else 0
        # cap kaki hanya di area kosong, tidak tertutup kotak angka
        hamparan_kaki(self, lebar - (lebar_angka + 60 if lebar_angka else 0), tinggi,
                      campur(WARNA["laut_muda"], WARNA["laut"], .45))
        self._gambar = [latar]

        self.create_text(36, 26, text=self._judul.replace("\n", " "), anchor="nw", fill=WARNA["kertas"],
                         font=huruf(24, "bold", tampil=True))
        self.create_text(36, 76, text=self._teks, anchor="nw", fill="#DCE3F5", font=huruf(11),
                         width=max(240, lebar - lebar_angka - 120))
        if self._tombol:
            self.create_window(36, tinggi - 26, window=self._tombol, anchor="sw")
        if lebar_angka:
            for urutan, (label, nilai) in enumerate(self._angka[:2]):
                kotak = gambar_bulat(lebar_angka, 76, 10, WARNA["kertas"], WARNA["laut"])
                y = 24 + urutan * 86
                self._gambar.append(kotak)
                self.create_image(lebar - 36 - lebar_angka, y, image=kotak, anchor="nw")
                self.create_text(lebar - 36 - lebar_angka + 18, y + 12, text=label, anchor="nw",
                                 font=huruf(9), fill=WARNA["redup"])
                self.create_text(lebar - 36 - lebar_angka + 18, y + 34, text=nilai, anchor="nw",
                                 font=huruf(16, "bold", tampil=True), fill=WARNA["laut"])
