"""Matematika animasi ikon bulat (murni Python, mudah diuji)."""
import math

DEFAULT = dict(bob=3.0, sway=5.0, pulse=0.025, period=2.6,
               active_bob=6.0, active_sway=14.0, active_pulse=0.07, active_period=0.9)
RIPPLE_PERIOD = 2.2


def params(overrides=None):
    p = dict(DEFAULT)
    if isinstance(overrides, dict):
        p.update(overrides)
    return p


def cycles_per_second(active, p):
    return 1.0 / (p["active_period"] if active else p["period"])


def frame(phase, ripple_t, active, p):
    """phase: sudut gelombang (radian, terus bertambah). Mengembalikan nilai gambar untuk satu frame.
    bob: geser vertikal ikon (px); sway: kemiringan ikon (derajat); scale: denyut lingkaran;
    ripple_r / ripple_alpha: cincin gelombang yang membesar lalu memudar (hanya saat aktif)."""
    amp_bob = p["active_bob"] if active else p["bob"]
    amp_sway = p["active_sway"] if active else p["sway"]
    amp_pulse = p["active_pulse"] if active else p["pulse"]
    s = math.sin(phase)
    c = math.cos(phase * 0.5)
    k = (ripple_t % RIPPLE_PERIOD) / RIPPLE_PERIOD
    return {
        "bob": amp_bob * s,
        "sway": amp_sway * c * (1 if not active else math.copysign(1, s) * abs(c)),
        "scale": 1.0 + amp_pulse * s,
        "ripple_r": 14.0 * k if active else 0.0,
        "ripple_alpha": int(150 * (1 - k)) if active else 0,
    }
