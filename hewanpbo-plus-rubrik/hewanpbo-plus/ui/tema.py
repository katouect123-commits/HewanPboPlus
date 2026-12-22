"""Palet, huruf, dan gaya ttk. Semua warna dan huruf aplikasi berasal dari modul ini.

Palet mengikuti dunia hotel hewan: laut (handuk dan sidebar), kuningan (label kunci
kandang), daun (kandang kosong), bata (peringatan terlambat).
"""

from tkinter import font as tkfont
from tkinter import ttk

from ui.bulat import pasang_pil

WARNA = {
    "laut": "#1E2A4A",
    "laut_gelap": "#151E38",
    "laut_muda": "#31407A",
    "kuningan": "#F59E0B",
    "kuningan_muda": "#FEF3C7",
    "embun": "#F5F7FB",
    "kertas": "#FFFFFF",
    "tinta": "#1E293B",
    "redup": "#64748B",
    "garis": "#E2E8F0",
    "baris": "#F8FAFC",
    "kepala_tabel": "#EEF2F7",
    "daun": "#059669",
    "daun_muda": "#D1FAE5",
    "bata": "#DC2626",
    "bata_muda": "#FEE2E2",
    "abu": "#E2E8F0",
}

# Urutan kandidat: huruf pertama yang terpasang di komputer dipakai.
KANDIDAT_ISI = ("Inter", "Segoe UI Variable", "Segoe UI", "Nunito Sans", "Nunito", "Ubuntu", "SF Pro Text", "Helvetica Neue",
                "Noto Sans", "DejaVu Sans", "Arial")
# Judul memakai huruf sans yang bulat dan tebal, bukan huruf slab.
KANDIDAT_TAMPIL = ("Ubuntu", "Nunito", "Varela Round", "Rubik", "Poppins", "Trebuchet MS",
                   "Segoe UI", "Helvetica Neue", "DejaVu Sans", "Arial")

# Jarak vertikal antar bagian halaman (piksel). Semua halaman memakai nilai ini.
JARAK = 16

_huruf = {"isi": "Helvetica", "tampil": "Georgia"}


def huruf(ukuran=10, gaya="", tampil=False):
    """Mengembalikan tuple font Tk. tampil=True memakai huruf slab untuk judul dan nomor."""
    keluarga = _huruf["tampil" if tampil else "isi"]
    return (keluarga, ukuran, gaya) if gaya else (keluarga, ukuran)


def _pilih(kandidat, tersedia, cadangan):
    for nama in kandidat:
        if nama in tersedia:
            return nama
    return cadangan


def terapkan_tema(root):
    tersedia = set(tkfont.families(root))
    bawaan = tkfont.nametofont("TkDefaultFont").actual("family")
    _huruf["isi"] = _pilih(KANDIDAT_ISI, tersedia, bawaan)
    _huruf["tampil"] = _pilih(KANDIDAT_TAMPIL, tersedia, bawaan)
    for nama in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(nama).configure(family=_huruf["isi"], size=10)

    w = WARNA
    root.configure(bg=w["embun"])
    for nama, nilai in (("font", huruf(10)), ("selectBackground", w["laut"]), ("selectForeground", w["kertas"]),
                        ("highlightColor", w["garis"]), ("highlightBackground", w["garis"]),
                        ("background", w["kertas"]), ("foreground", w["tinta"])):
        root.option_add("*Listbox." + nama, nilai)
    root.option_add("*TCombobox*Listbox.font", huruf(10))
    root.option_add("*TCombobox*Listbox.background", w["kertas"])
    root.option_add("*TCombobox*Listbox.selectBackground", w["laut"])
    root.option_add("*TCombobox*Listbox.selectForeground", w["kertas"])

    gaya = ttk.Style(root)
    gaya.theme_use("clam")
    gaya.configure(".", background=w["embun"], foreground=w["tinta"], font=huruf(10),
                   bordercolor=w["garis"], lightcolor=w["embun"], darkcolor=w["embun"],
                   troughcolor=w["kepala_tabel"], focuscolor=w["kuningan"])
    gaya.configure("TFrame", background=w["embun"])
    gaya.configure("TLabel", background=w["embun"], foreground=w["tinta"])
    gaya.configure("Judul.TLabel", font=huruf(22, "bold", tampil=True), foreground=w["laut"])
    gaya.configure("Bagian.TLabel", font=huruf(11, "bold"), foreground=w["laut"])
    gaya.configure("Redup.TLabel", foreground=w["redup"])
    gaya.configure("Bahaya.TLabel", foreground=w["bata"])
    gaya.configure("Total.TLabel", font=huruf(16, "bold", tampil=True), foreground=w["laut"])
    gaya.configure("TLabelframe", background=w["embun"], bordercolor=w["garis"], relief="flat")
    gaya.configure("TLabelframe.Label", background=w["embun"], foreground=w["laut"],
                   font=huruf(10, "bold"))
    gaya.configure("TSeparator", background=w["garis"])

    # Tombol berbentuk pil. Warna latar gambar harus sama dengan warna di belakang tombol.
    pasang_pil(gaya, "T", w["kertas"], w["kepala_tabel"], w["embun"], w["embun"],
               garis=w["garis"])
    pasang_pil(gaya, "Aksen", w["laut"], w["laut_muda"], "#CBD5E1", w["embun"])
    pasang_pil(gaya, "Bahaya", w["kertas"], w["bata_muda"], w["embun"], w["embun"],
               garis=w["bata"], garis_mati=w["garis"])
    pasang_pil(gaya, "Cta", w["kuningan"], "#FBBF24", "#CBD5E1", w["laut"])
    pasang_pil(gaya, "Nav", w["laut"], w["laut_muda"], w["laut"], w["laut"])
    pasang_pil(gaya, "NavAktif", w["kuningan"], w["kuningan"], w["kuningan"], w["laut"])

    dasar = dict(padding=(16, 7), relief="flat", borderwidth=0, focuscolor=w["kuningan"])
    gaya.layout("TButton", gaya.layout("T.TButton"))
    gaya.configure("TButton", background=w["kertas"], foreground=w["tinta"], **dasar)
    gaya.map("TButton", foreground=[("disabled", w["redup"])])
    gaya.configure("Aksen.TButton", background=w["laut"], foreground=w["kertas"], **dasar)
    gaya.map("Aksen.TButton", foreground=[("disabled", w["kertas"])])
    gaya.configure("Bahaya.TButton", background=w["kertas"], foreground=w["bata"], **dasar)
    gaya.map("Bahaya.TButton", foreground=[("disabled", w["redup"])])
    gaya.configure("Cta.TButton", background=w["kuningan"], foreground=w["tinta"],
                   font=huruf(10, "bold"), **dict(dasar, padding=(20, 9)))
    gaya.map("Cta.TButton", foreground=[("disabled", w["kertas"])])

    nav = dict(background=w["laut"], foreground=w["kertas"], relief="flat", borderwidth=0,
               padding=(14, 9), anchor="w", focuscolor=w["laut"], font=huruf(10))
    gaya.configure("Nav.TButton", **nav)
    gaya.configure("NavAktif.TButton", **dict(
        nav, background=w["kuningan"], foreground=w["tinta"], focuscolor=w["kuningan"],
        font=huruf(10, "bold")))

    gaya.configure("TEntry", fieldbackground=w["kertas"], padding=8, bordercolor=w["garis"])
    gaya.configure("TCombobox", fieldbackground=w["kertas"], background=w["kertas"],
                   padding=6, arrowcolor=w["laut"], arrowsize=14)
    gaya.map("TCombobox", fieldbackground=[("readonly", w["kertas"]), ("disabled", w["embun"])])
    gaya.configure("TSpinbox", fieldbackground=w["kertas"], padding=6, arrowcolor=w["laut"], arrowsize=12)

    gaya.configure("TNotebook", background=w["embun"], borderwidth=0)
    gaya.configure("TNotebook.Tab", padding=(18, 8), background=w["kepala_tabel"],
                   foreground=w["tinta"], borderwidth=0)
    gaya.map("TNotebook.Tab", background=[("selected", w["embun"])],
             foreground=[("selected", w["laut"])], expand=[("selected", [0, 0, 0, 0])], padding=[("selected", (18, 8))])

    gaya.configure("Treeview", background=w["kertas"], fieldbackground=w["kertas"],
                   foreground=w["tinta"], rowheight=34, bordercolor=w["garis"], borderwidth=0)
    gaya.configure("Treeview.Heading", background=w["kepala_tabel"], foreground=w["tinta"],
                   font=huruf(10, "bold"), relief="flat", padding=(8, 6))
    gaya.map("Treeview.Heading", background=[("active", w["garis"])])
    # Mengganti peta bawaan juga memperbaiki warna tag yang tidak muncul pada Tk 8.6.9.
    gaya.map("Treeview", background=[("selected", w["laut"])],
             foreground=[("selected", w["kertas"])])
