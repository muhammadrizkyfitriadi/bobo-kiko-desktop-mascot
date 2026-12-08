"""Alat diagnosis chat: python tools/test_chat.py

Menampilkan di tahap mana koneksi ke server API lambat/gagal (DNS, sambung TCP per alamat, TLS, balasan).
Tidak mencetak API key. Salin hasilnya bila perlu bantuan.
"""
import os
import socket
import ssl
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from chat_client import ChatClient, ChatError  # noqa: E402


def main():
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    c = ChatClient(os.path.join(root, "chat_settings.json"))
    st = c.settings
    u = urllib.parse.urlparse(str(st["base_url"]))
    host = u.hostname
    port = u.port or (443 if u.scheme == "https" else 80)
    print(f"Penyedia : {c.provider}")
    print(f"Alamat   : {st['base_url']}")
    print(f"Model    : {st['model']} (cadangan: {st.get('fallback_model') or '-'})")
    print(f"API key  : {'ada' if c.has_key() else 'BELUM ADA'}")
    print(f"Proxy    : {urllib.request.getproxies() or 'tidak ada'}" if False else "")

    t = time.monotonic()
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        print(f"\n[DNS] GAGAL ({e}). Cek koneksi internet / DNS.")
        return
    print(f"\n[DNS] {host} -> {len(infos)} alamat ({time.monotonic() - t:.2f} dtk)")
    ok_addr = None
    for fam, typ, proto, _, addr in infos:
        name = "IPv4" if fam == socket.AF_INET else "IPv6"
        t = time.monotonic()
        s = socket.socket(fam, typ, proto)
        s.settimeout(8)
        try:
            s.connect(addr)
            print(f"[TCP] {name} {addr[0]}: tersambung dalam {time.monotonic() - t:.2f} dtk")
            if ok_addr is None:
                ok_addr = (fam, addr, s)
                continue
        except OSError as e:
            print(f"[TCP] {name} {addr[0]}: GAGAL setelah {time.monotonic() - t:.2f} dtk ({e or 'waktu habis'})")
        s.close()
    if ok_addr is None:
        print("\nTidak ada alamat yang bisa dijangkau. Cek VPN/firewall/antivirus.")
        return
    probe = ok_addr[2]
    if u.scheme == "https":
        t = time.monotonic()
        try:
            ctx = ssl.create_default_context()
            probe = ctx.wrap_socket(probe, server_hostname=host)
            print(f"[TLS] jabat tangan HTTPS OK dalam {time.monotonic() - t:.2f} dtk")
        except Exception as e:
            print(f"[TLS] GAGAL: {e}")
            probe.close()
            return
    probe.close()   # tutup soket uji sebelum permintaan API sungguhan

    if not c.has_key():
        print("\nAPI key belum diatur, lewati uji permintaan.")
        return
    print("\n[API] mengirim pesan uji...")
    t = time.monotonic()
    try:
        reply = c.chat([{"role": "user", "content": "Balas dengan satu kata: halo"}])
        print(f"[API] OK dalam {time.monotonic() - t:.1f} dtk. Balasan: {reply[:80]!r}")
    except ChatError as e:
        print(f"[API] GAGAL setelah {time.monotonic() - t:.1f} dtk (HTTP {e.status or '-'}): {e}")


if __name__ == "__main__":
    main()
