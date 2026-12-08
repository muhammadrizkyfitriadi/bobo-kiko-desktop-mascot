"""Jendela pengaturan tunggal (satu jendela, banyak tab). Satu contoh saja; memanggil lagi hanya memunculkannya."""
from PySide6.QtCore import QAbstractAnimation, QPropertyAnimation, QSize, Qt, QTimer
from PySide6.QtWidgets import (QBoxLayout, QFileDialog, QComboBox, QFormLayout, QFrame, QGridLayout, QGraphicsOpacityEffect, QGroupBox, QHBoxLayout, QLabel, QListWidget,
                               QLineEdit, QListWidgetItem, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

import accessories
import theme
import ui_backdrop
from settings_logic import SettingsController
from ui_kit import MascotBadge, Switch
from ui_kit import Switch as QCheckBox          # semua kotak centang tampil sebagai sakelar geser

_instance = None

# (ikon, judul, keterangan singkat, nama metode pembuat halaman)
PAGES = [
    ("🏠", "Umum", "Kebiasaan dasar maskot dan folder datamu.", "_tab_umum"),
    ("🎨", "Tampilan", "Tema, warna, bentuk sudut, huruf, dan kerapatan. Berlaku untuk pengaturan, chat, widget, gelembung, dan lirik.", "_tab_look_ui"),
    ("🐼", "Maskot", "Perasaan, ngambek, dan aksesori Bobo & Kiko.", "_tab_maskot"),
    ("💬", "Chat", "Kunci API untuk mengobrol, dan mode asisten (opsional).", "_tab_chat"),
    ("🎤", "Lirik", "Lirik lagu melayang saat musik diputar (4 gaya, bisa diganti kapan saja).", "_tab_lyrics"),
    ("👀", "Pengamat", "Maskot boleh melirik layar sesekali (mati secara bawaan).", "_tab_watch"),
    ("📷", "Kamera", "Stiker gestur, aksesori wajah, dan kamera virtual untuk rapat.", "_tab_camera"),
    ("🌀", "Mengacau", "Aksi iseng maskot di desktop (bisa dimatikan kapan saja).", "_tab_chaos"),
    ("🧩", "Widget", "Widget kecil yang menempel di desktop.", "_tab_widget"),
]


def _label(text, wrap=True):
    l = QLabel(text)
    l.setWordWrap(wrap)
    l.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return l


class SettingsWindow(QWidget):
    def __init__(self, ctx):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.setObjectName("settingsRoot")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setWindowTitle("⚙ Pengaturan maskot")
        self.ctl = SettingsController(ctx)
        self.resize(820, 600)
        self.setMinimumSize(640, 460)
        self._fade = None
        root = QBoxLayout(QBoxLayout.LeftToRight, self)
        self._root = root
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- bilah samping
        side = QFrame(); side.setObjectName("sideBar"); side.setFixedWidth(190)
        self._side = side
        sv = QVBoxLayout(side); sv.setContentsMargins(0, 14, 0, 12); sv.setSpacing(2)
        self.badge = MascotBadge(self.ctl.base)
        sv.addWidget(self.badge, alignment=Qt.AlignHCenter)
        t = QLabel("Bobo & Kiko"); t.setObjectName("sbTitle"); t.setAlignment(Qt.AlignHCenter)
        st = QLabel("Pengaturan"); st.setObjectName("sbSub"); st.setAlignment(Qt.AlignHCenter)
        sv.addWidget(t); sv.addWidget(st); sv.addSpacing(8)
        self._sb_t, self._sb_s, self._sv = t, st, sv
        self._nav_mode = None
        self.nav = QListWidget(); self.nav.setObjectName("nav")
        self.nav.setFocusPolicy(Qt.NoFocus)
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sv.addWidget(self.nav, 1)
        cl = QLabel("Warna tema"); cl.setObjectName("sbSub"); cl.setAlignment(Qt.AlignHCenter)
        self._sb_c = cl
        sv.addWidget(cl)
        sw = QHBoxLayout(); sw.setContentsMargins(10, 0, 10, 0); sw.setSpacing(5)
        self.swatches = {}
        for name, color in theme.ACCENT_THEMES.items():
            b = QPushButton("")
            b.setCheckable(True); b.setFixedSize(26, 26); b.setToolTip(name)
            b.setStyleSheet(f"QPushButton{{background:{color};border:2px solid {theme.INK};border-radius:13px;padding:0;}}"
                            f"QPushButton:hover{{border:3px solid {theme.INK};}}QPushButton:checked{{border:4px solid {theme.INK};}}")
            b.clicked.connect(lambda _=False, n=name: self._pick_color(n))
            sw.addWidget(b)
            self.swatches[name] = b
        sv.addLayout(sw)
        self._sw_row = sw
        root.addWidget(side)
        self._fill_nav("list")

        # --- isi halaman
        right = QVBoxLayout(); right.setContentsMargins(0, 0, 0, 0); right.setSpacing(0)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        foot = QHBoxLayout(); foot.setContentsMargins(16, 6, 16, 12)
        foot.addStretch(1)
        close = QPushButton("Tutup"); close.setObjectName("primary")
        close.clicked.connect(self.close)
        foot.addWidget(close)
        right.addLayout(foot)
        root.addLayout(right, 1)
        for icon, title, hint, fn in PAGES:
            self.stack.addWidget(self._wrap_page(icon, title, hint, getattr(self, fn)()))
        self.nav.currentRowChanged.connect(self._go)
        self.nav.setCurrentRow(0)
        self._set_theme(self._saved_theme(), save=False)
        self._apply_nav_mode_safe()

    # ----- tata letak menu per tema (daftar lebar | ikon | tab atas | ringkas | kanan)
    def _fill_nav(self, mode):
        row = max(0, int(self.nav.currentRow() or 0))
        self.nav.blockSignals(True)
        self.nav.clear()
        for icon, title, _hint, _fn in PAGES:
            it = QListWidgetItem(icon if mode == "rail" else (f"{icon} {title}" if mode in ("top", "compact") else f"{icon}   {title}"))
            it.setToolTip(title)
            if mode == "rail":
                it.setTextAlignment(Qt.AlignCenter)
                it.setSizeHint(QSize(60, 50))
            self.nav.addItem(it)
        self.nav.setCurrentRow(min(row, len(PAGES) - 1))
        self.nav.blockSignals(False)

    def _apply_nav_mode_safe(self):
        try:
            tk = theme.tokens(theme.theme_color(self._saved_theme()))
            mode = tk.get("nav", "list")
        except Exception:
            mode = "list"
        try:
            self._apply_nav_mode(mode)
        except Exception:
            try:
                self._apply_nav_mode("list")
            except Exception:
                pass

    def _apply_nav_mode(self, mode):
        if mode not in ("list", "rail", "top", "compact", "right"):
            mode = "list"
        if mode == self._nav_mode:
            return
        self._nav_mode = mode
        top, rail = mode == "top", mode == "rail"
        self._root.setDirection(QBoxLayout.TopToBottom if top else QBoxLayout.RightToLeft if mode == "right" else QBoxLayout.LeftToRight)
        side, nav = self._side, self.nav
        side.setMinimumSize(0, 0); side.setMaximumSize(16777215, 16777215)
        if top:
            side.setFixedHeight(84)
        elif rail:
            side.setFixedWidth(78)
        elif mode == "compact":
            side.setFixedWidth(150)
        else:
            side.setFixedWidth(190)
        full = mode in ("list", "right")
        self.badge.setVisible(full)
        self._sb_t.setVisible(full or mode == "compact")
        self._sb_s.setVisible(full)
        self._sb_c.setVisible(full)
        for b in self.swatches.values():
            b.setVisible(full)
        self._sv.setDirection(QBoxLayout.LeftToRight if top else QBoxLayout.TopToBottom)
        nav.setFlow(QListWidget.LeftToRight if top else QListWidget.TopToBottom)
        nav.setWrapping(top)
        nav.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        nav.setSpacing(2 if top else 0)
        nav.setIconSize(QSize(20, 20))
        self._fill_nav(mode)

    # ----- kerangka halaman, tema, perpindahan
    def _wrap_page(self, icon, title, hint, content):
        page = QWidget()
        pv = QVBoxLayout(page); pv.setContentsMargins(20, 16, 20, 0); pv.setSpacing(6)
        top = QFrame(); top.setObjectName("topBar")
        tv = QVBoxLayout(top); tv.setContentsMargins(0, 0, 0, 8); tv.setSpacing(0)
        ttl = QLabel(f"{icon}  {title}"); ttl.setObjectName("pageTitle")
        hnt = QLabel(hint); hnt.setObjectName("hint"); hnt.setWordWrap(True)
        tv.addWidget(ttl); tv.addWidget(hnt)
        pv.addWidget(top)
        if isinstance(content, QScrollArea):             # panel kamera sudah punya gulir sendiri
            pv.addWidget(content, 1)
        else:
            sc = QScrollArea(); sc.setWidgetResizable(True)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            sc.setWidget(content)
            pv.addWidget(sc, 1)
        return page

    def _go(self, i):
        if i < 0:
            return
        self.stack.setCurrentIndex(i)
        page = self.stack.currentWidget()
        ms = theme.tokens().get("fade_ms", 220)
        if ms <= 0:                                       # tema pixel: pindah halaman seketika
            return
        try:                                              # fade-in halus; kegagalan efek tidak boleh mengganggu navigasi
            eff = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(eff)
            anim = QPropertyAnimation(eff, b"opacity", self)
            anim.setDuration(ms); anim.setStartValue(0.0); anim.setEndValue(1.0)
            anim.finished.connect(lambda p=page: p.setGraphicsEffect(None))
            self._fade = anim
            anim.start()
        except Exception:
            pass

    def paintEvent(self, _):
        """Latar & hiasan sesuai tema (titik/hati, kaca berpendar, garis pindai, bintang)."""
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        if not hasattr(self, "_bd"):
            self._bd = ui_backdrop.BackdropCache()
        self._bd.draw(self, p, theme.theme_color(self._saved_theme()))
        p.end()

    def reapply_theme(self):
        """Dipanggil ui_manager saat tema/gaya berganti (dari mana pun: halaman Tampilan, chat, ...)."""
        self._set_theme(self._saved_theme(), save=False)
        self._apply_nav_mode_safe()

    def _pick_color(self, name):
        if self.ctl.ui is not None:
            self.ctl.ui.set_preset(name)               # simpan + terapkan ke semua jendela
        self._set_theme(name)
        self._sync_ui()

    # ----- tab Tampilan (tema)
    def _tab_look_ui(self):
        import ui_themes as ut
        w = QWidget(); v = QVBoxLayout(w)
        g = QGroupBox("Tema"); gv = QVBoxLayout(g)
        grid = QGridLayout(); grid.setSpacing(8)
        self.style_btns = {}
        for i, key in enumerate(ut.STYLES):
            b = QPushButton(f"{ut.STYLE_LABEL[key]}\n{ut.STYLE_INFO[key]}")
            b.setCheckable(True); b.setMinimumHeight(74)
            b.setStyleSheet(self._style_card_qss(key))
            b.clicked.connect(lambda _=False, k=key: self._pick_style(k))
            grid.addWidget(b, i // 2, i % 2)
            self.style_btns[key] = b
        gv.addLayout(grid)
        gv.addWidget(_label("Tema mengubah bentuk, garis, huruf, dan suasana — bukan hanya warna. Tema lain akan ditambah di pembaruan berikutnya."))
        v.addWidget(g)

        g2 = QGroupBox("Warna aksen"); g2v = QVBoxLayout(g2)
        row = QHBoxLayout()
        self.look_swatches = {}
        for name, color in theme.ACCENT_THEMES.items():
            b = QPushButton(name); b.setCheckable(True)
            b.setStyleSheet(f"QPushButton{{background:{color};color:#20202a;border:2px solid #20202a;border-radius:11px;padding:5px 10px;}}"
                            f"QPushButton:checked{{border:4px solid #20202a;font-weight:bold;}}")
            b.clicked.connect(lambda _=False, n=name: self._pick_color(n))
            row.addWidget(b)
            self.look_swatches[name] = b
        g2v.addLayout(row)
        self.btn_maskot_acc = QPushButton("🐼  Ikuti warna tiap maskot (Bobo hijau, Kiko merah muda)")
        self.btn_maskot_acc.clicked.connect(lambda: (self.ctl.ui.use_mascot_accent() if self.ctl.ui else None, self._sync_ui()))
        g2v.addWidget(self.btn_maskot_acc)
        g2v.addWidget(_label("Memilih warna di atas langsung dipakai di semua jendela: pengaturan, chat, widget, dan gelembung."))
        v.addWidget(g2)

        g3 = QGroupBox("Bentuk & huruf"); f = QFormLayout(); g3.setLayout(f)
        self.cmb_round = QComboBox()
        for r in ut.ROUNDS:
            self.cmb_round.addItem(ut.ROUND_LABEL[r], r)
        self.cmb_round.currentIndexChanged.connect(lambda i: self._ui_do("set_round", self.cmb_round.itemData(i)) if i >= 0 else None)
        self.cmb_ufont = QComboBox()
        for n in ut.FONTS:
            self.cmb_ufont.addItem("Sesuai tema" if n == "tema" else n, n)
        self.cmb_ufont.currentIndexChanged.connect(lambda i: self._ui_do("set_font", self.cmb_ufont.itemData(i)) if i >= 0 else None)
        self.cmb_dens = QComboBox()
        for n, lab in (("normal", "Normal"), ("lega", "Lega"), ("padat", "Padat")):
            self.cmb_dens.addItem(lab, n)
        self.cmb_dens.currentIndexChanged.connect(lambda i: self._ui_do("set_density", self.cmb_dens.itemData(i)) if i >= 0 else None)
        self.sp_usize = QSpinBox(); self.sp_usize.setRange(-2, 4)
        self.sp_usize.editingFinished.connect(lambda: self._ui_do("set_size", self.sp_usize.value()))
        f.addRow("Bentuk sudut", self.cmb_round)
        f.addRow("Jenis huruf", self.cmb_ufont)
        f.addRow("Kerapatan", self.cmb_dens)
        f.addRow("Ukuran teks (+/-)", self.sp_usize)
        v.addWidget(g3)

        g4 = QGroupBox("Contoh langsung"); g4v = QVBoxLayout(g4)
        r1 = QHBoxLayout()
        b1 = QPushButton("Tombol biasa"); b2 = QPushButton("Tombol utama"); b2.setObjectName("primary")
        r1.addWidget(b1); r1.addWidget(b2)
        g4v.addLayout(r1)
        le = QLineEdit(); le.setPlaceholderText("Kolom isian…"); g4v.addWidget(le)
        sw = QCheckBox("Sakelar contoh"); sw.setChecked(True); g4v.addWidget(sw)
        pb = QProgressBar(); pb.setValue(62); g4v.addWidget(pb)
        v.addWidget(g4)
        rb = QPushButton("↺  Kembalikan tampilan ke bawaan")
        rb.clicked.connect(lambda: self._ui_do("reset"))
        v.addWidget(rb)
        v.addStretch(1)
        return w

    def _style_card_qss(self, key):
        """Kartu tema selalu tampil dengan gaya temanya sendiri (pratinjau), apa pun tema yang aktif."""
        import ui_themes as ut
        t = ut.build(key, theme.theme_color(theme.ui()["preset"]))
        pt = t["paint"]
        bw = max(1, t["bw"])
        extra = "border-bottom-width:5px;border-right-width:5px;" if key == "pixel" else ""
        style_ = "dashed" if key in ("kertas", "kawaii") else "solid"
        return (f"QPushButton{{background:{pt['fill']};color:{pt['text']};border:{bw}px {style_} {pt['line']};"
                f"border-radius:{t['r_l']}px;padding:8px 10px;text-align:left;font-family:{t['font']};{extra}}}"
                f"QPushButton:hover{{background:{t['accent_light']};}}"
                f"QPushButton:checked{{border:{bw + 2}px solid {t['accent_dark']};background:{t['accent_light']};font-weight:bold;}}")

    def _pick_style(self, key):
        self._ui_do("set_style", key)

    def _ui_do(self, fn, *args):
        if self.ctl.ui is None:
            return
        getattr(self.ctl.ui, fn)(*args)
        self.reapply_theme()
        self._sync_ui()

    def _sync_ui(self):
        u = self.ctl.ui
        if u is None or not hasattr(self, "style_btns"):
            return
        for k, b in self.style_btns.items():
            b.blockSignals(True); b.setChecked(k == u.style()); b.setStyleSheet(self._style_card_qss(k)); b.blockSignals(False)
        for n, b in self.look_swatches.items():
            b.blockSignals(True); b.setChecked(u.mode() == "seragam" and n == u.preset()); b.blockSignals(False)
        for cb, val in ((self.cmb_round, u.round()), (self.cmb_ufont, u.font()), (self.cmb_dens, u.density())):
            cb.blockSignals(True); cb.setCurrentIndex(max(0, cb.findData(val))); cb.blockSignals(False)
        self.sp_usize.blockSignals(True); self.sp_usize.setValue(u.size()); self.sp_usize.blockSignals(False)

    def _saved_theme(self):
        s = self.ctl.settings
        name = s.get("ui_theme") if s else None
        return name if name in theme.ACCENT_THEMES else theme.DEFAULT_THEME

    def _set_theme(self, name, save=True):
        color = theme.theme_color(name)
        Switch.ACCENT = color
        self.setStyleSheet(theme.settings_qss(color))
        for n, b in self.swatches.items():
            b.setChecked(n == name)
        for sw in self.findChildren(Switch):
            sw.update()
        if save and self.ctl.settings:
            self.ctl.settings.set("ui_theme", name)

    # ----- tab Umum
    def _tab_umum(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.cb_auto = QCheckBox("Jalankan maskot otomatis saat Windows menyala")
        self.cb_auto.toggled.connect(self._on_autostart)
        v.addWidget(self.cb_auto)
        self.lbl_auto = _label("")
        v.addWidget(self.lbl_auto)
        self.cb_act = QCheckBox("Bereaksi pada jam & aktivitas (menyapa, ingatkan istirahat, mengantuk malam)")
        self.cb_act.toggled.connect(lambda on: self.ctl.set_pref("activity_reactions", on))
        self.cb_chat = QCheckBox("Celotehan spontan sesuai suasana hati")
        self.cb_chat.toggled.connect(lambda on: self.ctl.set_pref("mood_chatter", on))
        v.addWidget(self.cb_act); v.addWidget(self.cb_chat)
        v.addWidget(_label(f"Folder data & pengaturan:\n{self.ctl.base}"))
        v.addStretch(1)
        return w

    def _on_autostart(self, on):
        ok, msg = self.ctl.set_autostart(on)
        self.lbl_auto.setText(msg)
        if not ok:
            self.cb_auto.blockSignals(True)
            self.cb_auto.setChecked(self.ctl.autostart_on())
            self.cb_auto.blockSignals(False)

    # ----- tab Maskot
    def _tab_maskot(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.m_boxes = {}
        gm = QGroupBox("Cara bergerak"); gmv = QVBoxLayout(gm)
        self.cb_float = QCheckBox("☁  Boleh melayang & berkeliling di layar")
        self.cb_float.toggled.connect(lambda on: self.lbl_float.setText(self.ctl.set_float(on)))
        gmv.addWidget(self.cb_float)
        self.lbl_float = _label("")
        gmv.addWidget(self.lbl_float)
        gmv.addWidget(_label("Dimatikan: maskot hanya berjalan di bawah layar (di atas taskbar), tidak terbang, dan hanya mengikuti kursor sepanjang bawah layar."))
        v.addWidget(gm)
        tg = QGroupBox("Perasaan & ngambek"); tv = QVBoxLayout(tg)
        self.cb_temper = QCheckBox("Maskot bisa kesal kalau lama dicuekin (saat kamu aktif di PC)")
        self.cb_temper.toggled.connect(lambda on: self.ctl.set_pref("temper_enabled", on))
        self.cb_refuse = QCheckBox("Saat marah, kadang menolak perintah gerak (maks 2x berturut-turut)")
        self.cb_refuse.toggled.connect(lambda on: self.ctl.set_pref("temper_refuse", on))
        self.cmb_level = QComboBox()
        self.cmb_level.addItems(["Sabar", "Normal", "Baperan"])
        self.cmb_level.currentIndexChanged.connect(lambda i: self.ctl.set_temper_level(i + 1))
        lv = QHBoxLayout(); lv.addWidget(QLabel("Tingkat baper:")); lv.addWidget(self.cmb_level); lv.addStretch(1)
        tv.addWidget(self.cb_temper); tv.addWidget(self.cb_refuse); tv.addLayout(lv)
        tv.addWidget(_label("Makin kesal, aksi mengacau jadi lebih sering (hanya bila Mode mengacau sudah kamu aktifkan; maks ×2,5). "
                            "Mengobrol, bermain, memberi makan, atau mengetik \"maaf\" membuatnya luluh."))
        v.addWidget(tg)
        for row in self.ctl.mascot_rows():
            name = row["name"]
            g = QGroupBox(name); gv = QVBoxLayout(g)
            cb_vis = QCheckBox("Tampilkan di layar")
            cb_vis.toggled.connect(lambda on, n=name: self.ctl.set_visible(n, on))
            lbl = _label("")
            gv.addWidget(cb_vis); gv.addWidget(lbl)
            items = {}
            hl = QHBoxLayout()
            for key, label in accessories.ITEMS.items():
                cb = QCheckBox(label)
                cb.toggled.connect(lambda on, n=name, k=key: self.ctl.toggle_item(n, k, on) or self.refresh())
                items[key] = cb
                hl.addWidget(cb)
            gv.addLayout(hl)
            btn = QPushButton("Atur ulang suasana hati & kedekatan")
            btn.clicked.connect(lambda _=False, n=name: self._reset(n))
            gv.addWidget(btn)
            v.addWidget(g)
            self.m_boxes[name] = (cb_vis, lbl, items)
        v.addStretch(1)
        return w

    def _reset(self, name):
        r = QMessageBox.question(self, "Atur ulang", f"Atur ulang suasana hati, kedekatan, dan aksesori {name}?",
                                 QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if r == QMessageBox.Yes:
            self.ctl.reset_mood(name)
            self.refresh()

    # ----- tab Chat
    def _tab_chat(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.lbl_key = _label("")
        btn = QPushButton("🔑  Masukkan / ganti API key...")
        btn.clicked.connect(lambda: (self.ctl.choose_key(), self.refresh()))
        v.addWidget(self.lbl_key); v.addWidget(btn)
        v.addWidget(_label("Kunci disimpan sebagai teks biasa di chat_settings.json. Jangan bagikan file itu."))
        import assistant_control
        self.asst = assistant_control.AssistantControl(self.ctl.settings)
        g = QGroupBox("Mode asisten"); gv = QVBoxLayout(g)
        self.cb_asst = QCheckBox("🧑‍💼  Aktifkan mode asisten (mati secara bawaan)")
        self.cb_asst.toggled.connect(self._on_asst)
        gv.addWidget(self.cb_asst)
        self.cb_asst_confirm = QCheckBox("Tanya dulu sebelum membuka aplikasi/situs")
        self.cb_asst_confirm.toggled.connect(lambda on: self.lbl_asst.setText(self.asst.set_confirm_open(on)))
        gv.addWidget(self.cb_asst_confirm)
        self.lbl_asst = _label("")
        gv.addWidget(self.lbl_asst)
        gv.addWidget(_label("Setelah aktif, lewat chat: “rangkum layarku”, “buatkan email …”, “catat beli susu”, “tanya berkas” (pilih .txt/.docx/.pdf), "
                            "“buka youtube”, “salin”. Maskot tidak pernah mengklik atau mengetik di aplikasi lain."))
        v.addWidget(g)
        v.addStretch(1)
        return w

    def _on_asst(self, on):
        import assistant_logic as al
        consent = False
        if on and not self.asst.consented():
            r = QMessageBox.question(self, "Mode asisten", al.CONSENT_TEXT, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            consent = r == QMessageBox.Yes
        ok, msg = self.asst.set_enabled(on, consent)
        self.lbl_asst.setText(msg)
        if on and not ok:
            self.cb_asst.blockSignals(True); self.cb_asst.setChecked(False); self.cb_asst.blockSignals(False)

    # ----- tab Kamera (stiker gestur + kamera virtual)
    def _tab_camera(self):
        self.cam_panel = None
        cam = self.ctl.ctx.get("camera")
        if cam is None:
            w = QWidget(); v = QVBoxLayout(w)
            err = self.ctl.ctx.get("camera_error") or "alasan tidak diketahui"
            v.addWidget(_label("Fitur kamera gagal dimuat.\n\nAlasan: " + str(err) + "\n\nRincian lengkap ada di error.log."))
            v.addStretch(1)
            return w
        from camera_panel import CameraPanel
        self.cam_panel = CameraPanel(cam)
        return self.cam_panel

    # ----- tab Lirik
    def _tab_lyrics(self):
        import lyrics_fx as fx
        w = QWidget(); v = QVBoxLayout(w)
        svc = self.ctl.lyrics
        self.ly = svc.control if svc is not None else None
        if self.ly is None:
            v.addWidget(_label("Fitur lirik tidak tersedia."))
            v.addStretch(1)
            return w
        self.cb_ly = QCheckBox("🎤  Tampilkan lirik melayang saat musik diputar")
        self.cb_ly.toggled.connect(lambda on: self.ly.set_enabled(on))
        v.addWidget(self.cb_ly)
        g = QGroupBox("Gaya tampilan"); gv = QVBoxLayout(g)
        self.cmb_ly = QComboBox()
        for st in fx.STYLES:
            self.cmb_ly.addItem(fx.STYLE_LABEL[st], st)
        self.cmb_ly.currentIndexChanged.connect(lambda i: self.ly.set_style(self.cmb_ly.itemData(i)) if i >= 0 else None)
        gv.addWidget(self.cmb_ly)
        self.lbl_ly_desc = _label("")
        gv.addWidget(self.lbl_ly_desc)
        f = QFormLayout()
        self.sp_ly_size = QSpinBox(); self.sp_ly_size.setRange(12, 48); self.sp_ly_size.setSuffix(" pt")
        self.sp_ly_size.editingFinished.connect(lambda: self.ly.set_size(self.sp_ly_size.value()))
        self.sp_ly_off = QSpinBox(); self.sp_ly_off.setRange(-5000, 5000); self.sp_ly_off.setSingleStep(100); self.sp_ly_off.setSuffix(" ms")
        self.sp_ly_off.editingFinished.connect(lambda: self.ly.set_offset(self.sp_ly_off.value()))
        f.addRow("Ukuran huruf", self.sp_ly_size)
        f.addRow("Geser waktu (+ lebih cepat)", self.sp_ly_off)
        gv.addLayout(f)
        v.addWidget(g)
        row = QHBoxLayout()
        b1 = QPushButton("🎤  Uji tampilan"); b1.setObjectName("primary"); b1.clicked.connect(lambda: self.ly.test())
        b2 = QPushButton("🗑  Kosongkan cache lirik"); b2.clicked.connect(lambda: self.lbl_ly_status.setText(self.ly.clear_cache()))
        row.addWidget(b1); row.addWidget(b2)
        v.addLayout(row)
        self.btn_winsdk = QPushButton("📦  Pasang dukungan posisi lagu (akurat)")
        self.btn_winsdk.clicked.connect(lambda: self.lbl_ly_status.setText(self.ly.install_winsdk()))
        v.addWidget(self.btn_winsdk)
        self.lbl_ly_status = _label("")
        v.addWidget(self.lbl_ly_status)
        self._look_block(v)
        self._yt_block(v)
        self._asr_block(v)
        self._manual_block(v)
        v.addWidget(_label("Lirik dicari di lrclib.net memakai judul & artis lagu yang sedang diputar (hanya itu yang dikirim), "
                           "lalu disimpan di komputermu. Tanpa dukungan posisi lagu, waktu lirik hanya perkiraan."))
        v.addStretch(1)
        self.ly_timer = QTimer(self)
        self.ly_timer.timeout.connect(self._refresh_lyrics)
        return w

    def _look_block(self, v):
        import lyrics_fx as fx
        import lyrics_look as lk
        g = QGroupBox("Posisi lirik"); gv = QVBoxLayout(g)
        self.pos_btns = {}
        grid = QGridLayout(); grid.setSpacing(4)
        cells = {"atas-kiri": (0, 0), "atas": (0, 1), "atas-kanan": (0, 2), "kiri": (1, 0), "tengah": (1, 1), "kanan": (1, 2),
                 "bawah-kiri": (2, 0), "bawah": (2, 1), "bawah-kanan": (2, 2)}
        for key, (r, c) in cells.items():
            b = QPushButton(fx.POS_LABEL[key]); b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self._set_pos(k))
            grid.addWidget(b, r, c)
            self.pos_btns[key] = b
        gv.addLayout(grid)
        b = QPushButton(fx.POS_LABEL["otomatis"]); b.setCheckable(True)
        b.clicked.connect(lambda _=False: self._set_pos("otomatis"))
        self.pos_btns["otomatis"] = b
        gv.addWidget(b)
        f = QFormLayout()
        self.sp_margin = QSpinBox(); self.sp_margin.setRange(0, 400); self.sp_margin.setSingleStep(10); self.sp_margin.setSuffix(" px")
        self.sp_margin.editingFinished.connect(lambda: self.ly.set_margin(self.sp_margin.value()))
        f.addRow("Jarak dari tepi layar", self.sp_margin)
        gv.addLayout(f)
        gv.addWidget(_label("Berlaku untuk gaya asap, karaoke, dan melintas. Gaya 'mulut' selalu mengikuti mulut maskot."))
        v.addWidget(g)
        g2 = QGroupBox("Tampilan huruf"); g2v = QVBoxLayout(g2)
        f2 = QFormLayout()
        self.cmb_font = QComboBox()
        for n in lk.FONTS:
            self.cmb_font.addItem(n, n)
        self.cmb_font.currentIndexChanged.connect(lambda i: self.ly.set_font(self.cmb_font.itemData(i)) if i >= 0 else None)
        self.cmb_color = QComboBox()
        for n in lk.COLORS:
            self.cmb_color.addItem("Otomatis (warna maskot)" if n == lk.AUTO else n.capitalize(), n)
        self.cmb_color.currentIndexChanged.connect(lambda i: self.ly.set_color(self.cmb_color.itemData(i)) if i >= 0 else None)
        self.sp_outline = QSpinBox(); self.sp_outline.setRange(0, 10)
        self.sp_outline.editingFinished.connect(lambda: self.ly.set_outline(self.sp_outline.value()))
        self.sp_opacity = QSpinBox(); self.sp_opacity.setRange(30, 100); self.sp_opacity.setSingleStep(5); self.sp_opacity.setSuffix(" %")
        self.sp_opacity.editingFinished.connect(lambda: self.ly.set_opacity(self.sp_opacity.value()))
        f2.addRow("Jenis huruf", self.cmb_font)
        f2.addRow("Warna", self.cmb_color)
        f2.addRow("Garis tepi huruf", self.sp_outline)
        f2.addRow("Kepekatan", self.sp_opacity)
        g2v.addLayout(f2)
        self.cb_bold = QCheckBox("Huruf tebal")
        self.cb_bold.toggled.connect(lambda on: self.ly.set_bold(on))
        self.cb_bg = QCheckBox("Latar kotak gelap di belakang lirik (lebih mudah dibaca)")
        self.cb_bg.toggled.connect(lambda on: self.ly.set_bg(on))
        g2v.addWidget(self.cb_bold); g2v.addWidget(self.cb_bg)
        rb = QPushButton("↺  Kembalikan posisi & huruf ke bawaan")
        rb.clicked.connect(lambda: (self.ly.reset_look(), self.refresh()))
        g2v.addWidget(rb)
        v.addWidget(g2)

    def _set_pos(self, key):
        self.ly.set_pos(key)
        self._sync_pos()

    def _sync_pos(self):
        cur = self.ly.pos()
        for k, b in self.pos_btns.items():
            b.blockSignals(True); b.setChecked(k == cur); b.blockSignals(False)

    def _yt_block(self, v):
        g = QGroupBox("Subtitle YouTube (cadangan bila lirik online tidak ada)"); gv = QVBoxLayout(g)
        self.cb_yt = QCheckBox("📺  Pakai subtitle video YouTube sebagai lirik")
        self.cb_yt.toggled.connect(lambda on: self.lbl_yt.setText(self.ly.set_yt_enabled(on)))
        gv.addWidget(self.cb_yt)
        self.btn_yt_install = QPushButton("📦  Pasang paket subtitle YouTube")
        self.btn_yt_install.clicked.connect(lambda: self.lbl_yt.setText(self.ly.install_yt()))
        gv.addWidget(self.btn_yt_install)
        self.lbl_yt = _label("")
        gv.addWidget(self.lbl_yt)
        gv.addWidget(_label("Alamat tab browser yang sedang memutar lagu dibaca di komputermu untuk menemukan videonya (bila gagal, judul & artis "
                            "dicari di youtube.com dan durasinya dicocokkan). Lalu subtitle video itu diambil dari YouTube. "
                            "Subtitle manual diutamakan daripada otomatis."))
        v.addWidget(g)

    def _manual_block(self, v):
        g = QGroupBox("Lirik manual (untuk lagu yang sedang diputar)"); gv = QVBoxLayout(g)
        self.lbl_man = _label("")
        gv.addWidget(self.lbl_man)
        self.txt_man = QPlainTextEdit()
        self.txt_man.setPlaceholderText("Tempel lirik di sini. Boleh berstempel waktu ([00:12.50] baris) atau teks biasa (waktunya diperkirakan).")
        self.txt_man.setMinimumHeight(110)
        gv.addWidget(self.txt_man)
        row = QHBoxLayout()
        b1 = QPushButton("✔  Pakai untuk lagu ini"); b1.setObjectName("primary"); b1.clicked.connect(self._man_apply)
        b2 = QPushButton("📂  Pilih berkas .lrc / .txt…"); b2.clicked.connect(self._man_pick)
        b3 = QPushButton("🗑  Hapus lirik manual lagu ini"); b3.clicked.connect(self._man_remove)
        for b in (b1, b2, b3):
            row.addWidget(b)
        gv.addLayout(row)
        gv.addWidget(_label("Lirik manual selalu diutamakan daripada pencarian online, subtitle YouTube, dan pengenalan suara, dan tidak ikut terhapus "
                            "saat cache lirik dikosongkan. Tersimpan di komputermu saja."))
        v.addWidget(g)

    def _man_apply(self):
        self.lbl_man.setText(self.ly.manual_text(self.txt_man.toPlainText() or ""))

    def _man_pick(self):
        path, _f = QFileDialog.getOpenFileName(self, "Pilih berkas lirik", "", "Lirik (*.lrc *.txt)")
        if path:
            self.lbl_man.setText(self.ly.manual_file(path))

    def _man_remove(self):
        self.lbl_man.setText(self.ly.manual_remove())

    def _asr_block(self, v):
        import asr_logic as al
        g = QGroupBox("Pengenalan suara (cadangan bila lirik online tidak ada)"); gv = QVBoxLayout(g)
        self.cb_asr = QCheckBox("🎧  Buat lirik sendiri dari suara lagu (model lokal, tanpa internet)")
        self.cb_asr.toggled.connect(self._on_asr)
        gv.addWidget(self.cb_asr)
        f = QFormLayout()
        self.cmb_asr_model = QComboBox()
        for m in al.MODELS:
            self.cmb_asr_model.addItem(f"{m} — {al.MODEL_INFO[m]}", m)
        self.cmb_asr_model.currentIndexChanged.connect(lambda i: self.ly.set_asr_model(self.cmb_asr_model.itemData(i)) if i >= 0 else None)
        self.cmb_asr_lang = QComboBox()
        for code, name in al.LANGS.items():
            self.cmb_asr_lang.addItem(name, code)
        self.cmb_asr_lang.currentIndexChanged.connect(lambda i: self.ly.set_asr_lang(self.cmb_asr_lang.itemData(i)) if i >= 0 else None)
        f.addRow("Model", self.cmb_asr_model)
        f.addRow("Bahasa lagu", self.cmb_asr_lang)
        gv.addLayout(f)
        self.cb_asr_always = QCheckBox("Selalu pakai (walau lirik online ditemukan)")
        self.cb_asr_always.toggled.connect(lambda on: self.ly.set_asr_always(on))
        gv.addWidget(self.cb_asr_always)
        self.btn_asr_install = QPushButton("📦  Pasang paket pengenalan suara")
        self.btn_asr_install.clicked.connect(lambda: self.lbl_asr.setText(self.ly.install_asr()))
        gv.addWidget(self.btn_asr_install)
        self.lbl_asr = _label("")
        gv.addWidget(self.lbl_asr)
        gv.addWidget(_label("Lirik muncul sekitar 5–8 detik setelah dinyanyikan (seperti subtitle langsung). Suara diproses di komputermu, "
                            "tidak dikirim ke internet dan tidak disimpan. Model diunduh sekali saat pertama dipakai."))
        v.addWidget(g)

    def _on_asr(self, on):
        import asr_logic as al
        consent = False
        if on and not self.ly.asr_consented():
            r = QMessageBox.question(self, "Pengenalan suara", al.CONSENT_TEXT, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            consent = r == QMessageBox.Yes
        ok, msg = self.ly.set_asr_enabled(on, consent)
        self.lbl_asr.setText(msg)
        if ok != on and on:
            self.cb_asr.blockSignals(True); self.cb_asr.setChecked(False); self.cb_asr.blockSignals(False)

    def _refresh_lyrics(self):
        if getattr(self, "ly", None) is None:
            return
        try:
            self.lbl_man.setText(self.ly.manual_info())
        except Exception:
            pass
        import time as _t
        svc = self.ctl.lyrics
        try:
            import yt_source
            miss = yt_source.missing_packages()
            by = getattr(svc, "yt_installing", False)
            msg = getattr(svc, "yt_install_msg", "") if (by or _t.monotonic() < getattr(svc, "yt_install_until", 0.0)) else ""
            self.lbl_yt.setText(msg or ("Paket belum terpasang: " + ", ".join(miss) if miss else "Siap."))
            self.btn_yt_install.setVisible(bool(miss))
            self.btn_yt_install.setEnabled(not by)
        except Exception:
            pass
        busy_a = getattr(svc, "asr_installing", False)
        show_a = busy_a or _t.monotonic() < getattr(svc, "asr_install_until", 0.0)
        am = getattr(svc, "asr_install_msg", "") if show_a else ""
        self.lbl_asr.setText((am + "\n" if am else "") + self.ly.asr_status())
        self.btn_asr_install.setEnabled(not busy_a)
        try:
            import asr_worker
            self.btn_asr_install.setVisible(bool(asr_worker.missing_packages()))
        except Exception:
            pass
        import lyrics_fx as fx
        import media_control
        svc = self.ctl.lyrics
        self.lbl_ly_desc.setText({"mulut": "Baris lirik keluar dari mulut Bobo/Kiko dan melayang naik; berduet bergantian bila keduanya tampil.",
                                  "asap": "Lirik mengepul naik dari widget musik (atau dari pojok kiri bawah bila widget tidak dibuka).",
                                  "karaoke": "Pita di bawah layar; kata yang sudah dinyanyikan berubah warna.",
                                  "melintas": "Lirik meluncur dari kanan ke kiri layar, tiap baris di jalur berbeda."}.get(self.ly.style(), ""))
        import time
        busy = getattr(svc, "installing", False)
        showing = busy or time.monotonic() < getattr(svc, "install_until", 0.0)
        msg = getattr(svc, "install_msg", "") if showing else ""
        self.lbl_ly_status.setText((msg + "\n" if msg else "") + self.ly.status())
        self.btn_winsdk.setVisible(media_control.IS_WIN and not media_control.smtc_available())
        self.btn_winsdk.setEnabled(not busy)

    # ----- tab Pengamat layar & ingatan
    def _tab_watch(self):
        w = QWidget(); v = QVBoxLayout(w)
        if not self.ctl.watch_available():
            v.addWidget(_label("Pengamat layar tidak tersedia."))
            v.addStretch(1)
            self.cb_watch = None
            return w
        self.cb_watch = QCheckBox("👀  Izinkan maskot melirik layarku sesekali & mengingat apa yang kukerjakan")
        self.cb_watch.toggled.connect(self._on_watch)
        v.addWidget(self.cb_watch)
        self.lbl_watch = _label("Mati secara default. Screenshot dikirim ke API chat; gambar tidak disimpan, hanya catatan teks singkat.")
        v.addWidget(self.lbl_watch)
        f = QFormLayout()
        self.sp_wmin = QSpinBox(); self.sp_wmin.setRange(3, 240); self.sp_wmin.setSuffix(" menit")
        self.sp_wcap = QSpinBox(); self.sp_wcap.setRange(1, 200); self.sp_wcap.setSuffix(" kali")
        for sp in (self.sp_wmin, self.sp_wcap):
            sp.editingFinished.connect(self._on_watch_numbers)
        f.addRow("Rata-rata jeda lirikan", self.sp_wmin)
        f.addRow("Batas per hari", self.sp_wcap)
        v.addLayout(f)
        now = QPushButton("👀  Lirik sekarang")
        now.clicked.connect(lambda: self.lbl_watch.setText(self.ctl.watch_now()))
        v.addWidget(now)
        g = QGroupBox("Yang diingat (terbaru di atas)"); gv = QVBoxLayout(g)
        self.mem_list = QListWidget()
        gv.addWidget(self.mem_list)
        hl = QHBoxLayout()
        b1 = QPushButton("Hapus yang dipilih"); b1.clicked.connect(self._forget_selected)
        b2 = QPushButton("Hapus semua"); b2.clicked.connect(self._forget_all)
        b3 = QPushButton("Segarkan"); b3.clicked.connect(self.refresh)
        for b in (b1, b2, b3):
            hl.addWidget(b)
        gv.addLayout(hl)
        v.addWidget(g)
        return w

    def _on_watch(self, on):
        consent = False
        if on and not self.ctl.watch_consented():
            r = QMessageBox.question(self, "Pengamat layar", self.ctl.consent_text(),
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            consent = r == QMessageBox.Yes
        state, msg = self.ctl.set_watch_enabled(on, consent)
        self.lbl_watch.setText(msg)
        if state != on:
            self.cb_watch.blockSignals(True); self.cb_watch.setChecked(state); self.cb_watch.blockSignals(False)

    def _on_watch_numbers(self):
        self.ctl.set_watch_numbers(self.sp_wmin.value(), self.sp_wcap.value())

    def _forget_selected(self):
        row = self.mem_list.currentRow()
        if row >= 0:
            it = self.mem_list.item(row)
            self.ctl.forget_index(it.data(Qt.UserRole))
            self.refresh()

    def _forget_all(self):
        r = QMessageBox.question(self, "Hapus ingatan", "Hapus semua catatan yang diingat maskot?",
                                 QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if r == QMessageBox.Yes:
            self.ctl.forget_all()
            self.refresh()

    # ----- tab Mengacau
    def _tab_chaos(self):
        w = QWidget(); v = QVBoxLayout(w)
        if not self.ctl.chaos_available():
            v.addWidget(_label("Mode mengacau tidak tersedia."))
            v.addStretch(1)
            self.cb_chaos = None
            self.chaos_boxes = {}
            return w
        self.cb_chaos = QCheckBox("🌀  Izinkan maskot mengacau desktop")
        self.cb_chaos.toggled.connect(self._on_chaos)
        v.addWidget(self.cb_chaos)
        self.lbl_chaos = _label("")
        v.addWidget(self.lbl_chaos)
        g = QGroupBox("Jenis aksi"); gv = QVBoxLayout(g)
        self.chaos_boxes = {}
        for key, label, _on in self.ctl.chaos_modes():
            cb = QCheckBox(label)
            cb.toggled.connect(lambda on, k=key: self.ctl.set_chaos_mode(k, on))
            gv.addWidget(cb)
            self.chaos_boxes[key] = cb
        v.addWidget(g)
        f = QFormLayout()
        self.sp_lo = QSpinBox(); self.sp_hi = QSpinBox()
        for s in (self.sp_lo, self.sp_hi):
            s.setRange(15, 3600); s.setSuffix(" dtk")
            s.editingFinished.connect(self._on_interval)
        f.addRow("Jeda minimum", self.sp_lo)
        f.addRow("Jeda maksimum", self.sp_hi)
        v.addLayout(f)
        stop = QPushButton("⏹  Hentikan aksi sekarang")
        stop.clicked.connect(self.ctl.stop_chaos)
        v.addWidget(stop)
        v.addWidget(_label("Aturan tetap: tidak pernah menutup/menghapus jendela, tab, atau berkas. "
                           "Esc atau menggeser mouse menghentikan aksi kapan saja."))
        v.addStretch(1)
        return w

    def _on_chaos(self, on):
        state, msg = self.ctl.set_chaos_enabled(on)
        self.lbl_chaos.setText(msg)
        if state != on:                       # izin ditolak / tidak didukung: kembalikan centang
            self.cb_chaos.blockSignals(True)
            self.cb_chaos.setChecked(state)
            self.cb_chaos.blockSignals(False)

    def _on_interval(self):
        self.ctl.set_chaos_interval(self.sp_lo.value(), self.sp_hi.value())
        lo, hi = self.ctl.chaos_intervals()
        for s, val in ((self.sp_lo, lo), (self.sp_hi, hi)):
            s.blockSignals(True); s.setValue(val); s.blockSignals(False)

    # ----- tab Widget
    def _tab_widget(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.w_boxes = {}
        for key, label, _on in self.ctl.widget_rows():
            cb = QCheckBox(label)
            cb.toggled.connect(lambda on, k=key: self.ctl.toggle_widget(k, on))
            v.addWidget(cb)
            self.w_boxes[key] = cb
        h = QHBoxLayout()
        for text, what in (("Ciutkan semua", "collapse"), ("Bentangkan semua", "expand"), ("Tutup semua", "close")):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, x=what: (self.ctl.widgets_all(x), self.refresh()))
            h.addWidget(b)
        v.addLayout(h)
        v.addStretch(1)
        return w

    # ----- sinkronkan tampilan dengan keadaan sebenarnya
    def refresh(self):
        if getattr(self, "cam_panel", None) is not None:
            self.cam_panel.refresh()

        def setc(cb, val):
            cb.blockSignals(True); cb.setChecked(bool(val)); cb.blockSignals(False)
        setc(self.cb_auto, self.ctl.autostart_on())
        setc(self.cb_float, self.ctl.float_on())
        if getattr(self, "asst", None) is not None:
            setc(self.cb_asst, self.asst.enabled())
            setc(self.cb_asst_confirm, self.asst.confirm_open())
        setc(self.cb_act, self.ctl.pref("activity_reactions"))
        setc(self.cb_chat, self.ctl.pref("mood_chatter"))
        setc(self.cb_temper, self.ctl.pref("temper_enabled"))
        setc(self.cb_refuse, self.ctl.pref("temper_refuse"))
        self.cmb_level.blockSignals(True); self.cmb_level.setCurrentIndex(self.ctl.temper_level() - 1); self.cmb_level.blockSignals(False)
        for row in self.ctl.mascot_rows():
            cb_vis, lbl, items = self.m_boxes[row["name"]]
            setc(cb_vis, row["visible"])
            lbl.setText(row["status"])
            for k, cb in items.items():
                setc(cb, k in row["worn"])
        self.lbl_key.setText("🔑 API key: " + ("sudah tersimpan ✔" if self.ctl.has_key() else "belum diisi"))
        if self.cb_chaos is not None:
            setc(self.cb_chaos, self.ctl.chaos_enabled())
            for key, label, on in self.ctl.chaos_modes():
                setc(self.chaos_boxes[key], on)
            lo, hi = self.ctl.chaos_intervals()
            for s, val in ((self.sp_lo, lo), (self.sp_hi, hi)):
                s.blockSignals(True); s.setValue(val); s.blockSignals(False)
        if self.cb_watch is not None:
            setc(self.cb_watch, self.ctl.watch_enabled())
            for sp, val in ((self.sp_wmin, self.ctl.watch_minutes()), (self.sp_wcap, self.ctl.watch_cap())):
                sp.blockSignals(True); sp.setValue(val); sp.blockSignals(False)
            self.mem_list.clear()
            for idx, when, who, note in self.ctl.memory_rows():
                it = QListWidgetItem(f"{when} · {who}: {note}" if who else f"{when}: {note}")
                it.setData(Qt.UserRole, idx)
                self.mem_list.addItem(it)
        for key, label, on in self.ctl.widget_rows():
            setc(self.w_boxes[key], on)
        if getattr(self, "ly", None) is not None:
            setc(self.cb_ly, self.ly.enabled())
            self.cmb_ly.blockSignals(True)
            self.cmb_ly.setCurrentIndex(max(0, self.cmb_ly.findData(self.ly.style())))
            self.cmb_ly.blockSignals(False)
            for sp, val in ((self.sp_ly_size, self.ly.size()), (self.sp_ly_off, self.ly.offset())):
                sp.blockSignals(True); sp.setValue(val); sp.blockSignals(False)
            self._sync_ui()
            self._sync_pos()
            self.sp_margin.blockSignals(True); self.sp_margin.setValue(self.ly.margin()); self.sp_margin.blockSignals(False)
            lk = self.ly.look()
            for cb, val in ((self.cmb_font, lk["font"]), (self.cmb_color, lk["color"])):
                cb.blockSignals(True); cb.setCurrentIndex(max(0, cb.findData(val))); cb.blockSignals(False)
            for sp, val in ((self.sp_outline, lk["outline"]), (self.sp_opacity, lk["opacity"])):
                sp.blockSignals(True); sp.setValue(val); sp.blockSignals(False)
            setc(self.cb_bold, lk["bold"]); setc(self.cb_bg, lk["bg"])
            setc(self.cb_yt, self.ly.yt_enabled())
            setc(self.cb_asr, self.ly.asr_enabled())
            setc(self.cb_asr_always, self.ly.asr_always())
            for cb, val in ((self.cmb_asr_model, self.ly.asr_model()), (self.cmb_asr_lang, self.ly.asr_lang())):
                cb.blockSignals(True); cb.setCurrentIndex(max(0, cb.findData(val))); cb.blockSignals(False)
            self._refresh_lyrics()

    def showEvent(self, e):
        self.refresh()
        if getattr(self, "ly", None) is not None:
            self.ly_timer.start(1500)
        super().showEvent(e)

    def hideEvent(self, e):
        if getattr(self, "ly", None) is not None:
            self.ly_timer.stop()
        super().hideEvent(e)


def show_settings(ctx):
    global _instance
    if _instance is None:
        _instance = SettingsWindow(ctx)
    _instance.show()
    _instance.raise_()
    _instance.activateWindow()
    return _instance
