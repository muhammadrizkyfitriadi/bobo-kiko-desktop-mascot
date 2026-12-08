"""Cuaca via Open-Meteo (gratis, tanpa API key). Murni Python (urllib)."""
import json
import urllib.parse
import urllib.request

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search?"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast?"

# Kode cuaca WMO -> (keterangan, emoji)
WMO = {
    0: ("Cerah", "☀️"), 1: ("Cerah berawan", "🌤️"), 2: ("Berawan sebagian", "⛅"), 3: ("Mendung", "☁️"),
    45: ("Berkabut", "🌫️"), 48: ("Berkabut tebal", "🌫️"),
    51: ("Gerimis ringan", "🌦️"), 53: ("Gerimis", "🌦️"), 55: ("Gerimis lebat", "🌦️"),
    56: ("Gerimis dingin", "🌦️"), 57: ("Gerimis dingin lebat", "🌦️"),
    61: ("Hujan ringan", "🌧️"), 63: ("Hujan sedang", "🌧️"), 65: ("Hujan lebat", "🌧️"),
    66: ("Hujan dingin", "🌧️"), 67: ("Hujan dingin lebat", "🌧️"),
    71: ("Salju ringan", "🌨️"), 73: ("Salju", "🌨️"), 75: ("Salju lebat", "❄️"), 77: ("Butiran salju", "❄️"),
    80: ("Hujan lokal ringan", "🌦️"), 81: ("Hujan lokal", "🌧️"), 82: ("Hujan lokal deras", "⛈️"),
    85: ("Hujan salju", "🌨️"), 86: ("Hujan salju lebat", "🌨️"),
    95: ("Badai petir", "⛈️"), 96: ("Badai petir + es", "⛈️"), 99: ("Badai petir + es lebat", "⛈️"),
}


class WeatherError(Exception):
    pass


def describe(code):
    return WMO.get(code, ("Tidak diketahui", "🌡️"))


def _get_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "desktop-mascot/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        raise WeatherError("Tidak bisa terhubung ke layanan cuaca. Periksa internetmu.") from e


def parse_geocode(data, query=""):
    res = (data or {}).get("results") or []
    if not res:
        raise WeatherError(f"Kota '{query}' tidak ditemukan.")
    r = res[0]
    return {"name": r.get("name") or query, "lat": float(r["latitude"]), "lon": float(r["longitude"]),
            "region": r.get("admin1") or r.get("country") or ""}


def parse_current(data):
    cur = (data or {}).get("current")
    if not cur or "temperature_2m" not in cur:
        raise WeatherError("Data cuaca tidak lengkap.")
    label, emoji = describe(cur.get("weather_code"))
    return {"temp": round(cur["temperature_2m"]), "feels": round(cur.get("apparent_temperature", cur["temperature_2m"])),
            "humidity": cur.get("relative_humidity_2m"), "wind": cur.get("wind_speed_10m"),
            "code": cur.get("weather_code"), "label": label, "emoji": emoji}


def get_weather(city, geo_cache=None):
    """Ambil cuaca saat ini untuk nama kota. geo_cache: dict {kota_lowercase: hasil_geocode} agar hemat request."""
    key = city.strip().lower()
    geo = (geo_cache or {}).get(key)
    if geo is None:
        q = urllib.parse.urlencode({"name": city.strip(), "count": 1, "language": "id", "format": "json"})
        geo = parse_geocode(_get_json(GEO_URL + q), city)
        if geo_cache is not None:
            geo_cache[key] = geo
    q = urllib.parse.urlencode({"latitude": geo["lat"], "longitude": geo["lon"], "timezone": "auto",
                                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"})
    out = parse_current(_get_json(FORECAST_URL + q))
    out["city"] = geo["name"]
    out["region"] = geo["region"]
    return out
