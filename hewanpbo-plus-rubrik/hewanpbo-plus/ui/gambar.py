"""Ilustrasi hewan dan ikon navigasi, digambar dengan kode (tanpa berkas gambar).

`Pena` adalah penggambar kecil dengan anti-alias: bentuk diisi per baris dengan sampel
vertikal berlapis, lalu hasilnya menjadi PhotoImage. Koordinat gambar memakai kotak 100 x 100
sehingga ukuran akhir bisa berapa saja. Hasil disimpan di cache.
"""

import tkinter as tk
from math import cos, floor, radians, sin, hypot

SS = 4  # sampel vertikal per piksel
_cache = {}


def _rgb(kode):
    return [int(kode[i:i + 2], 16) for i in (1, 3, 5)]


class Pena:
    def __init__(self, ukuran, latar):
        self.n = ukuran
        self.k = ukuran / 100.0
        self.sudut = 0.0
        self.skala = 1.0
        dasar = _rgb(latar)
        self.baris = [[list(dasar) for _ in range(ukuran)] for _ in range(ukuran)]

    # ---- bentuk dasar -------------------------------------------------
    def _putar(self, x, y):
        if not self.sudut and self.skala == 1.0:
            return x, y
        a = radians(self.sudut)
        dx, dy = (x - 50) * self.skala, (y - 50) * self.skala
        return 50 + dx * cos(a) - dy * sin(a), 50 + dx * sin(a) + dy * cos(a)

    def poligon(self, titik, warna):
        n, k = self.n, self.k
        pts = [tuple(v * k for v in self._putar(x, y)) for x, y in titik]
        sisi = [(pts[i][0], pts[i][1], pts[(i + 1) % len(pts)][0], pts[(i + 1) % len(pts)][1])
                for i in range(len(pts)) if pts[i][1] != pts[(i + 1) % len(pts)][1]]
        if not sisi:
            return
        y0 = max(0, int(floor(min(p[1] for p in pts))))
        y1 = min(n - 1, int(floor(max(p[1] for p in pts))))
        r, g, b = _rgb(warna)
        for py in range(y0, y1 + 1):
            isi = [0.0] * n
            for s in range(SS):
                yc = py + (s + .5) / SS
                xs = sorted(xa + (yc - ya) * (xb - xa) / (yb - ya)
                            for xa, ya, xb, yb in sisi if ya <= yc < yb or yb <= yc < ya)
                for i in range(0, len(xs) - 1, 2):
                    self._rentang(isi, xs[i], xs[i + 1])
            baris = self.baris[py]
            for px in range(n):
                c = isi[px] / SS
                if c <= 0:
                    continue
                c = min(c, 1.0)
                p = baris[px]
                p[0] += (r - p[0]) * c
                p[1] += (g - p[1]) * c
                p[2] += (b - p[2]) * c

    def _rentang(self, isi, xa, xb):
        xa, xb = max(xa, 0.0), min(xb, float(self.n))
        if xb <= xa:
            return
        i0, i1 = int(xa), int(xb)
        if i0 == i1:
            isi[i0] += xb - xa
            return
        isi[i0] += i0 + 1 - xa
        for i in range(i0 + 1, i1):
            isi[i] += 1.0
        if i1 < self.n:
            isi[i1] += xb - i1

    def elips(self, cx, cy, rx, ry, warna, putar=0.0):
        a = radians(putar)
        titik = []
        for i in range(40):
            t = 6.283185307 * i / 40
            x, y = rx * cos(t), ry * sin(t)
            titik.append((cx + x * cos(a) - y * sin(a), cy + x * sin(a) + y * cos(a)))
        self.poligon(titik, warna)

    def kotak(self, x0, y0, x1, y1, warna):
        self.poligon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], warna)

    def garis(self, x1, y1, x2, y2, lebar, warna):
        panjang = hypot(x2 - x1, y2 - y1) or 1.0
        nx, ny = -(y2 - y1) / panjang * lebar / 2, (x2 - x1) / panjang * lebar / 2
        self.poligon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], warna)
        self.elips(x1, y1, lebar / 2, lebar / 2, warna)
        self.elips(x2, y2, lebar / 2, lebar / 2, warna)

    def hasil(self):
        img = tk.PhotoImage(width=self.n, height=self.n)
        data = " ".join("{" + " ".join("#%02x%02x%02x" % (int(round(p[0])), int(round(p[1])),
                                                           int(round(p[2]))) for p in baris) + "}"
                        for baris in self.baris)
        img.put(data)
        return img


# ---------------------------------------------------------------------------
# Hewan: siluet satu warna di dalam lingkaran, dengan lubang berwarna latar lingkaran.
# ---------------------------------------------------------------------------

def _siluet_kucing(p, fg, bg):
    p.poligon([(16, 50), (20, 12), (47, 31)], fg)
    p.poligon([(84, 50), (80, 12), (53, 31)], fg)
    p.elips(50, 60, 35, 29, fg)
    for x in (37, 63):
        p.elips(x, 57, 4.6, 6.2, bg)
    p.poligon([(45, 68), (55, 68), (50, 74)], bg)


def _siluet_anjing(p, fg, bg):
    p.elips(50, 50, 24, 26, fg)
    # Telinga terkulai: ujung atas dekat kepala, ujung bawah menjauh. Garis tipis memisahkannya dari kepala.
    for sisi in (-1, 1):
        x = 50 + sisi * 25
        p.elips(x, 52, 11.5, 22.5, bg, -sisi * 20)
        p.elips(x, 52, 10, 21, fg, -sisi * 20)
    p.elips(50, 50, 24, 26, fg)
    p.elips(50, 66, 14, 11.5, fg)
    p.elips(50, 61, 6.8, 4.6, bg)
    p.garis(50, 64, 50, 68.5, 2, bg)
    p.garis(50, 68.5, 45.5, 71.5, 2, bg)
    p.garis(50, 68.5, 54.5, 71.5, 2, bg)
    for x in (40, 60):
        p.elips(x, 45, 3.8, 4.6, bg)


def _siluet_kelinci(p, fg, bg):
    for x, a in ((38, -8), (62, 8)):
        p.elips(x, 27, 9.5, 22, fg, a)
        p.elips(x, 29, 3.8, 14, bg, a)
    p.elips(50, 64, 29, 25, fg)
    for x in (40, 60):
        p.elips(x, 61, 4, 5, bg)
    p.elips(50, 70, 3.4, 2.6, bg)


HEWAN = {"kucing": _siluet_kucing, "anjing": _siluet_anjing, "kelinci": _siluet_kelinci}


def avatar_hewan(jenis, fg, lingkaran, latar, ukuran=72):
    """Siluet hewan sesuai jenis di lingkaran. `latar` = warna di belakang lingkaran."""
    kunci = ("avatar", str(jenis).lower(), fg, lingkaran, latar, ukuran)
    if kunci not in _cache:
        p = Pena(ukuran, latar)
        p.elips(50, 50, 49.5, 49.5, lingkaran)
        p.skala = 0.66
        HEWAN.get(str(jenis).lower(), _siluet_kucing)(p, fg, lingkaran)
        _cache[kunci] = p.hasil()
    return _cache[kunci]


def cap_kaki(p, warna, _=None, cx=50, cy=50, k=1.0):
    """Cap kaki dengan titik acuan (cx, cy); k mengatur ukuran."""
    p.elips(cx, cy + 16 * k, 24 * k, 19 * k, warna)
    for dx, dy, a in ((-29, -7, -20), (-10, -25, -8), (10, -25, 8), (29, -7, 20)):
        p.elips(cx + dx * k, cy + dy * k, 9.5 * k, 12.5 * k, warna, a)


# ---------------------------------------------------------------------------
# Ikon navigasi (satu warna, dengan lubang berwarna latar)
# ---------------------------------------------------------------------------

def _formulir(p, fg, bg):
    """Papan formulir pendaftaran dengan tanda centang."""
    p.kotak(16, 14, 84, 92, fg)
    p.kotak(23, 24, 77, 85, bg)
    p.kotak(36, 6, 64, 22, fg)
    p.kotak(42, 10, 58, 18, bg)
    p.garis(32, 55, 44, 67, 8, fg)
    p.garis(44, 67, 68, 41, 8, fg)


def _tas_hewan(p, fg, bg):
    """Tas pembawa hewan: gagang di atas, badan dengan pintu berjeruji."""
    p.elips(50, 30, 20, 17, fg)
    p.elips(50, 31, 14, 11, bg)
    p.poligon([(12, 42), (88, 42), (88, 84), (84, 90), (16, 90), (12, 84)], fg)
    p.kotak(23, 51, 77, 79, bg)
    for x in (34, 50, 66):
        p.kotak(x - 1.8, 51, x + 1.8, 79, fg)


def _rumah_anjing(p, fg, bg):
    p.poligon([(8, 54), (50, 14), (92, 54)], fg)
    p.kotak(19, 50, 81, 90, fg)
    p.elips(50, 70, 14, 14, bg)
    p.kotak(36, 70, 64, 90, bg)


def _jam(p, fg, bg):
    p.elips(50, 52, 40, 40, fg)
    p.elips(50, 52, 31, 31, bg)
    p.garis(50, 52, 50, 29, 7, fg)
    p.garis(50, 52, 67, 61, 7, fg)


def _pemilik_hewan(p, fg, bg):
    """Siluet pemilik dengan cap kaki hewan di sampingnya."""
    p.elips(37, 30, 17, 17, fg)
    p.elips(37, 98, 33, 36, fg)
    cap_kaki(p, bg, None, 73, 68, 0.76)
    cap_kaki(p, fg, None, 73, 68, 0.62)


def _setengah(p, cx, cy, rx, ry, atas, warna):
    awal = 180 if atas else 0
    p.poligon([(cx + rx * cos(radians(t)), cy + ry * sin(radians(t))) for t in range(awal, awal + 181, 10)], warna)


def _pegawai(p, fg, bg):
    """Pegawai berseragam: topi petugas berlidah, kerah V, dan dasi."""
    p.elips(50, 108, 40, 40, fg)
    p.kotak(43, 58, 57, 74, fg)
    p.elips(50, 50, 16, 17, fg)
    # topi: kubah, pita, dan lidah pendek; garis tipis berwarna latar memisahkannya dari wajah
    _setengah(p, 50, 37, 24, 21, True, bg)
    _setengah(p, 50, 37, 21.5, 18.5, True, fg)
    p.kotak(28.5, 35, 71.5, 41, fg)
    _setengah(p, 50, 41, 21, 10.5, False, bg)
    _setengah(p, 50, 41, 18, 7.5, False, fg)
    # kerah V dan dasi
    p.poligon([(40, 71), (60, 71), (50, 89)], bg)
    p.poligon([(47, 74), (53, 74), (54.5, 82), (50, 93), (45.5, 82)], fg)


IKON = {
    "beranda": lambda p, fg, bg: cap_kaki(p, fg, bg),
    "checkin": _formulir,
    "checkout": _tas_hewan,
    "hewan": _pemilik_hewan,
    "layanan": _rumah_anjing,
    "riwayat": _jam,
    "pegawai": _pegawai,
}


def ikon_nav(nama, warna, latar, ukuran=24):
    kunci = ("ikon", nama, warna, latar, ukuran)
    if kunci not in _cache:
        p = Pena(ukuran, latar)
        IKON[nama](p, warna, latar)
        _cache[kunci] = p.hasil()
    return _cache[kunci]


def ikon_mata(warna, latar, dicoret=False, ukuran=24):
    """Membuat ikon mata atau mata dicoret sebagai PhotoImage."""
    p = Pena(ukuran, latar)

    # Bentuk luar mata
    p.poligon([
        (8, 50), (20, 36), (35, 27), (50, 23),
        (65, 27), (80, 36), (92, 50),
        (80, 64), (65, 73), (50, 77),
        (35, 73), (20, 64)
    ], warna)

    # Iris dan pupil
    p.elips(50, 50, 16, 16, latar)
    p.elips(50, 50, 7, 7, warna)

    # Garis silang jika password sedang terlihat
    if dicoret:
        p.garis(15, 85, 85, 15, 7, warna)

    return p.hasil()
