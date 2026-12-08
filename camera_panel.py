"""Tab 'Kamera' di jendela Pengaturan + jendela pratinjau."""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QProgressBar, QPushButton, QScrollArea, QSpinBox, QVBoxLayout, QWidget)

import camera_config as cc
from ui_kit import Switch as QCheckBox          # kotak centang tampil sebagai sakelar geser
import camera_hints
import face_logic as fl
import gesture_logic as gl

HOWTO = ("Cara pakai di rapat: 1) pasang paket + unduh model (sekali), 2) pasang OBS Studio sekali (hanya sebagai penyedia kamera virtual, "
         "tidak perlu dibuka), 3) klik Mulai, 4) di Zoom / Google Meet / WhatsApp pilih kamera \"OBS Virtual Camera\" sebagai kameranya. "
         "Mulai kamera di sini SEBELUM membuka kamera di aplikasi rapat. Tidak ada gambar yang direkam atau dikirim ke internet.")


class PreviewWindow(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.setWindowTitle("🎥 Pratinjau kamera (yang dilihat peserta rapat)")
        lay = QVBoxLayout(self)
        self.lbl = QLabel("Menunggu gambar...")
        self.lbl.setMinimumSize(480, 270)
        self.lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.lbl)

    def show_image(self, img):
        self.lbl.setPixmap(QPixmap.fromImage(img))


class CameraPanel(QScrollArea):
    def __init__(self, ctl):
        super().__init__()
        self.ctl = ctl
        self.setWidgetResizable(True)
        self.preview = PreviewWindow()
        ctl.preview.connect(self.preview.show_image)
        ctl.log.connect(self._log)
        ctl.changed.connect(self.refresh)
        ctl.progress.connect(lambda p: (self.bar.setVisible(True), self.bar.setValue(p)))
        body = QWidget()
        self.setWidget(body)
        v = QVBoxLayout(body)
        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        v.addWidget(self.lbl_status)
        row = QHBoxLayout()
        self.btn_pkg = QPushButton("📦  Pasang paket kamera")
        self.btn_pkg.clicked.connect(ctl.install_packages)
        self.btn_model = QPushButton("⬇  Unduh model")
        self.btn_model.clicked.connect(ctl.download_model)
        row.addWidget(self.btn_pkg)
        row.addWidget(self.btn_model)
        v.addLayout(row)
        self.bar = QProgressBar()
        self.bar.setVisible(False)
        v.addWidget(self.bar)

        g = QGroupBox("Kamera")
        gl_ = QGridLayout(g)
        self.cmb_cam = QComboBox()
        self.cmb_cam.currentIndexChanged.connect(lambda i: ctl.set_option("camera_index", i) if i >= 0 else None)
        self.btn_probe = QPushButton("🔍  Uji kamera ini")
        self.btn_probe.clicked.connect(lambda: ctl.probe_camera())
        self.btn_names = QPushButton("↻  Muat ulang daftar")
        self.btn_names.clicked.connect(lambda: (ctl.camera_names(True), self.refresh()))
        self.cmb_res = QComboBox()
        self.cmb_res.addItems(cc.RESOLUTIONS)
        self.cmb_res.currentTextChanged.connect(lambda t: ctl.set_option("resolution", t))
        self.cb_save = QCheckBox("Hemat CPU (deteksi tiap 2 frame)")
        self.cb_save.toggled.connect(lambda on: ctl.set_option("power_save", on))
        self.cb_mirror = QCheckBox("Cerminkan pratinjau")
        self.cb_mirror.toggled.connect(lambda on: ctl.set_option("mirror_preview", on))
        self.cb_start_fx = QCheckBox("Efek langsung aktif saat kamera mulai")
        self.cb_start_fx.toggled.connect(lambda on: ctl.set_option("effects_on_start", on))
        gl_.addWidget(QLabel("Kamera"), 0, 0); gl_.addWidget(self.cmb_cam, 0, 1)
        pr = QHBoxLayout(); pr.addWidget(self.btn_probe); pr.addWidget(self.btn_names)
        gl_.addLayout(pr, 5, 0, 1, 2)
        gl_.addWidget(QLabel("Resolusi"), 1, 0); gl_.addWidget(self.cmb_res, 1, 1)
        gl_.addWidget(self.cb_save, 2, 0, 1, 2)
        gl_.addWidget(self.cb_mirror, 3, 0, 1, 2)
        gl_.addWidget(self.cb_start_fx, 4, 0, 1, 2)
        v.addWidget(g)

        row = QHBoxLayout()
        self.btn_start = QPushButton("▶  Mulai kamera")
        self.btn_start.setObjectName("primary")
        self.btn_start.clicked.connect(lambda: ctl.start(self.cb_prev.isChecked()))
        self.btn_stop = QPushButton("⏹  Hentikan")
        self.btn_stop.clicked.connect(ctl.stop)
        self.btn_fx = QPushButton("✨  Efek: ON")
        self.btn_fx.clicked.connect(ctl.toggle_effects)
        row.addWidget(self.btn_start); row.addWidget(self.btn_stop); row.addWidget(self.btn_fx)
        v.addLayout(row)
        self.btn_vcam = QPushButton("🔁  Coba lagi kamera virtual")
        self.btn_vcam.clicked.connect(ctl.retry_vcam)
        v.addWidget(self.btn_vcam)
        self.cb_prev = QCheckBox("Tampilkan jendela pratinjau")
        self.cb_prev.toggled.connect(self._on_preview)
        v.addWidget(self.cb_prev)

        gp = QGroupBox("Profil (ganti semua stiker & aksesori dengan 1 klik)")
        pv = QVBoxLayout(gp)
        pr_ = QHBoxLayout()
        self.prof_btns = []
        for i in range(cc.PROFILE_COUNT):
            b = QPushButton("")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, n=i: ctl.set_profile(n))
            pr_.addWidget(b)
            self.prof_btns.append(b)
        pv.addLayout(pr_)
        nr = QHBoxLayout()
        nr.addWidget(QLabel("Nama profil aktif"))
        self.ed_prof = QLineEdit()
        self.ed_prof.setMaxLength(20)
        self.ed_prof.editingFinished.connect(lambda: ctl.rename_profile(ctl.cfg["active_profile"], self.ed_prof.text()))
        nr.addWidget(self.ed_prof)
        pv.addLayout(nr)
        pv.addWidget(QLabel("Perubahan stiker/aksesori di bawah otomatis tersimpan ke profil yang sedang aktif."))
        v.addWidget(gp)

        gg = QGroupBox("Gestur → stiker")
        grid = QGridLayout(gg)
        for c, t in enumerate(["Gestur", "Stiker", "Posisi", "Ukuran %", "Detik"]):
            grid.addWidget(QLabel(f"<b>{t}</b>"), 0, c)
        self.rows = {}
        for r, name in enumerate(gl.GESTURES, start=1):
            cb = QCheckBox(gl.LABEL[name])
            cb.toggled.connect(lambda on, n=name: ctl.set_gesture(n, on=on))
            st = QComboBox()
            for e in cc.EMOJI_CHOICES:
                st.addItem(e, "emoji:" + e)
            st.addItem("📁 Pilih gambar...", "__pick__")
            st.activated.connect(lambda i, n=name, w=st: self._on_sticker(n, w, i))
            an = QComboBox()
            an.addItems(cc.ANCHORS)
            an.currentTextChanged.connect(lambda t, n=name: ctl.set_gesture(n, anchor=t))
            sz = QSpinBox(); sz.setRange(8, 70)
            sz.editingFinished.connect(lambda n=name, w=sz: ctl.set_gesture(n, size=w.value()))
            sec = QDoubleSpinBox(); sec.setRange(1.0, 12.0); sec.setSingleStep(0.5)
            sec.editingFinished.connect(lambda n=name, w=sec: ctl.set_gesture(n, seconds=w.value()))
            for c, w in enumerate((cb, st, an, sz, sec)):
                grid.addWidget(w, r, c)
            self.rows[name] = (cb, st, an, sz, sec)
        v.addWidget(gg)
        gf = QGroupBox("Aksesori wajah")
        fv = QVBoxLayout(gf)
        self.cb_face = QCheckBox("Pakai aksesori wajah (perlu model wajah & Pillow)")
        self.cb_face.toggled.connect(lambda on: ctl.set_face(on=on))
        fv.addWidget(self.cb_face)
        self.face_cbs = {}
        for item in fl.FACE_ITEMS:
            cb = QCheckBox(fl.LABEL[item])
            cb.toggled.connect(lambda on, i=item: ctl.toggle_face_item(i, on))
            fv.addWidget(cb)
            self.face_cbs[item] = cb
        fr = QGridLayout()
        self.sp_fscale = QSpinBox(); self.sp_fscale.setRange(60, 160); self.sp_fscale.setSuffix(" %")
        self.sp_fscale.editingFinished.connect(lambda: ctl.set_face(scale=self.sp_fscale.value()))
        self.sp_foff = QSpinBox(); self.sp_foff.setRange(-40, 40); self.sp_foff.setSuffix(" %")
        self.sp_foff.editingFinished.connect(lambda: ctl.set_face(offset=self.sp_foff.value()))
        fr.addWidget(QLabel("Ukuran"), 0, 0); fr.addWidget(self.sp_fscale, 0, 1)
        fr.addWidget(QLabel("Geser naik (+) / turun (−)"), 1, 0); fr.addWidget(self.sp_foff, 1, 1)
        fv.addLayout(fr)
        v.addWidget(gf)
        gb = QGroupBox("Maskot di pojok video 🐼")
        bv = QVBoxLayout(gb)
        self.cb_buddy = QCheckBox("Tampilkan Bobo/Kiko di video (bereaksi pada gestur: telapak = melambai, jempol/OK = lompat, damai/rock = menari)")
        self.cb_buddy.toggled.connect(lambda on: ctl.set_buddy(on=on))
        bv.addWidget(self.cb_buddy)
        br = QGridLayout()
        self.cmb_bwho = QComboBox(); self.cmb_bwho.addItems(cc.BUDDY_WHO)
        self.cmb_bwho.currentTextChanged.connect(lambda t: ctl.set_buddy(who=t))
        self.cmb_bcorner = QComboBox(); self.cmb_bcorner.addItems(cc.BUDDY_CORNERS)
        self.cmb_bcorner.currentTextChanged.connect(lambda t: ctl.set_buddy(corner=t))
        self.sp_bsize = QSpinBox(); self.sp_bsize.setRange(8, 35); self.sp_bsize.setSuffix(" % lebar")
        self.sp_bsize.editingFinished.connect(lambda: ctl.set_buddy(size=self.sp_bsize.value()))
        br.addWidget(QLabel("Siapa"), 0, 0); br.addWidget(self.cmb_bwho, 0, 1)
        br.addWidget(QLabel("Pojok"), 1, 0); br.addWidget(self.cmb_bcorner, 1, 1)
        br.addWidget(QLabel("Ukuran"), 2, 0); br.addWidget(self.sp_bsize, 2, 1)
        bv.addLayout(br)
        v.addWidget(gb)
        self.lbl_hot = QLabel("")
        self.lbl_hot.setWordWrap(True)
        v.addWidget(self.lbl_hot)
        self.lbl_log = QLabel("")
        self.lbl_log.setWordWrap(True)
        self.lbl_log.setTextInteractionFlags(Qt.TextSelectableByMouse)
        v.addWidget(self.lbl_log)
        howto = QLabel(HOWTO)
        howto.setWordWrap(True)
        v.addWidget(howto)
        v.addStretch(1)
        self.refresh()

    def _log(self, text):
        self.lbl_log.setText(text)

    def _on_preview(self, on):
        self.ctl.set_preview(on)
        self.preview.setVisible(bool(on))

    def _on_sticker(self, name, combo, index):
        data = combo.itemData(index)
        if data == "__pick__":
            path, _ = QFileDialog.getOpenFileName(self, "Pilih gambar stiker", "", "Gambar (*.png *.gif *.webp *.jpg *.jpeg)")
            if not path:
                self.refresh()
                return
            data = "file:" + path
            self._ensure_item(combo, data)
        self.ctl.set_gesture(name, sticker=data)

    @staticmethod
    def _ensure_item(combo, spec):
        for i in range(combo.count()):
            if combo.itemData(i) == spec:
                combo.setCurrentIndex(i)
                return
        label = "🖼 " + os.path.basename(spec[5:]) if spec.startswith("file:") else spec.split(":", 1)[1]
        combo.insertItem(0, label, spec)
        combo.setCurrentIndex(0)

    def refresh(self):
        ctl, cfg = self.ctl, self.ctl.cfg
        self.lbl_status.setText(ctl.status_text())
        run, busy = ctl.running(), ctl.busy
        self.btn_pkg.setEnabled(not busy and bool(ctl.missing_packages()))
        self.btn_model.setEnabled(not busy and not (ctl.has_model() and ctl.has_face_model()))
        self.btn_start.setEnabled(not run and not busy)
        self.btn_stop.setEnabled(run)
        self.btn_fx.setEnabled(run)
        self.btn_vcam.setEnabled(run)
        self.btn_probe.setEnabled(not busy)
        self.btn_fx.setText("✨  Efek: " + ("ON" if ctl.effects_on() else "OFF"))
        if not busy:
            self.bar.setVisible(False)

        def setc(w, fn):
            w.blockSignals(True); fn(); w.blockSignals(False)
        def fill_cams():
            names = ctl.camera_names()
            n = max(5, len(names), cfg["camera_index"] + 1)
            labels = [camera_hints.label(i, names[i] if i < len(names) else "") for i in range(n)]
            if labels != [self.cmb_cam.itemText(i) for i in range(self.cmb_cam.count())]:     # jangan menutup daftar yang sedang dibuka
                self.cmb_cam.clear()
                for t in labels:
                    self.cmb_cam.addItem(t)
            self.cmb_cam.setCurrentIndex(cfg["camera_index"])
        setc(self.cmb_cam, fill_cams)
        setc(self.cmb_res, lambda: self.cmb_res.setCurrentText(cfg["resolution"]))
        setc(self.cb_save, lambda: self.cb_save.setChecked(cfg["power_save"]))
        setc(self.cb_mirror, lambda: self.cb_mirror.setChecked(cfg["mirror_preview"]))
        setc(self.cb_start_fx, lambda: self.cb_start_fx.setChecked(cfg["effects_on_start"]))
        for name, (cb, st, an, sz, sec) in self.rows.items():
            c = cfg["gestures"][name]
            setc(cb, lambda: cb.setChecked(c["on"]))
            setc(st, lambda: self._ensure_item(st, c["sticker"]))
            setc(an, lambda: an.setCurrentText(c["anchor"]))
            setc(sz, lambda: sz.setValue(c["size"]))
            setc(sec, lambda: sec.setValue(c["seconds"]))
        for i, b in enumerate(self.prof_btns):
            setc(b, lambda: (b.setText(cc.profile_name(cfg, i)), b.setChecked(i == cfg["active_profile"])))
        if not self.ed_prof.hasFocus():
            setc(self.ed_prof, lambda: self.ed_prof.setText(cc.profile_name(cfg)))
        bd = cfg["buddy"]
        setc(self.cb_buddy, lambda: self.cb_buddy.setChecked(bd["on"]))
        setc(self.cmb_bwho, lambda: self.cmb_bwho.setCurrentText(bd["who"]))
        setc(self.cmb_bcorner, lambda: self.cmb_bcorner.setCurrentText(bd["corner"]))
        setc(self.sp_bsize, lambda: self.sp_bsize.setValue(bd["size"]))
        f = cfg["face"]
        setc(self.cb_face, lambda: self.cb_face.setChecked(f["on"]))
        for item, cb in self.face_cbs.items():
            setc(cb, lambda: cb.setChecked(item in f["items"]))
        setc(self.sp_fscale, lambda: self.sp_fscale.setValue(f["scale"]))
        setc(self.sp_foff, lambda: self.sp_foff.setValue(f["offset"]))
        self.lbl_hot.setText(f"Pintasan darurat (berlaku saat kamera jalan): {cfg['hotkey']} → nyalakan/matikan efek seketika.")

    def showEvent(self, e):
        self.refresh()
        super().showEvent(e)
