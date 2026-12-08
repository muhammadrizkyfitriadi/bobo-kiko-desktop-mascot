"""Model deteksi tangan MediaPipe (hand_landmarker.task): tidak ikut dalam paket pip, jadi diunduh sekali (±8 MB)."""
import os
import urllib.request
import zipfile

MODEL_URL = "https://huggingface.co/litert-community/MediaPipe-HandLandmarker-Full/resolve/main/hand_landmarker.task"
MODEL_NAME = "hand_landmarker.task"
MIN_BYTES = 1_000_000
FACE_URL = "https://huggingface.co/litert-community/MediaPipe-FaceDetector-BlazeFace-Short-Range/resolve/main/blaze_face_short_range.tflite"
FACE_NAME = "blaze_face_short_range.tflite"
KINDS = {"hand": (MODEL_URL, MODEL_NAME), "face": (FACE_URL, FACE_NAME)}


def model_path(base, kind="hand"):
    return os.path.join(base, "models", KINDS[kind][1])


def valid(path, kind="hand"):
    """hand = paket .task (zip) >= 1 MB; face = berkas TFLite (penanda 'TFL3' di byte 4-8) >= 50 KB."""
    try:
        if kind == "face":
            if os.path.getsize(path) < 50_000:
                return False
            with open(path, "rb") as f:
                return f.read(8)[4:8] == b"TFL3"
        return os.path.getsize(path) >= MIN_BYTES and zipfile.is_zipfile(path)
    except Exception:
        return False


def have_model(base, kind="hand"):
    return valid(model_path(base, kind), kind)


def missing_models(base):
    return [k for k in KINDS if not have_model(base, k)]


def download(base, progress=None, url=None, timeout=25, kind="hand"):
    """-> (ok, pesan). progress(persen:int) dipanggil selama mengunduh. Berkas diperiksa sebelum dipakai."""
    url = url or KINDS[kind][0]
    dest = model_path(base, kind)
    tmp = dest + ".part"
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "DesktopMascot/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            got = 0
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                f.write(chunk)
                got += len(chunk)
                if progress and total:
                    progress(int(got * 100 / total))
        if not valid(tmp, kind):
            os.remove(tmp)
            return False, "Berkas yang diunduh tidak valid (bukan model). Coba lagi atau unduh manual."
        os.replace(tmp, dest)
        return True, "Model " + ("wajah" if kind == "face" else "tangan") + " siap."
    except Exception as e:
        try:
            os.remove(tmp)
        except Exception:
            pass
        return False, f"Gagal mengunduh model: {e}. Unduh manual dari {url} lalu taruh di folder models/."
