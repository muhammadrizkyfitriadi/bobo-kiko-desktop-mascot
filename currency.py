"""Kurs mata uang (murni Python). Sumber: ExchangeRate-API open endpoint (gratis, tanpa API key, update harian)."""
import json
import re
import urllib.request

URL = "https://open.er-api.com/v6/latest/USD"
ATTRIBUTION = "Kurs: Exchange Rate API (exchangerate-api.com)"

# (kode, nama, pola alias untuk chat)
CURRENCIES = [
    ("IDR", "Rupiah", r"rupiah|idr|rp\.?"),
    ("USD", "Dolar AS", r"dolar(?!\s*(?:singapura|australia|hongkong|kanada))|dollar|usd"),
    ("EUR", "Euro", r"euro|eur"),
    ("JPY", "Yen Jepang", r"yen|jpy"),
    ("SGD", "Dolar Singapura", r"sgd|dolar\s+singapura"),
    ("MYR", "Ringgit Malaysia", r"ringgit|myr"),
    ("GBP", "Poundsterling", r"poundsterling|pound|gbp"),
    ("AUD", "Dolar Australia", r"aud|dolar\s+australia"),
    ("CNY", "Yuan China", r"yuan|renminbi|rmb|cny"),
    ("KRW", "Won Korea", r"won|krw"),
    ("SAR", "Riyal Saudi", r"riyal|sar"),
    ("THB", "Baht Thailand", r"baht|thb"),
    ("AED", "Dirham UEA", r"dirham|aed"),
    ("HKD", "Dolar Hongkong", r"hkd|dolar\s+hongkong"),
    ("INR", "Rupee India", r"rupee|inr"),
    ("CHF", "Franc Swiss", r"franc|chf"),
]
CODES = [c for c, _, _ in CURRENCIES]
NAMES = {c: n for c, n, _ in CURRENCIES}
_ALIAS = [(c, re.compile(r"\b(?:%s)\b" % p, re.I)) for c, _, p in CURRENCIES]
_MULT = {"k": 1e3, "rb": 1e3, "ribu": 1e3, "jt": 1e6, "juta": 1e6, "m": 1e6, "miliar": 1e9, "milyar": 1e9}
_AMOUNT = re.compile(r"(\d+(?:[.,]\d+)*)\s*(ribu|rb|juta|jt|miliar|milyar|k)?\b", re.I)
_BLOCK = {"jangan", "kenapa", "mengapa", "cara", "bagaimana", "gimana", "tidak", "nggak", "gak", "bukan"}
_TRIGGER = re.compile(r"\b(?:kurs|konversi\w*|tukar\w*|berapa|ke|dalam|jadi|sama\s+dengan)\b", re.I)


class CurrencyError(Exception):
    pass


def parse_rates(data):
    if not isinstance(data, dict) or data.get("result") != "success" or not isinstance(data.get("rates"), dict):
        raise CurrencyError("Data kurs tidak valid.")
    rates = {k: float(v) for k, v in data["rates"].items() if isinstance(v, (int, float)) and v > 0}
    if "USD" not in rates or "IDR" not in rates:
        raise CurrencyError("Data kurs tidak lengkap.")
    return {"rates": rates, "updated": str(data.get("time_last_update_utc", ""))[:16]}


def fetch_rates(timeout=10):
    req = urllib.request.Request(URL, headers={"User-Agent": "desktop-mascot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return parse_rates(json.loads(r.read().decode("utf-8")))
    except CurrencyError:
        raise
    except Exception as e:
        raise CurrencyError("Tidak bisa mengambil kurs. Periksa internetmu.") from e


def convert(amount, frm, to, rates):
    """rates: tabel berbasis USD (1 USD = rates[X])."""
    if frm not in rates or to not in rates:
        raise CurrencyError("Mata uang tidak tersedia.")
    return amount / rates[frm] * rates[to]


def format_amount(value, code=""):
    """Format Indonesia: 1.234.567,89 (IDR/JPY/KRW tanpa desimal)."""
    dec = 0 if code in ("IDR", "JPY", "KRW") or abs(value) >= 1000 or round(value, 2) == int(round(value, 2)) else 2
    s = f"{value:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def parse_number(text):
    """'1.500' -> 1500, '1,5' -> 1.5, '15.000,50' -> 15000.5, '2.5' -> 2.5"""
    t = text.strip()
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", ".") if len(t.split(",")[-1]) != 3 else t.replace(",", "")
    elif t.count(".") > 1 or (t.count(".") == 1 and len(t.split(".")[-1]) == 3):
        t = t.replace(".", "")
    return float(t)


def parse_conversion(text):
    """'berapa 100 dolar ke rupiah' -> (100.0, 'USD', 'IDR'); 'kurs dolar' -> (1.0, 'USD', 'IDR'); selain itu None."""
    raw = (text or "").strip().lower()
    if not raw or len(raw.split()) > 12:
        return None
    clean = re.sub(r"[^\w\s.,]", " ", raw)
    words = clean.split()
    if _BLOCK.intersection(words):
        return None
    found = []
    for code, rx in _ALIAS:
        m = rx.search(clean)
        if m:
            found.append((m.start(), code))
    found.sort()
    codes = []
    for _, c in found:
        if c not in codes:
            codes.append(c)
    if not codes:
        return None
    am = _AMOUNT.search(clean)
    has_kurs = bool(re.search(r"\bkurs\b", clean))
    if not (am or has_kurs):
        return None
    if am and not (has_kurs or _TRIGGER.search(clean)):
        return None
    amount = 1.0
    if am:
        try:
            amount = parse_number(am.group(1)) * _MULT.get((am.group(2) or "").lower(), 1)
        except ValueError:
            return None
    if len(codes) >= 2:
        frm, to = codes[0], codes[1]
    else:
        frm = codes[0]
        to = "USD" if frm == "IDR" else "IDR"
    if frm == to:
        return None
    return amount, frm, to
