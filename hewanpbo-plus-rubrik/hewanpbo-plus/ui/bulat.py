"""Bentuk bulat tanpa paket tambahan.

Tkinter tidak punya sudut membulat, jadi gambarnya dibuat langsung di PhotoImage:
piksel di sudut dicampur dengan warna latar (anti-alias), lalu dipakai sebagai latar
tombol ttk (lewat elemen gambar) atau sebagai latar kartu di Canvas.
Modul ini tidak mengimpor modul ui lain supaya tema.py boleh memakainya.
"""

import tkinter as tk
from math import hypot

_cache = {}  # juga menjaga referensi PhotoImage supaya tidak hilang dari ttk


def _rgb(kode):
    return tuple(int(kode[i:i + 2], 16) for i in (1, 3, 5))


def campur(depan, belakang, t):
    """Warna `depan` di atas `belakang` dengan kepekatan t (0 sampai 1)."""
    d, b = _rgb(depan), _rgb(belakang)
    return "#%02x%02x%02x" % tuple(int(round(x * t + y * (1 - t))) for x, y in zip(d, b))


def _bentuk(img, x0, y0, x1, y1, r, warna, latar):
    r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    img.put(warna, to=(x0 + r, y0, x1 - r, y1))
    img.put(warna, to=(x0, y0 + r, x1, y1 - r))
    sudut = ((x0, y0, x0 + r, y0 + r), (x1 - r, y0, x1 - r, y0 + r),
             (x0, y1 - r, x0 + r, y1 - r), (x1 - r, y1 - r, x1 - r, y1 - r))
    for ox, oy, cx, cy in sudut:
        for j in range(r):
            for i in range(r):
                t = min(1.0, max(0.0, r - hypot(ox + i + .5 - cx, oy + j + .5 - cy) + .5))
                if t >= 1:
                    img.put(warna, to=(ox + i, oy + j))
                elif t > 0:
                    img.put(campur(warna, latar, t), to=(ox + i, oy + j))


def gambar_bulat(lebar, tinggi, r, isi, latar, garis=None):
    """PhotoImage persegi bersudut bulat. `latar` adalah warna di belakang bentuk."""
    kunci = (lebar, tinggi, r, isi, latar, garis)
    if kunci not in _cache:
        img = tk.PhotoImage(width=lebar, height=tinggi)
        img.put(latar, to=(0, 0, lebar, tinggi))
        if garis:
            _bentuk(img, 0, 0, lebar, tinggi, r, garis, latar)
            _bentuk(img, 1, 1, lebar - 1, tinggi - 1, r - 1, isi, garis)
        else:
            _bentuk(img, 0, 0, lebar, tinggi, r, isi, latar)
        _cache[kunci] = img
    return _cache[kunci]


def pasang_pil(gaya, nama, isi, isi_hover, isi_mati, latar, garis=None, garis_hover=None,
               garis_mati=None, r=9):
    """Membuat gaya tombol ttk berbentuk pil bernama `<nama>.TButton`."""
    ukuran = 2 * r + 2
    normal = gambar_bulat(ukuran, ukuran, r, isi, latar, garis)
    hover = gambar_bulat(ukuran, ukuran, r, isi_hover, latar, garis_hover or garis)
    mati = gambar_bulat(ukuran, ukuran, r, isi_mati, latar, garis_mati or garis)
    elemen = nama + ".pil"
    gaya.element_create(elemen, "image", normal, ("disabled", mati), ("pressed", hover),
                        ("active", hover), border=(r, r, r, r), padding=(0, 0, 0, 0), sticky="nswe")
    gaya.layout(nama + ".TButton", [(elemen, {"sticky": "nswe", "children": [
        ("Button.padding", {"sticky": "nswe", "children": [
            ("Button.label", {"sticky": "nswe"})]})]})])
