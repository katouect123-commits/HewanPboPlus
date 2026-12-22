"""Format dan pembacaan angka serta tanggal, tanpa ketergantungan pada locale."""

from datetime import date, datetime

from services.errors import ValidasiError

BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
         "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def format_rupiah(jumlah):
    return "Rp {:,}".format(int(jumlah or 0)).replace(",", ".")


def format_tanggal(nilai):
    """Menerima objek date atau teks ISO, mengembalikan '24 Nov 2026'."""
    if not nilai:
        return ""
    if isinstance(nilai, str):
        nilai = date.fromisoformat(nilai[:10])
    return "{} {} {}".format(nilai.day, BULAN[nilai.month - 1], nilai.year)


def parse_tanggal(teks, nama="Tanggal"):
    try:
        return datetime.strptime((teks or "").strip(), "%Y-%m-%d").date()
    except ValueError as error:
        raise ValidasiError(
            "{} harus berformat YYYY-MM-DD, misalnya 2026-11-24.".format(nama)
        ) from error


def parse_rupiah(teks, nama="Jumlah"):
    bersih = str(teks or "").lower().replace("rp", "")
    bersih = bersih.replace(".", "").replace(",", "").strip()
    if not bersih.isdigit():
        raise ValidasiError("{} harus berupa angka nol atau lebih.".format(nama))
    return int(bersih)
