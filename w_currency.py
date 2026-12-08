"""Widget Kurs Mata Uang (ExchangeRate-API, tanpa API key). Kurs disimpan agar hemat permintaan."""
import threading
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton

import currency as cur
from deskwidgets import DeskWidget

MAX_AGE = 3 * 3600        # detik; endpoint gratis diperbarui harian dan dibatasi permintaannya


class CurrencyWidget(DeskWidget):
    KEY = "currency"
    TITLE = "Kurs Mata Uang"
    ICON = "💱"
    ACCENT = "#7ccf9a"
    WIDTH = 290
    loaded = Signal(object)

    def build(self, lay):
        self.busy = False
        self.pending = None
        st = self.state
        self.rates = st.get("rates") or {}
        self.updated = st.get("updated", "")
        self.fetched = float(st.get("fetched", 0))

        self.amount = QLineEdit(st.get("amount", "100"))
        self.amount.setPlaceholderText("Jumlah")
        self.frm, self.to = QComboBox(), QComboBox()
        for c in (self.frm, self.to):
            c.addItems(cur.CODES)
        self.frm.setCurrentText(st.get("from", "USD"))
        self.to.setCurrentText(st.get("to", "IDR"))
        swap = QPushButton("⇄")
        swap.setObjectName("soft")
        swap.setToolTip("Tukar arah")
        swap.clicked.connect(self.swap)
        lay.addWidget(self.amount)
        row = QHBoxLayout()
        row.addWidget(self.frm, 1)
        row.addWidget(swap)
        row.addWidget(self.to, 1)
        lay.addLayout(row)

        self.result = QLabel("—")
        self.result.setObjectName("big")
        self.result.setAlignment(Qt.AlignCenter)
        self.result.setWordWrap(True)
        self.rate_lbl = QLabel("")
        self.rate_lbl.setObjectName("muted")
        self.rate_lbl.setAlignment(Qt.AlignCenter)
        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        refresh = QPushButton("🔄 Perbarui kurs")
        refresh.setObjectName("soft")
        refresh.clicked.connect(lambda: self.refresh(force=True))
        credit = QLabel(cur.ATTRIBUTION)
        credit.setObjectName("muted")
        credit.setStyleSheet("font-size: 7pt;")
        for w in (self.result, self.rate_lbl, self.status, refresh, credit):
            lay.addWidget(w)

        self.amount.textChanged.connect(self.calc)
        self.frm.currentTextChanged.connect(self.calc)
        self.to.currentTextChanged.connect(self.calc)
        self.loaded.connect(self.on_loaded)
        self.calc()

    def on_visible(self, visible):
        if visible:
            self.refresh()

    # ----- data
    def stale(self):
        return not self.rates or time.time() - self.fetched > MAX_AGE

    def refresh(self, force=False):
        if self.busy or not (force or self.stale()):
            return
        self.busy = True
        self.status.setText("Mengambil kurs terbaru...")
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        try:
            self.loaded.emit(cur.fetch_rates())
        except cur.CurrencyError as e:
            self.loaded.emit(str(e))
        except Exception:
            self.loaded.emit("Gagal mengambil kurs.")

    def on_loaded(self, r):
        self.busy = False
        if isinstance(r, str):
            self.status.setText(r + (" (memakai kurs tersimpan)" if self.rates else ""))
            self.finish_pending()
            return
        self.rates, self.updated, self.fetched = r["rates"], r["updated"], time.time()
        self.mgr.store.update(self.KEY, rates=self.rates, updated=self.updated, fetched=self.fetched)
        self.status.setText("")
        self.calc()
        self.finish_pending()

    # ----- hitung
    def value(self):
        try:
            return cur.parse_number(self.amount.text() or "0")
        except ValueError:
            return None

    def calc(self, *_):
        frm, to = self.frm.currentText(), self.to.currentText()
        self.mgr.store.update(self.KEY, amount=self.amount.text(), **{"from": frm, "to": to})
        v = self.value()
        if not self.rates:
            self.result.setText("—")
            self.rate_lbl.setText("Kurs belum dimuat")
            return None
        if v is None:
            self.result.setText("Jumlah tidak valid")
            return None
        try:
            out = cur.convert(v, frm, to, self.rates)
            one = cur.convert(1, frm, to, self.rates)
        except cur.CurrencyError:
            self.result.setText("—")
            return None
        self.result.setText(f"{cur.format_amount(out, to)} {to}")
        self.rate_lbl.setText(f"1 {frm} = {cur.format_amount(one, to)} {to}" + (f"  ·  {self.updated}" if self.updated else ""))
        return out

    def swap(self):
        a, b = self.frm.currentText(), self.to.currentText()
        self.frm.setCurrentText(b)
        self.to.setCurrentText(a)

    # ----- dari chat
    def request(self, amount, frm, to):
        """Atur konversi dari chat. Mengembalikan teks hasil, atau pesan 'mengambil kurs' bila belum ada data."""
        self.amount.setText(f"{amount:g}" if amount != int(amount) else str(int(amount)))
        self.frm.setCurrentText(frm)
        self.to.setCurrentText(to)
        if self.rates:
            out = self.calc()
            if self.stale():
                self.refresh()
            if out is not None:
                return self.sentence(amount, frm, to, out)
        self.pending = (amount, frm, to)
        self.refresh(force=True)
        return "Kuambil kurs terbaru dulu ya... 💱"

    def sentence(self, amount, frm, to, out):
        return f"{cur.format_amount(amount, frm)} {frm} ≈ {cur.format_amount(out, to)} {to} 💱"

    def finish_pending(self):
        if self.pending:
            amount, frm, to = self.pending
            self.pending = None
            out = self.calc()
            self.mgr.announce(self.sentence(amount, frm, to, out) if out is not None
                              else "Maaf, kurs belum bisa dimuat. Coba lagi nanti ya.")
