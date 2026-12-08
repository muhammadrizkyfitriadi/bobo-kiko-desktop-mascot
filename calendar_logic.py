"""Logika kalender/tanggal berbahasa Indonesia (murni Python)."""
import calendar

DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
DAYS_SHORT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus",
          "September", "Oktober", "November", "Desember"]


def month_grid(year, month):
    """6 minggu x 7 hari (Senin dulu); 0 = sel kosong."""
    weeks = calendar.Calendar(0).monthdayscalendar(year, month)
    while len(weeks) < 6:
        weeks.append([0] * 7)
    return weeks


def format_date(d):
    return f"{DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year}"


def month_title(year, month):
    return f"{MONTHS[month - 1]} {year}"


def shift_month(year, month, delta):
    m = month - 1 + delta
    return year + m // 12, m % 12 + 1
