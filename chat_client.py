"""Klien chat untuk API yang kompatibel dengan OpenAI (Chat Completions): OpenAI maupun Google Gemini.

Tanpa dependensi tambahan (hanya library standar) dan tidak bergantung pada Qt,
jadi bisa diuji sendiri. API key TIDAK ditulis di kode: dibaca dari variabel lingkungan
OPENAI_API_KEY atau dari chat_settings.json di samping main.py / Mascot.exe.
"""
import http.client
import json
import os
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_SETTINGS = {
    "api_key": "",
    "model": "gpt-4o-mini",
    "base_url": "https://api.openai.com/v1",
    "history_limit": 12,   # jumlah pesan terakhir yang dikirim sebagai konteks
    "timeout": 60,         # detik menunggu balasan setelah tersambung
    "connect_timeout": 8,  # detik menunggu tiap alamat server saat menyambung
    "fallback_model": "",  # dicoba bila model utama terus gagal dengan galat server (5xx)
}


# Preset penyedia. Jenis key dikenali dari awalannya (lihat detect_provider).
PROVIDERS = {
    "openai": {"base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini", "fallback_model": ""},
    # Endpoint kompatibel-OpenAI milik Google; nama model mengikuti contoh di dokumentasi Google
    # (ubah di chat_settings.json bila Google mengganti/menambah model).
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai/", "model": "gemini-3.5-flash-lite",
               "fallback_model": "gemini-3.8-flash"},
}


def detect_provider(key):
    k = (key or "").strip()
    if k.startswith("sk-"):
        return "openai"
    if k.startswith("AIza") or k.startswith("AQ."):
        return "gemini"
    return None


def _norm(url):
    return str(url or "").rstrip("/")


def apply_provider(settings, provider):
    """Ganti base_url/model ke preset `provider`, hanya jika nilainya masih bawaan salah satu preset
    (nilai kustom buatan pengguna tidak ditimpa)."""
    base_defaults = {_norm(p["base_url"]) for p in PROVIDERS.values()}
    model_defaults = {p["model"] for p in PROVIDERS.values()} | {"gemini-3.8-flash"}  # + bawaan versi lama
    if _norm(settings.get("base_url")) in base_defaults or not settings.get("base_url"):
        settings["base_url"] = PROVIDERS[provider]["base_url"]
    if settings.get("model") in model_defaults or not settings.get("model"):
        settings["model"] = PROVIDERS[provider]["model"]
    fb_defaults = {p["fallback_model"] for p in PROVIDERS.values()} | {"gemini-3.5-flash-lite"}  # + bawaan versi lama
    if settings.get("fallback_model", "") in fb_defaults:
        settings["fallback_model"] = PROVIDERS[provider]["fallback_model"]


class _ConnectError(OSError):
    """Gagal menyambung ke semua alamat server (bukan menunggu balasan)."""


def _connect_socket(host, port, connect_timeout, read_timeout):
    """Sambung ke host dengan batas waktu pendek per alamat dan IPv4 lebih dulu.
    Mencegah macet puluhan detik saat alamat IPv6 tidak benar-benar bisa dijangkau."""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise _ConnectError(f"Tidak bisa menemukan alamat server '{host}' (DNS / internet bermasalah).") from None
    infos.sort(key=lambda i: 0 if i[0] == socket.AF_INET else 1)   # urutan stabil: IPv4 dulu
    last = None
    for fam, typ, proto, _, addr in infos:
        sock = socket.socket(fam, typ, proto)
        try:
            sock.settimeout(connect_timeout)
            sock.connect(addr)
            sock.settimeout(read_timeout)
            return sock
        except OSError as e:
            last = e
            sock.close()
    why = "waktu habis" if isinstance(last, (socket.timeout, TimeoutError)) else (str(last) or "ditolak")
    raise _ConnectError(f"Tidak bisa tersambung ke {host} ({why}). Cek internet, VPN, firewall, atau antivirus.")


class _HTTPConn(http.client.HTTPConnection):
    def __init__(self, host, connect_timeout=8, **kw):
        super().__init__(host, **kw)
        self._ct = connect_timeout

    def connect(self):
        self.sock = _connect_socket(self.host, self.port, self._ct, self.timeout)
        if self._tunnel_host:
            self._tunnel()


class _HTTPSConn(http.client.HTTPSConnection):
    def __init__(self, host, connect_timeout=8, **kw):
        super().__init__(host, **kw)
        self._ct = connect_timeout

    def connect(self):
        self.sock = _connect_socket(self.host, self.port, self._ct, self.timeout)
        if self._tunnel_host:
            self._tunnel()
        self.sock = self._context.wrap_socket(self.sock, server_hostname=self._tunnel_host or self.host)


class _HTTPHandler(urllib.request.HTTPHandler):
    def __init__(self, ct):
        super().__init__()
        self._ct = ct

    def http_open(self, req):
        return self.do_open(lambda host, **kw: _HTTPConn(host, connect_timeout=self._ct, **kw), req)


class _HTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, ct):
        super().__init__(context=ssl.create_default_context())
        self._ct = ct

    def https_open(self, req):
        return self.do_open(lambda host, **kw: _HTTPSConn(host, connect_timeout=self._ct, **kw), req,
                            context=self._context)


class ChatError(Exception):
    """Galat yang pesannya aman ditampilkan ke pengguna (tanpa API key). `status` = kode HTTP (0 bila bukan HTTP)."""

    def __init__(self, message, status=0):
        super().__init__(message)
        self.status = status


class ChatClient:
    def __init__(self, settings_path):
        self.path = settings_path
        self.settings = dict(DEFAULT_SETTINGS)
        self.reload()

    # ----- pengaturan
    def reload(self):
        s = dict(DEFAULT_SETTINGS)
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                s.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"{self.path} tidak bisa dibaca, pakai default: {e}")
        # variabel lingkungan menang atas file
        for env, key in (("OPENAI_API_KEY", "api_key"), ("OPENAI_MODEL", "model"),
                         ("OPENAI_BASE_URL", "base_url")):
            if os.environ.get(env):
                s[key] = os.environ[env]
        prov = detect_provider(s.get("api_key"))
        if prov:  # key Gemini + alamat bawaan OpenAI (atau sebaliknya) -> samakan otomatis
            apply_provider(s, prov)
        self.settings = s

    @property
    def provider(self):
        return detect_provider(self.settings.get("api_key")) or "kustom"

    def has_key(self):
        return bool(str(self.settings.get("api_key", "")).strip())

    def save_key(self, key):
        """Simpan API key ke chat_settings.json (teks biasa; jangan bagikan file ini)."""
        data = {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            pass
        for k, v in DEFAULT_SETTINGS.items():
            data.setdefault(k, v)
        data["api_key"] = key.strip()
        prov = detect_provider(data["api_key"])
        if prov:
            apply_provider(data, prov)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        self.reload()

    @property
    def history_limit(self):
        try:
            return max(2, int(self.settings["history_limit"]))
        except (TypeError, ValueError):
            return DEFAULT_SETTINGS["history_limit"]

    # ----- permintaan
    def _mask(self, text):
        key = str(self.settings.get("api_key", "")).strip()
        if key and key in text:
            text = text.replace(key, "***")
        return text

    def chat(self, messages):
        """messages: list {"role": "system|user|assistant", "content": str}. Mengembalikan teks balasan.
        Galat server (5xx) dicoba ulang 2x; bila tetap gagal dan ada fallback_model, model itu dicoba juga."""
        if not self.has_key():
            raise ChatError("API key belum diatur.")
        models = [self.settings["model"]]
        fb = str(self.settings.get("fallback_model") or "").strip()
        if fb and fb != models[0]:
            models.append(fb)
        last = None
        for model in models:
            for delay in (0, 1.0, 2.5):
                if delay:
                    time.sleep(delay)
                try:
                    return self._request(model, messages)
                except ChatError as e:
                    last = e
                    if e.status < 500:   # galat kita (key/model/kuota/koneksi): tidak ada gunanya diulang
                        raise
        raise last

    def _request(self, model, messages):
        url = str(self.settings["base_url"]).rstrip("/") + "/chat/completions"
        payload = {"model": model, "messages": messages}
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + str(self.settings["api_key"]).strip(),
                "Content-Type": "application/json",
                "User-Agent": "desktop-mascot/1.0",
            },
            method="POST",
        )
        host = urllib.parse.urlparse(url).netloc
        read_to = float(self.settings["timeout"])
        try:
            ct = float(self.settings.get("connect_timeout") or 8)
        except (TypeError, ValueError):
            ct = 8.0
        opener = urllib.request.build_opener(_HTTPHandler(ct), _HTTPSHandler(ct))
        t0 = time.monotonic()
        try:
            with opener.open(req, timeout=read_to) as resp:
                body = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            raise ChatError(self._http_message(e, model), e.code) from None
        except (socket.timeout, TimeoutError):
            raise ChatError(f"{host} tidak membalas dalam {time.monotonic() - t0:.0f} detik "
                            f"(model: {model}). Coba lagi, atau pakai model yang lebih ringan.") from None
        except urllib.error.URLError as e:
            if isinstance(e.reason, _ConnectError):
                raise ChatError(str(e.reason)) from None
            if isinstance(e.reason, ssl.SSLCertVerificationError):
                raise ChatError("Sertifikat HTTPS server tidak dipercaya (antivirus/proxy/jam komputer salah?).") from None
            if isinstance(e.reason, (socket.timeout, TimeoutError)):
                raise ChatError(f"Waktu habis menunggu {host}. Coba lagi.") from None
            raise ChatError(f"Tidak bisa terhubung ke {host}. Cek koneksi internet / base_url.") from None
        except OSError:
            raise ChatError("Koneksi terputus. Coba lagi.") from None

        try:
            data = json.loads(body)
            if isinstance(data, list) and data:   # server kompatibel kadang membungkus dalam array
                data = data[0]
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise ChatError("Balasan server tidak dikenali: " + self._mask(body.strip()[:150])) from None
        if isinstance(content, list):  # beberapa server mengirim potongan teks
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        content = (content or "").strip()
        if not content:
            raise ChatError("Balasan kosong (kemungkinan diblokir filter server).")
        return content

    @staticmethod
    def _parse_error_body(e):
        """Ambil (pesan, kode) dari badan galat. Mendukung objek OpenAI dan array ala Google."""
        try:
            raw = e.read().decode("utf-8", "replace")
        except Exception:
            return "", ""
        detail, code = "", ""
        try:
            data = json.loads(raw)
            if isinstance(data, list) and data:
                data = data[0]
            err = data.get("error", data) if isinstance(data, dict) else {}
            if isinstance(err, dict):
                detail = str(err.get("message", ""))
                code = str(err.get("code") or err.get("status") or err.get("type") or "")
            elif isinstance(err, str):
                detail = err
        except Exception:
            pass
        if not detail and raw.strip():
            detail = raw.strip()
        return detail, code

    def _http_message(self, e, model=""):
        detail, code = self._parse_error_body(e)
        detail = self._mask(detail)[:240]
        if e.code == 401:
            host = urllib.parse.urlparse(str(self.settings["base_url"])).netloc or "server"
            return (f"API key ditolak oleh {host} (salah, kedaluwarsa, atau key dari layanan lain). "
                    "Key OpenAI diawali 'sk-', key Google Gemini diawali 'AIza' atau 'AQ.'.")
        if e.code == 429:
            if self.provider == "gemini":
                return ("Kuota Gemini habis atau terlalu banyak permintaan (paket gratis punya batas per menit/hari). "
                        "Tunggu sebentar atau cek penggunaan di aistudio.google.com. Server: " + (detail or code))
            if "quota" in code.lower() or "quota" in detail.lower() or "billing" in detail.lower():
                return ("Saldo/kuota API habis atau belum diisi. Akun API terpisah dari ChatGPT Plus: "
                        "isi saldo di platform.openai.com (Settings > Billing). "
                        "Server: " + (detail or code))
            return "Terlalu banyak permintaan, tunggu sebentar lalu coba lagi. " + (detail or code)
        if e.code == 403:
            msg = "Akses ditolak untuk akun/model ini (HTTP 403)."
        elif e.code == 404:
            msg = f"Model atau alamat tidak ditemukan (HTTP 404, model: {model or self.settings['model']})."
        elif e.code >= 500:
            msg = f"Server sedang bermasalah (HTTP {e.code}, model: {model or self.settings['model']})."
        else:
            msg = f"Permintaan ditolak (HTTP {e.code})."
        return f"{msg} {detail or code}".strip()
