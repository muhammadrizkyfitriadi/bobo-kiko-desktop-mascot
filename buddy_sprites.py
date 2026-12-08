"""Memuat sprite Bobo/Kiko dari characters/<nama>/sprites untuk ditempel di video (Pillow + numpy)."""
import os

import buddy_logic as bl


def load(base, who, big=256):
    """-> {prefix: [RGBA ndarray big x big]} ; skala 'nearest' agar piksel tetap tajam."""
    import numpy as np
    from PIL import Image
    out = {}
    d = os.path.join(base, "characters", who, "sprites")
    for p in bl.PREFIXES:
        frames, i = [], 0
        while True:
            f = os.path.join(d, f"{p}_{i}.png")
            if not os.path.exists(f):
                break
            im = Image.open(f).convert("RGBA")
            frames.append(np.array(im.resize((big, int(big * im.height / im.width)), Image.NEAREST)))
            i += 1
        if frames:
            out[p] = frames
    return out


def build(base, who_cfg):
    names = ["bobo", "kiko"] if who_cfg == "keduanya" else [who_cfg]
    return {n: load(base, n) for n in names}
