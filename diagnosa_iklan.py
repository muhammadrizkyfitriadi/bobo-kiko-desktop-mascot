"""Alat diagnosa: tampilkan kontrol berlabel 'Lewati'/'Skip' di jendela YouTube.
Jalankan SAAT iklan dengan tombol Lewati terlihat:   .venv\\Scripts\\python.exe diagnosa_iklan.py
Lalu kirim seluruh hasilnya (teks) ke Claude."""
import re
import sys

try:
    import uiautomation as auto
except Exception as e:
    sys.exit(f"uiautomation tidak bisa dimuat: {type(e).__name__}: {e}")

rx = re.compile(r"lewati|skip|iklan|\bads?\b", re.I)
wins = [w for w in auto.GetRootControl().GetChildren() if "youtube" in (w.Name or "").lower()]
print(f"Jendela berjudul YouTube: {len(wins)}")
for w in wins:
    print("JENDELA:", repr(w.Name), w.ClassName)
    n = hits = 0
    for c, depth in auto.WalkControl(w, maxDepth=40):
        n += 1
        if rx.search(c.Name or ""):
            hits += 1
            print(f"  depth={depth} {c.ControlTypeName} name={c.Name!r} class={c.ClassName!r}")
    print(f"  total kontrol terbaca: {n}, cocok: {hits}")
    if n < 80:
        print("  -> Isi halaman nyaris tidak terbaca: aksesibilitas Chrome belum aktif.")
