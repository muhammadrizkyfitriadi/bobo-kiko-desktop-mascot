"""Jendela chat untuk mascot (PySide6). Panggilan API berjalan di thread terpisah agar mascot tidak macet."""
import datetime
import random
import threading

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (QApplication, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QVBoxLayout, QWidget)

import life_commands
import mascot_commands as mc
import reminders
import screen_capture
import theme
import ui_backdrop
import widget_commands
import setting_commands
from chat_client import ChatError

# Aturan umum yang ditambahkan ke persona tiap karakter.
CHAT_RULES = (
    "Kamu adalah maskot desktop berbentuk pixel art yang hidup di layar pengguna. "
    "Jawab dalam bahasa Indonesia kecuali pengguna memakai bahasa lain. "
    "Balas singkat (1-3 kalimat), santai, dan tetap sesuai karakter. "
    "Jangan mengaku bisa mengontrol komputer pengguna, membuka file, atau melakukan hal di luar obrolan. "
    "Kamu hanya bisa melihat layar pengguna kalau mereka memintanya (mis. \"lihat layarku\" atau tombol 'Lihat layar'); "
    "kalau mereka bertanya soal isi layar tanpa gambar, sarankan cara itu."
)

SCREEN_RULES = (
    "Pengguna sedang membagikan SATU tangkapan layar desktop-nya lewat pesan terakhir. Lihat gambar itu, pahami apa yang "
    "sedang terbuka (aplikasi, teks, kesalahan, tugas yang tampak), lalu jawab pertanyaannya dalam 2-4 kalimat sesuai karakter. "
    "Kalau pengguna tidak bertanya spesifik, jelaskan secara singkat apa yang kamu lihat dan beri satu saran berguna. "
    "Jangan membacakan data sensitif yang tampak (kata sandi, token, nomor kartu, isi pesan pribadi). "
    "Kalau gambarnya tidak jelas, katakan apa adanya; jangan mengarang."
)

SCREEN_CONSENT = (
    "Tangkapan layar monitor ini akan dikirim ke penyedia API chat (OpenAI/Google) agar {name} bisa melihatnya. "
    "Gambar tidak disimpan di komputermu, dan hanya dikirim saat kamu memintanya.\n\n"
    "Pastikan tidak ada data rahasia di layar. Lanjutkan?"
)

DEFAULT_PERSONA = "Kamu adalah maskot kecil yang ramah dan ceria."


def ask_api_key(client, parent=None):
    """Dialog untuk memasukkan API key (disamarkan) dan menyimpannya. Mengembalikan True jika tersimpan."""
    key, ok = QInputDialog.getText(
        parent, "API key chat",
        "🔑  Tempel API key OpenAI (sk-...) atau Google Gemini (AIza.../AQ....).\n"
        "Jenisnya dikenali otomatis. Disimpan sebagai teks biasa di\n"
        "chat_settings.json (jangan bagikan file itu ke siapa pun):",
        QLineEdit.Password)
    key = (key or "").strip()
    if ok and key:
        client.save_key(key)
        return True
    return False


class ChatWindow(QWidget):
    reply_ready = Signal(str, bool)  # teks, apakah_galat
    BUBBLE_W = 270                   # lebar maksimum gelembung pesan (px)

    def __init__(self, mascot, client):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.mascot = mascot
        self.client = client
        self.name = mascot.cfg["name"]
        self.history = []   # {"role": "user"|"assistant", "content": str}
        self.lines = []     # "Pengirim: teks" untuk semua baris yang tampil (berguna untuk uji)
        self.busy = False
        self.screen_ok = False   # persetujuan kirim screenshot (per sesi program)
        self.screen_asked = False
        self.last_screen = False
        self._rows = []
        self._chips = []
        self._typing = None
        self._dots = 0
        self.setObjectName("chatRoot")
        self.setWindowTitle(f"Ngobrol dengan {self.name}")
        self.setMinimumSize(350, 400)
        self.resize(400, 540)
        self.setStyleSheet(theme.chat_qss(mascot.cfg.get("accent")))

        # --- header: avatar + nama + status + tombol
        header = QFrame()
        header.setObjectName("header")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 10, 10, 10)
        hl.setSpacing(10)
        hl.addWidget(self.make_avatar(46))
        names = QVBoxLayout()
        names.setSpacing(0)
        title = QLabel(self.name)
        title.setObjectName("title")
        self.status = QLabel("")
        self.status.setObjectName("subtitle")
        names.addWidget(title)
        names.addWidget(self.status)
        hl.addLayout(names, 1)
        key_btn = self.icon_button("🔑", "Atur API key")
        reset_btn = self.icon_button("🗑", "Hapus percakapan (reset)")
        key_btn.clicked.connect(self.change_key)
        reset_btn.clicked.connect(self.reset)
        hl.addWidget(key_btn)
        hl.addWidget(reset_btn)

        # --- daftar pesan
        self.scroll = QScrollArea()
        self.scroll.setObjectName("msgScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        host = QWidget()
        host.setObjectName("msgHost")
        self.msgs = QVBoxLayout(host)
        self.msgs.setContentsMargins(12, 12, 12, 12)
        self.msgs.setSpacing(9)
        self.msgs.addStretch(1)
        self.scroll.setWidget(host)

        # --- tombol cepat + kolom ketik
        self.chip_bar = QHBoxLayout()
        self.chip_bar.setContentsMargins(12, 0, 12, 0)
        self.chip_bar.setSpacing(6)
        self.input = QLineEdit()
        self.input.setObjectName("input")
        self.input.setPlaceholderText(f"Tulis pesan untuk {self.name}...  (coba: lari, lihat layarku)")
        self.send_btn = QPushButton("Kirim ➤")
        self.send_btn.setObjectName("send")
        self.send_btn.clicked.connect(self.send)
        self.input.returnPressed.connect(self.send)
        self.reply_ready.connect(self.on_reply)
        bottom = QHBoxLayout()
        bottom.setContentsMargins(12, 0, 12, 12)
        bottom.setSpacing(8)
        bottom.addWidget(self.input, 1)
        bottom.addWidget(self.send_btn)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        lay.addWidget(header)
        lay.addWidget(self.scroll, 1)
        lay.addLayout(self.chip_bar)
        lay.addLayout(bottom)

        self.dots_timer = QTimer(self)
        self.dots_timer.timeout.connect(self._tick_dots)

        self.refresh_chips()
        self.refresh_status()
        self.add_line(self.name, mascot.cfg.get("chat_greeting", "Hai! Mau ngobrol apa?"))

    def paintEvent(self, _):
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        if not hasattr(self, "_bd"):
            self._bd = ui_backdrop.BackdropCache()
        self._bd.draw(self, p, self.mascot.cfg.get("accent"))
        p.end()

    def reapply_theme(self):
        """Dipanggil ui_manager saat tema berganti."""
        self.setStyleSheet(theme.chat_qss(self.mascot.cfg.get("accent")))
        self.update()

    # ----- bagian tampilan
    def make_avatar(self, size):
        lab = QLabel()
        try:
            pm = self.mascot.sprites.frames["idle"][False][0][0]
            lab.setPixmap(pm.scaled(size, size, Qt.KeepAspectRatio, Qt.FastTransformation))
        except Exception:
            pass
        lab.setFixedSize(size, size)
        return lab

    def icon_button(self, text, tip):
        b = QPushButton(text)
        b.setObjectName("iconBtn")
        b.setToolTip(tip)
        b.setCursor(Qt.PointingHandCursor)
        return b

    def refresh_chips(self):
        """Tombol cepat: hanya aksi yang dimiliki karakter ini (dan teman bila ada)."""
        for c in self._chips:
            c.setParent(None)
            c.deleteLater()
        self._chips = []
        avail = self.mascot.available_actions()
        friends = self.mascot.friend_names()
        wanted = [("🖥 Layar", "__look__", "Kirim tangkapan layar agar dilihat dan dipahami")]
        wanted += [("🏃 Lari", "lari", None), ("💃 Menari", "menari", None)]
        if friends:
            wanted += [(f"👋 Sapa {friends[0]}", f"sapa {friends[0]}", None),
                       (f"🏁 Kejar {friends[0]}", f"kejar {friends[0]}", None)]
        else:
            wanted += [("🦘 Lompat", "lompat", None), ("😴 Tidur", "tidur", None)]
        for label, cmd, tip in wanted:
            if cmd != "__look__" and not mc.parse_commands(cmd, avail, friends):
                continue
            chip = QPushButton(label)
            chip.setObjectName("chip")
            chip.setCursor(Qt.PointingHandCursor)
            if tip:
                chip.setToolTip(tip)
            chip.clicked.connect(lambda _=False, c=cmd: self.quick(c))
            self.chip_bar.addWidget(chip)
            self._chips.append(chip)
        self.chip_bar.addStretch(1)

    def quick(self, cmd):
        if cmd == "__look__":
            self.look_screen(self.input.text().strip())
        else:
            self.input.setText(cmd)
            self.send()

    def refresh_status(self):
        if self.busy:
            self.status.setText("sedang berpikir" + "." * (self._dots % 4))
        elif self.client.has_key():
            self.status.setText("● online")
        else:
            self.status.setText("○ API key belum diatur")

    def _tick_dots(self):
        self._dots += 1
        if self._typing is not None:
            self._typing.setText(["●  ○  ○", "○  ●  ○", "○  ○  ●"][self._dots % 3])
        self.refresh_status()

    def scroll_later(self):
        bar = self.scroll.verticalScrollBar()
        QTimer.singleShot(30, lambda: bar.setValue(bar.maximum()))

    def _make_row(self, text, kind):
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(7)
        lab = QLabel(text)
        lab.setObjectName(kind + "Bubble")
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.PlainText)                       # teks apa adanya, tanpa HTML
        lab.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lab.setMaximumWidth(self.BUBBLE_W)
        if kind == "user":
            h.addStretch(1)
            h.addWidget(lab)
        elif kind in ("system", "error"):
            lab.setAlignment(Qt.AlignCenter)
            h.addStretch(1)
            h.addWidget(lab)
            h.addStretch(1)
        else:
            h.addWidget(self.make_avatar(30), 0, Qt.AlignTop)
            h.addWidget(lab)
            h.addStretch(1)
        return row, lab

    def add_line(self, who, text, tone=None):
        """Tambah gelembung pesan. who: 'Kamu' (kanan), 'Sistem' (info kecil di tengah), selain itu nama mascot (kiri)."""
        kind = "user" if who == "Kamu" else "system" if who == "Sistem" else "mascot"
        if kind == "system" and tone == "error":
            kind = "error"
        self.lines.append(f"{who}: {text}")
        row, _ = self._make_row(text, kind)
        self.msgs.insertWidget(len(self._rows), row)
        self._rows.append(row)
        self.scroll_later()

    def show_typing(self, on):
        if on and self._typing is None:
            row, lab = self._make_row("●  ○  ○", "mascot")
            lab.setObjectName("typingBubble")
            self.msgs.insertWidget(len(self._rows), row)
            self._typing = lab
            self._typing_row = row
            self.scroll_later()
        elif not on and self._typing is not None:
            self._typing_row.setParent(None)
            self._typing_row.deleteLater()
            self._typing = None

    def open_near(self):
        a = self.mascot.area()
        w, h = self.width(), self.height()
        x = int(self.mascot.x + self.mascot.width() + 10)
        if x + w > a.right():
            x = int(self.mascot.x - w - 10)
        x = max(a.left(), min(x, a.right() - w))
        y = max(a.top(), min(int(self.mascot.y - h + self.mascot.height()), a.bottom() - h))
        self.move(x, y)
        self.refresh_chips()
        self.client.reload()
        self.refresh_status()
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()
        if not self.client.has_key():
            self.add_line("Sistem", "API key belum diatur. Klik ikon 🔑 di pojok kanan atas.")

    def showEvent(self, e):
        self.mascot.chatting = True
        super().showEvent(e)

    def hideEvent(self, e):
        self.mascot.chatting = False
        super().hideEvent(e)

    # ----- aksi
    def change_key(self):
        if ask_api_key(self.client, self):
            self.refresh_status()
            self.add_line("Sistem", "API key tersimpan ✓")

    def reset(self):
        if self.busy:
            return
        self.history.clear()
        self.lines.clear()
        for r in self._rows:
            r.setParent(None)
            r.deleteLater()
        self._rows = []
        self.add_line("Sistem", "Percakapan direset.")

    def build_messages(self, image_b64=None):
        persona = self.mascot.cfg.get("persona") or DEFAULT_PERSONA
        if getattr(self.mascot, "mood", None) is not None:
            persona += "\n\n" + self.mascot.mood.persona_note(datetime.datetime.now().hour)
        limit = self.client.history_limit
        system = persona + "\n\n" + CHAT_RULES + "\n\n" + mc.actions_prompt(self.mascot.available_actions(), self.mascot.friend_names())
        mem = getattr(self.mascot, "memory", None)
        if mem is not None:
            wt = getattr(self.mascot, "watcher", None)
            block = mem.prompt_block(bool(wt and wt.enabled()))
            if block:
                system += "\n\n" + block
        hist = [dict(m) for m in self.history[-limit:]]
        if image_b64 and hist and hist[-1]["role"] == "user":
            system += "\n\n" + SCREEN_RULES
            hist[-1]["content"] = [
                {"type": "text", "text": hist[-1]["content"]},
                {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + image_b64}},
            ]
        return [{"role": "system", "content": system}] + hist

    # ----- lihat layar
    def look_screen(self, question="", shown=None):
        """Tangkap layar tempat mascot berada, kirim ke model bersama pertanyaan, tampilkan jawabannya."""
        if self.busy:
            return
        self.client.reload()
        if not self.client.has_key():
            self.add_line("Sistem", "API key belum diatur. Klik ikon 🔑 di pojok kanan atas.")
            return
        if not self.screen_ok:
            r = QMessageBox.question(self, "Lihat layar?", SCREEN_CONSENT.format(name=self.name),
                                     QMessageBox.Yes | QMessageBox.No)
            if r != QMessageBox.Yes:
                self.add_line("Sistem", "Dibatalkan, layarmu tidak dikirim.")
                return
            self.screen_ok = True
        question = (question or "").strip()
        shown = shown or question or "Apa yang kamu lihat di layarku?"
        self.input.clear()
        self.add_line("Kamu", "🖥 " + shown)
        self.history.append({"role": "user", "content": "[Pengguna membagikan tangkapan layar] " + (question or shown)})
        self.set_busy(True)
        self.mascot.chat_thinking()
        self.mascot.say("Coba kulihat layarmu...", 2500)

        def done(b64):
            if not b64:
                self.reply_ready.emit("Gagal mengambil tangkapan layar.", True)
                return
            messages = self.build_messages(b64)
            self.last_screen = True
            threading.Thread(target=self._worker, args=(messages,), daemon=True).start()

        screen_capture.grab_async(self.mascot.screen_obj(), self.mascot.look_widgets(), done)

    def send(self):
        text = self.input.text().strip()
        if not text:
            return
        getattr(self.mascot, "mood_event", lambda n: None)("chat")
        # -1) pengingat ("ingatkan aku 25 menit lagi") dan widget ("putar musik", "buka kalender")
        if self.handle_widgets(text):
            return
        # 0) "lihat layarku" -> kirim tangkapan layar
        if mc.is_screen_request(text):
            self.look_screen(text)
            return
        # 1) perintah singkat ("lari", "lompat dong") dijalankan langsung tanpa API
        cmds = mc.parse_commands(text, self.mascot.available_actions(), self.mascot.friend_names())
        life_ = getattr(self.mascot, "life", None)
        if cmds and life_ is not None and life_.temper_refuse(self.mascot):
            self.local_reply(text, life_.tlines(self.mascot, "ogah"))     # sedang ngambek: menolak (hanya perintah gerak)
            return
        if cmds:
            ack = random.choice(self.mascot.cfg.get("command_ack") or ["Siap!"])
            self.input.clear()
            self.add_line("Kamu", text)
            self.add_line(self.name, ack)
            if not self.busy:   # saat menunggu balasan AI, jangan acak-acak urutan riwayat
                self.history += [{"role": "user", "content": text}, {"role": "assistant", "content": ack}]
            self.mascot.queue_commands(cmds)
            return
        if self.busy:
            return
        self.client.reload()  # ambil perubahan chat_settings.json / env terbaru
        if not self.client.has_key():
            self.add_line("Sistem", "API key belum diatur. Klik ikon 🔑 di pojok kanan atas.")
            return
        self.input.clear()
        self.add_line("Kamu", text)
        self.history.append({"role": "user", "content": text})
        self.set_busy(True)
        self.mascot.chat_thinking()
        messages = self.build_messages()
        self.last_screen = False
        threading.Thread(target=self._worker, args=(messages,), daemon=True).start()

    def local_reply(self, user_text, reply):
        """Balasan lokal (tanpa API): tampilkan pesan pengguna + jawaban, simpan ke riwayat bila tidak sedang menunggu AI."""
        self.input.clear()
        self.add_line("Kamu", user_text)
        self.add_line(self.name, reply)
        if not self.busy:
            self.history += [{"role": "user", "content": user_text}, {"role": "assistant", "content": reply}]
        self.mascot.say(reply, min(7000, 2500 + 40 * len(reply)))

    # ----- mode asisten (default mati; butuh persetujuan)
    def assistant_try(self, text):
        """True bila `text` permintaan asisten yang sudah ditangani. Maskot tidak pernah mengklik/mengetik di aplikasi lain."""
        import assistant_control
        import assistant_logic as al
        intent = al.parse(text)
        if not intent:
            return False
        kind = intent["kind"]
        app_ctx = getattr(self.mascot, "app_ctx", None) or {}
        ctl = assistant_control.AssistantControl(app_ctx.get("settings"))
        if kind == "copy":
            last = getattr(self, "last_reply_text", "")
            if not last:
                self.local_reply(text, "Belum ada jawaban yang bisa disalin.")
            else:
                QApplication.clipboard().setText(last)
                self.local_reply(text, "Sudah kusalin ke clipboard 📋 — tinggal tempel (Ctrl+V).")
            return True
        if not ctl.enabled():
            if kind == "draft":
                return False                                   # tanpa mode asisten: tetap obrolan biasa dengan AI
            self.local_reply(text, "Itu tugas mode asisten, tapi modenya belum aktif. Ketik \"aktifkan mode asisten\" atau nyalakan di Pengaturan → Chat 🧑‍💼")
            return True
        if kind == "note":
            mgr = getattr(self.mascot, "widgets", None)
            if mgr is None:
                self.local_reply(text, "Widget catatan tidak tersedia.")
                return True
            w = mgr.open("notes")
            ok = w.add_text(intent["text"])
            self.local_reply(text, "Kucatat di widget Catatan: “" + intent["text"][:80] + "” 📝" if ok else "Catatan penuh atau kosong, tidak bisa ditambah.")
            return True
        if kind == "tasks":
            mgr = getattr(self.mascot, "widgets", None)
            items = [] if mgr is None else [x for x in mgr.get("notes").model.items if not x["d"]]
            self.local_reply(text, ("Tugasmu yang belum selesai:\n" + "\n".join(f"• {x['t']}" for x in items[:15])) if items else "Tidak ada tugas yang tersisa 🎉")
            return True
        if kind == "open":
            return self._assistant_open(text, intent["target"], ctl)
        if self.busy:
            return True
        self.client.reload()
        if not self.client.has_key():
            self.add_line("Sistem", "API key belum diatur. Klik ikon 🔑 di pojok kanan atas.")
            return True
        if kind == "screen":
            self.look_screen(al.screen_question(intent["mode"], intent["extra"]), shown="🖥 " + intent["extra"])
            return True
        if kind == "draft":
            self._assistant_ask(text, al.RULES_DRAFT, al.draft_user_prompt(intent["what"], intent["topic"]))
            return True
        if kind == "file":
            path = intent["path"]
            if not path:
                path, _f = QFileDialog.getOpenFileName(self, "Pilih berkas untuk ditanyakan", "", "Dokumen (*.txt *.md *.csv *.log *.json *.docx *.pdf *.html *.srt *.lrc *.py);;Semua berkas (*)")
                if not path:
                    self.local_reply(text, "Dibatalkan, tidak ada berkas yang dikirim.")
                    return True
            body, err, trunc = al.read_doc(path)
            if err:
                self.local_reply(text, err)
                return True
            self._assistant_ask(text, al.RULES_FILE, al.file_user_prompt(path, intent["question"], body, trunc))
            return True
        return False

    def _assistant_ask(self, shown, rules, user_content):
        persona = self.mascot.cfg.get("persona") or DEFAULT_PERSONA
        messages = [{"role": "system", "content": persona + "\n\n" + rules}, {"role": "user", "content": user_content}]
        self.input.clear()
        self._copy_hint = True
        self.add_line("Kamu", shown[:300])
        self.history.append({"role": "user", "content": shown[:300]})
        self.set_busy(True)
        self.mascot.chat_thinking()
        self.last_screen = False
        threading.Thread(target=self._worker, args=(messages,), daemon=True).start()

    def _assistant_open(self, text, target, ctl):
        kind, label, launch = target
        if ctl.confirm_open():
            what = "situs" if kind == "url" else "aplikasi"
            r = QMessageBox.question(self, "Buka?", f"{self.name} ingin membuka {what}:\n\n{label}\n\nLanjutkan?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if r != QMessageBox.Yes:
                self.local_reply(text, "Oke, tidak jadi dibuka.")
                return True
        try:
            if kind == "url":
                import webbrowser
                webbrowser.open(launch)
            else:
                import os
                os.startfile(launch)                               # Windows; hanya nama dari daftar aman
            self.local_reply(text, f"Membuka {label} 🚀")
        except Exception:
            self.local_reply(text, f"Maaf, {label} tidak bisa dibuka (mungkin belum terpasang).")
        return True

    def handle_widgets(self, text):
        """Kembalikan True bila `text` adalah perintah pengingat/widget yang sudah ditangani."""
        if self.assistant_try(text):
            return True
        mgr = getattr(self.mascot, "widgets", None)
        life = getattr(self.mascot, "life", None)
        if mgr is None and life is None:
            return False
        ack = random.choice(self.mascot.cfg.get("command_ack") or ["Siap!"])
        rem = reminders.parse_reminder(text) if mgr is not None else None
        if rem:
            seconds, label = rem
            mgr.add_reminder(seconds, label)
            what = f" untuk {label}" if label else ""
            self.local_reply(text, f"{ack} Kuingatkan{what} {reminders.format_duration(seconds)} lagi ⏰")
            return True
        app_ctx = getattr(self.mascot, "app_ctx", None)
        if app_ctx is not None:                              # semua pengaturan jendela Pengaturan juga bisa lewat chat
            sc = setting_commands.parse_setting_command(text)
            if sc:
                import setting_exec
                self.local_reply(text, f"{ack} " + setting_exec.run(app_ctx, sc))
                return True
        if life is not None:
            lc = life_commands.parse_life_command(text, [self.mascot.cfg["name"]] + self.mascot.friend_names())
            if lc:
                pre = "" if lc[0] == "sorry" else f"{ack} "
                self.local_reply(text, pre + (life.execute(self.mascot, lc) or ""))
                return True
        cmds = widget_commands.parse_widget_command(text) if mgr is not None else []
        if cmds:
            msgs = [mgr.act(k, a) for k, a in cmds]
            self.local_reply(text, f"{ack} " + " ".join(m for m in msgs if m))
            return True
        return False

    def _worker(self, messages):
        try:
            reply = self.client.chat(messages)
            self.reply_ready.emit(reply, False)
        except ChatError as e:
            self.reply_ready.emit(str(e), True)
        except Exception:  # jangan pernah membiarkan thread mati diam-diam
            self.reply_ready.emit("Terjadi galat tak terduga.", True)

    def on_reply(self, text, is_error):
        self.set_busy(False)
        if is_error:
            if self.history and self.history[-1]["role"] == "user":
                self.history.pop()  # pesan gagal tidak ikut jadi konteks
            if getattr(self, "last_screen", False) and "400" in text:
                text += "\n(Model ini mungkin tidak mendukung gambar. Coba model lain di chat_settings.json, mis. gpt-4o-mini atau gemini-*-flash.)"
            self.add_line("Sistem", text, "error")
            self.mascot.chat_failed()
        else:
            # 2) tag [aksi:...] dari AI: dijalankan lalu disembunyikan dari tampilan
            clean, cmds = mc.extract_tags(text, self.mascot.available_actions())
            shown = clean or random.choice(self.mascot.cfg.get("command_ack") or ["Siap!"])
            self.last_reply_text = clean or text
            if getattr(self, "_copy_hint", False):
                shown += "\n📋 Ketik “salin” untuk menyalinnya."
                self._copy_hint = False
            self.history.append({"role": "assistant", "content": text})   # simpan asli agar AI konsisten memakai tag
            self.add_line(self.name, shown)
            self.mascot.chat_replied(shown)
            self.mascot.queue_commands(cmds)

    def set_busy(self, busy):
        self.busy = busy
        self.send_btn.setEnabled(not busy)
        self._dots = 0
        self.show_typing(busy)
        if busy:
            self.dots_timer.start(380)
        else:
            self.dots_timer.stop()
        self.refresh_status()
