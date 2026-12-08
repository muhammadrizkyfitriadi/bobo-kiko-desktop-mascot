"""Pekerja pengenalan suara (tanpa Qt): menangkap suara speaker -> potongan -> model -> baris lirik.
Penangkap suara & model disuntikkan (make_capture / make_transcriber) sehingga seluruh alurnya bisa dites tanpa audio/model sungguhan.
Semua berjalan di thread latar; galat apa pun hanya menjadi teks status — tidak pernah menjatuhkan aplikasi."""
import os
import threading
import time

import asr_logic as al


class AsrWorker:
    def __init__(self, make_capture, make_transcriber, on_line, on_status=None):
        """on_line(text, dur, delay_sec) dipanggil dari thread latar (pemanggil wajib mengantarnya ke thread GUI)."""
        self.make_capture, self.make_transcriber = make_capture, make_transcriber
        self.on_line = on_line
        self.on_status = on_status or (lambda s: None)
        self.status = "mati"
        self.lang = "auto"
        self.model = al.DEFAULT_MODEL
        self.lines_made = 0
        self._stop = None
        self._thread = None
        self._lock = threading.Lock()
        self._track = 0                     # naik tiap lagu ganti -> kunci bahasa & dedupe direset
        self._transcriber = None            # model dipakai ulang antar start/stop (memuat itu mahal)
        self._transcriber_model = None

    # ----- kendali
    def running(self):
        t = self._thread
        return bool(t and t.is_alive() and self._stop is not None and not self._stop.is_set())

    def start(self, model=None, lang=None):
        with self._lock:
            if lang is not None:
                self.lang = al.clean_lang(lang)
            if model is not None:
                self.model = al.clean_model(model)
            if self.running():
                return False                       # sudah jalan: tidak membuat penangkap ganda
            self._stop = threading.Event()
            self._thread = threading.Thread(target=self._run, args=(self._stop,), daemon=True)
            self._thread.start()
            return True

    def stop(self):
        with self._lock:
            if self._stop is not None:
                self._stop.set()
            self._set("mati")

    def new_track(self):
        self._track += 1

    def _set(self, s):
        self.status = s
        try:
            self.on_status(s)
        except Exception:
            pass

    # ----- isi thread
    def _get_transcriber(self, stop):
        if self._transcriber is not None and self._transcriber_model == self.model:
            return self._transcriber
        self._set("memuat model " + self.model + " (pertama kali mengunduh, bisa beberapa menit)...")
        tr = self.make_transcriber(self.model)
        self._transcriber, self._transcriber_model = tr, self.model
        return tr

    def _run(self, stop):
        cap = None
        try:
            tr = self._get_transcriber(stop)
            if stop.is_set():
                return
            cap = self.make_capture()
            cap.open()
            self._set("mendengarkan...")
            buf, dedupe = al.ChunkBuffer(), al.Dedupe()
            seen_track, locked, silent_n = self._track, None, 0
            while not stop.is_set():
                if seen_track != self._track:
                    seen_track, locked = self._track, None
                    buf.clear()
                    dedupe.reset()
                a = cap.read()
                if a is not None:
                    buf.add(a)
                chunk = buf.take()
                if chunk is None:
                    continue
                if al.is_silent(chunk):
                    silent_n += 1
                    if self.status.startswith("mendengarkan") or self.status.startswith("senyap"):
                        self._set("senyap (tidak ada suara/vokal)")
                    continue
                silent_n = 0
                lang = self.lang if self.lang != "auto" else locked
                segs, found = tr.transcribe(chunk, lang)
                if stop.is_set() or seen_track != self._track:
                    continue                           # lagu sudah ganti selagi model bekerja: hasil lama dibuang
                if self.lang == "auto" and locked is None and found:
                    locked = found
                lines = al.segments_to_lines(segs, dedupe)
                self._set("mendengarkan" + (f" · bahasa {found}" if found else "") + "...")
                for text, dur, delay in lines:
                    self.lines_made += 1
                    try:
                        self.on_line(text, dur, delay)
                    except Exception:
                        pass
        except Exception as e:
            self._set(f"galat: {e}"[:200] if str(e) else f"galat: {type(e).__name__}")
        finally:
            try:
                if cap is not None:
                    cap.close()
            except Exception:
                pass
            if stop.is_set() or not self.status.startswith("galat"):
                self.status = "mati"


# ================= implementasi nyata (impor berat ditunda; hanya dipakai di aplikasi sungguhan) =================
def missing_packages():
    import importlib.util
    out = []
    for mod, pkg in (("soundcard", "soundcard"), ("faster_whisper", "faster-whisper"), ("numpy", "numpy")):
        try:
            ok = importlib.util.find_spec(mod) is not None
        except Exception:
            ok = False
        if not ok:
            out.append(pkg)
    return out


class WhisperTranscriber:
    def __init__(self, model, root):
        from faster_whisper import WhisperModel          # impor ditunda
        os.makedirs(root, exist_ok=True)
        self.m = WhisperModel(model, device="cpu", compute_type="int8", download_root=root)

    def transcribe(self, audio, lang):
        segs, info = self.m.transcribe(audio, language=lang, beam_size=1, vad_filter=True,
                                       condition_on_previous_text=False, temperature=0.0)
        out = []
        for s in segs:                                     # generator: dijalankan di sini (thread latar)
            if getattr(s, "no_speech_prob", 0) > 0.6 or getattr(s, "avg_logprob", 0) < -1.3:
                continue
            out.append((s.start, s.end, s.text))
        found = getattr(info, "language", None) if getattr(info, "language_probability", 0) >= 0.5 else None
        return out, found


class LoopbackCapture:
    """Menangkap suara yang keluar dari speaker bawaan (WASAPI loopback) lewat paket soundcard.
    Perekaman berjalan di thread sendiri dan mengisi antrean; read() tidak pernah menunggu lama sehingga stop selalu bisa."""
    BLOCK = 0.25
    _alive = 0

    def __init__(self):
        self.q, self.stop, self.t, self.err = [], threading.Event(), None, None
        self._cv = threading.Condition()

    def open(self):
        import soundcard as sc                              # impor ditunda
        spk = sc.default_speaker()
        mic = sc.get_microphone(id=str(spk.name), include_loopback=True)
        self._mic = mic
        rate = 48000
        if LoopbackCapture._alive >= 3:
            raise RuntimeError("penangkap suara lama masih menggantung; tutup & buka ulang aplikasi")
        self.t = threading.Thread(target=self._loop, args=(rate,), daemon=True)
        self.t.start()

    def _loop(self, rate):
        LoopbackCapture._alive += 1
        try:
            n = int(rate * self.BLOCK)
            with self._mic.recorder(samplerate=rate, channels=2) as rec:
                while not self.stop.is_set():
                    data = rec.record(numframes=n)
                    a = al.to_mono_16k(data, rate)
                    with self._cv:
                        self.q.append(a)
                        del self.q[:-80]
                        self._cv.notify()
        except Exception as e:
            self.err = e
        finally:
            LoopbackCapture._alive -= 1
            with self._cv:
                self._cv.notify_all()

    def read(self):
        import numpy as np
        with self._cv:
            if not self.q and not self.stop.is_set():
                self._cv.wait(timeout=0.5)
            if not self.q:
                if self.err is not None and (self.t is None or not self.t.is_alive()):
                    raise RuntimeError(f"tidak bisa menangkap suara speaker ({type(self.err).__name__}: {self.err})")
                return None
            out = np.concatenate(self.q)
            self.q = []
        return out

    def close(self):
        self.stop.set()
        with self._cv:
            self._cv.notify_all()


def make_real(base):
    """Pabrik penangkap & model sungguhan untuk AsrWorker."""
    root = os.path.join(base, "models", "whisper")
    return (lambda: LoopbackCapture()), (lambda model: WhisperTranscriber(model, root))
