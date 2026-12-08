"""Tema visual bersama (warna, QSS). Murni Python; dipakai main.py, chat, widget, pengaturan, gelembung dan lirik.

Sejak v27 ada beberapa TEMA (kawaii, kaca, pixel, gelap — lihat ui_themes.py) yang mengubah bentuk, garis, huruf, dan suasana,
bukan hanya warna. Tema aktif disimpan di modul ini (set_ui) sehingga semua jendela memakainya; ganti tema = set_ui + terapkan ulang QSS.
`accent` per karakter (config.json) tetap dipakai kecuali pengguna memilih satu warna seragam untuk semuanya.
"""
from string import Template

import theme_color_utils as cu
import ui_themes as ut

INK = "#3a2840"
CREAM = "#fffcf5"
PAPER = "#fff6e6"
MUTED = "#7a6a58"
DEFAULT_ACCENT = cu.DEFAULT_ACCENT

valid_accent = cu.valid
mix = cu.mix
lighten = cu.lighten
darken = cu.darken

ACCENT_THEMES = {"Bambu": "#8dbf7a", "Sakura": "#ff8fb3", "Langit": "#7fb8e8", "Jeruk": "#ffb066", "Lavender": "#b79cf0"}
DEFAULT_THEME = "Bambu"


def theme_color(name):
    return ACCENT_THEMES.get(name, ACCENT_THEMES[DEFAULT_THEME])


# ----------------------------------------------------------------------------- keadaan tema aktif
_UI = {"style": "kawaii", "mode": "maskot", "preset": DEFAULT_THEME, "round": "tema", "font": "tema", "density": "normal", "size": 0}


def ui():
    return dict(_UI)


def set_ui(**kw):
    """Ubah bagian dari keadaan tema (style, mode 'maskot'|'seragam', preset, round, font, density, size). Nilai buruk dibersihkan."""
    for k, v in kw.items():
        if k == "style":
            _UI[k] = ut.clean_style(v)
        elif k == "mode":
            _UI[k] = v if v in ("maskot", "seragam") else "maskot"
        elif k == "preset":
            _UI[k] = v if v in ACCENT_THEMES else DEFAULT_THEME
        elif k == "round":
            _UI[k] = ut.clean_round(v)
        elif k == "font":
            _UI[k] = ut.clean_font(v)
        elif k == "density":
            _UI[k] = ut.clean_density(v)
        elif k == "size":
            _UI[k] = ut.clean_size(v)


def load_ui(settings):
    """Baca keadaan tema dari AppSettings (kunci ui_*). Aman bila settings None."""
    if settings is None:
        return
    g = settings.get
    set_ui(style=g("ui_style"), mode=g("ui_accent_mode"), preset=g("ui_theme"), round=g("ui_round"), font=g("ui_font"),
           density=g("ui_density"), size=g("ui_size"))


def tokens(accent=None):
    """Token tema aktif. accent=None/'maskot': pakai accent yang diberikan; mode 'seragam': pakai warna preset untuk semua."""
    acc = theme_color(_UI["preset"]) if _UI["mode"] == "seragam" or accent is None else valid_accent(accent)
    return ut.build(_UI["style"], acc, _UI["round"], _UI["font"], _UI["density"], _UI["size"])


def paint(accent=None):
    """Token untuk menggambar (gelembung ucapan, lirik): fill, line, text, bw, radius, shadow_dx, shadow_rgba, glass, dark, hard, font, accent."""
    return tokens(accent)["paint"]


# ----------------------------------------------------------------------------- templat QSS (semua bergantung token)
_CHAT = Template("""
QWidget#chatRoot { background: $root_bg; font-family: $font; }
QFrame#header { background: $hdr_bg; border: none; border-bottom: ${bw}px solid $line; }
QLabel#title { color: $text; font-size: ${fs_t}pt; font-weight: bold; }
QLabel#subtitle { color: $muted; font-size: ${fs_s}pt; }
QPushButton#iconBtn { background: transparent; border: none; border-radius: ${r_s}px; padding: 4px 7px; font-size: ${fs_t}pt; color: $text; }
QPushButton#iconBtn:hover { background: $hover; }
QScrollArea#msgScroll { background: transparent; border: none; }
QWidget#msgHost { background: transparent; }
QLabel#mascotBubble { background: $cream; border: ${bw}px solid $line; border-radius: ${r_l}px; padding: ${pad_c}; color: $text; font-size: ${fs_n}pt; }
QLabel#userBubble { background: $accent; border: ${bw}px solid $line; border-radius: ${r_l}px; padding: ${pad_c}; color: $on_acc; font-size: ${fs_n}pt; }
QLabel#typingBubble { background: $cream; border: ${bw}px solid $line; border-radius: ${r_l}px; padding: 4px 12px; color: $accent_dark; font-size: ${fs_n}pt; font-weight: bold; }
QLabel#systemBubble { background: $sysbg; border: none; border-radius: ${r_m}px; padding: 5px 11px; color: $muted; font-size: ${fs_s}pt; }
QLabel#errorBubble { background: $err_bg; border: 1px solid $err_bd; border-radius: ${r_m}px; padding: 6px 11px; color: $err_fg; font-size: ${fs_s}pt; }
QScrollBar:vertical { width: 8px; background: transparent; margin: 2px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: ${sb_r}px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: $accent; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QPushButton#chip { background: $cream; border: ${bw1}px solid $line; border-radius: ${r_l}px; padding: ${pad_c}; color: $text; font-size: ${fs_s}pt; }
QPushButton#chip:hover { background: $accent_light; }
QPushButton#chip:pressed { background: $accent; color: $on_acc; }
QLineEdit#input { background: $field; border: ${bw}px solid $line; border-radius: ${r_l}px; padding: ${pad_i}; color: $text; font-size: ${fs_n}pt; selection-background-color: $accent; selection-color: $on_acc; }
QLineEdit#input:focus { border-color: $accent_dark; }
QPushButton#send { background: $accent; border: ${bw}px solid $line; border-radius: ${r_l}px; padding: ${pad_i}; color: $on_acc; font-weight: bold; font-size: ${fs_n}pt; }
QPushButton#send:hover { background: $accent_light; color: $text; }
QPushButton#send:pressed { background: $accent_dark; }
QPushButton#send:disabled { background: $dis_bg; border-color: $dis_bd; color: $dis_fg; }
QToolTip { background: $cream; color: $text; border: 1px solid $line; padding: 4px 6px; }
$x_chat
""")

_GLOBAL = Template("""
QMenu { background: $menu_bg; border: ${bw1}px solid $line; border-radius: ${r_s}px; padding: 5px; font-family: $font; font-size: ${fs_n}pt; color: $text; }
QMenu::item { padding: 6px 24px 6px 12px; border-radius: ${r_s}px; color: $text; }
QMenu::item:selected { background: $accent_light; color: $text; }
QMenu::separator { height: 1px; background: $sep; margin: 4px 8px; }
QToolTip { background: $menu_bg; color: $text; border: 1px solid $line; padding: 4px 6px; }
QDialog, QMessageBox { background: $dlg_bg; font-family: $font; }
QDialog QLabel, QMessageBox QLabel { color: $text; font-size: ${fs_n}pt; }
QDialog QLineEdit { background: $field; border: ${bw}px solid $line; border-radius: ${r_m}px; padding: 6px 9px; color: $text; selection-background-color: $accent; selection-color: $on_acc; }
QDialog QPushButton, QMessageBox QPushButton { min-width: 74px; padding: 6px 14px; background: $cream; border: ${bw}px solid $line; border-radius: ${r_m}px; color: $text; }
QDialog QPushButton:hover, QMessageBox QPushButton:hover { background: $accent_light; }
QDialog QPushButton:default, QMessageBox QPushButton:default { background: $accent; color: $on_acc; font-weight: bold; }
""")

_WIDGET = Template("""
QWidget#deskWidget { font-family: $font; }
QFrame#card { background: $cream; border: ${bw}px solid $line; border-radius: ${r_l}px; }
QFrame#wHeader { background: $accent; border: none; border-bottom: ${bw}px solid $line; border-top-left-radius: ${r_hdr}px; border-top-right-radius: ${r_hdr}px; }
QLabel { color: $text; background: transparent; }
QFrame#wHeader QLabel { color: $on_acc; }
QLabel#wTitle { font-weight: bold; font-size: ${fs_n}pt; }
QPushButton#wBtn { background: transparent; border: none; border-radius: ${r_s}px; padding: 1px 6px; font-size: ${fs_t}pt; color: $on_acc; }
QPushButton#wBtn:hover { background: $hover; }
QLabel#big { font-size: ${fs_b}pt; font-weight: bold; }
QLabel#huge { font-size: ${fs_h}pt; font-weight: bold; }
QLabel#muted { color: $muted; font-size: ${fs_s}pt; }
QLabel#song { font-size: ${fs_n}pt; font-weight: bold; }
QPushButton#act { background: $accent; border: ${bw}px solid $line; border-radius: ${r_m}px; padding: ${pad_c}; font-weight: bold; color: $on_acc; }
QPushButton#act:hover { background: $accent_light; color: $text; }
QPushButton#act:pressed { background: $accent_dark; }
QPushButton#act:disabled { background: $dis_bg; border-color: $dis_bd; color: $dis_fg; }
QPushButton#soft { background: $cream; border: ${bw1}px solid $line; border-radius: ${r_m}px; padding: 3px 9px; color: $text; font-size: ${fs_s}pt; }
QPushButton#soft:hover { background: $accent_light; }
QPushButton#soft:checked { background: $accent; color: $on_acc; }
QPushButton#soft:disabled { color: $dis_fg; border-color: $dis_bd; }
QLineEdit { background: $field; border: ${bw}px solid $line; border-radius: ${r_m}px; padding: 5px 8px; color: $text; selection-background-color: $accent; selection-color: $on_acc; }
QSpinBox { background: $field; border: ${bw1}px solid $line; border-radius: ${r_s}px; padding: 2px 4px; color: $text; }
QProgressBar { border: ${bw}px solid $line; border-radius: ${r_s}px; background: $field; text-align: center; color: $text; min-height: 16px; max-height: 16px; font-size: ${fs_s}pt; }
QProgressBar::chunk { background: $accent; border-radius: ${r_chunk}px; }
QSlider::groove:horizontal { height: 6px; background: $sep; border-radius: ${r_chunk}px; }
QSlider::sub-page:horizontal { background: $accent; border-radius: ${r_chunk}px; }
QSlider::handle:horizontal { width: 12px; margin: -5px 0; background: $cream; border: ${bw}px solid $line; border-radius: ${r_handle}px; }
QCheckBox { color: $text; spacing: 8px; font-size: ${fs_n}pt; }
QCheckBox::indicator { width: 15px; height: 15px; border: ${bw}px solid $line; border-radius: ${r_chunk}px; background: $field; }
QCheckBox::indicator:checked { background: $accent; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { width: 7px; background: transparent; margin: 2px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: ${sb_r}px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QToolTip { background: $cream; color: $text; border: 1px solid $line; padding: 4px 6px; }
$x_widget
""")

_SETTINGS = Template("""
QWidget#settingsRoot { background: $root_bg; font-family: $font; color: $text; }
QWidget#settingsRoot QLabel { color: $text; background: transparent; }
QFrame#sideBar { background: $side_bg; border: none; border-right: ${bw}px solid $line; }
QLabel#sbTitle { font-size: ${fs_t}pt; font-weight: bold; }
QLabel#sbSub { color: $muted; font-size: ${fs_s}pt; }
QListWidget#nav { background: transparent; border: none; outline: 0; font-size: ${fs_n}pt; }
QListWidget#nav::item { padding: $pad_n; margin: 2px 8px; border: ${bw}px solid transparent; border-radius: ${r_m}px; color: $text; }
QListWidget#nav::item:hover { background: $hover; }
QListWidget#nav::item:selected { background: $accent; border: ${bw}px solid $line; color: $on_acc; font-weight: bold; }
QLabel#pageTitle { font-size: ${fs_xl}pt; font-weight: bold; }
QLabel#hint { color: $muted; font-size: ${fs_s}pt; }
QFrame#topBar { background: transparent; border: none; border-bottom: ${bw}px dashed $accent; }
QGroupBox { background: $cream; border: ${bw}px solid $line; border-radius: ${r_l}px; margin-top: 16px; padding: $pad_g; font-weight: bold; color: $text; }
QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; left: 12px; padding: 1px 10px; background: $accent; border: ${bw}px solid $line; border-radius: ${r_m}px; color: $on_acc; }
QPushButton { background: $cream; border: ${bw}px solid $line; border-radius: ${r_m}px; padding: $pad_b; color: $text; }
QPushButton:hover { background: $accent_light; }
QPushButton:pressed { background: $accent; color: $on_acc; }
QPushButton:checked { background: $accent; color: $on_acc; }
QPushButton:disabled { background: $dis_bg; border-color: $dis_bd; color: $dis_fg; }
QPushButton#primary { background: $accent; color: $on_acc; font-weight: bold; }
QPushButton#primary:hover { background: $accent_light; color: $text; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: $field; border: ${bw}px solid $line; border-radius: ${r_m}px; padding: $pad_f; color: $text; selection-background-color: $accent; selection-color: $on_acc; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: $accent_dark; }
QSpinBox, QDoubleSpinBox { padding-right: 24px; }
QSpinBox::up-button, QDoubleSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 20px; border: none; border-left: ${bw1}px solid $line; background: transparent; }
QSpinBox::down-button, QDoubleSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 20px; border: none; border-left: ${bw1}px solid $line; background: transparent; }
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover, QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover { background: $hover; }
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { image: none; width: 0px; height: 0px; border-left: 4px solid transparent; border-right: 4px solid transparent; border-bottom: 5px solid $text; }
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: none; width: 0px; height: 0px; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid $text; }
QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: center right; width: 22px; border: none; }
QComboBox::down-arrow { image: none; width: 0px; height: 0px; border-left: 4px solid transparent; border-right: 4px solid transparent; border-top: 5px solid $text; }
QComboBox QAbstractItemView { background: $menu_bg; border: ${bw}px solid $line; color: $text; selection-background-color: $accent_light; selection-color: $text; outline: 0; }
QListWidget { background: $field; border: ${bw}px solid $line; border-radius: ${r_m}px; color: $text; }
QListWidget::item:selected { background: $accent_light; color: $text; }
QProgressBar { border: ${bw}px solid $line; border-radius: ${r_s}px; background: $field; text-align: center; color: $text; min-height: 16px; max-height: 16px; font-size: ${fs_s}pt; }
QProgressBar::chunk { background: $accent; border-radius: ${r_chunk}px; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { width: 9px; background: transparent; margin: 2px; }
QScrollBar::handle:vertical { background: $scroll; border-radius: ${sb_r}px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: $accent; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { background: $menu_bg; color: $text; border: 1px solid $line; padding: 4px 6px; }
$x_settings
""")

# ----------------------------------------------------------------------------- tambahan khusus tema (menimpa templat dasar)
# Tiap tema punya bentuk komponen yang BERBEDA, bukan hanya warna. $token diisi oleh _vars.
_EXTRA = {
    "kawaii": {
        "settings": """
QGroupBox { border-style: dashed; border-radius: 20px; }
QGroupBox::title { border-radius: 12px; padding: 2px 12px; }
QListWidget#nav::item { border-radius: 20px; margin: 3px 10px; }
QFrame#sideBar { border-right-style: dotted; }
QGroupBox { background: $cream; margin-top: 20px; }
QGroupBox::title { background: $accent; border-style: dashed; }
QPushButton { border-radius: 18px; }
QPushButton#primary { border-radius: 16px; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { border-radius: 16px; }
QProgressBar { border-radius: 9px; } QProgressBar::chunk { border-radius: 7px; }
""",
        "chat": """
QFrame#header { border-bottom-style: dashed; }
QLabel#mascotBubble { border-radius: 20px; border-bottom-left-radius: 6px; }
QLabel#userBubble { border-radius: 20px; border-bottom-right-radius: 6px; }
QPushButton#chip, QPushButton#send, QLineEdit#input { border-radius: 18px; }
""",
        "widget": """
QFrame#card { border-radius: 20px; }
QFrame#wHeader { border-top-left-radius: 17px; border-top-right-radius: 17px; }
QPushButton#act, QPushButton#soft { border-radius: 14px; }
""",
    },
    "kaca": {
        "settings": """
QFrame#sideBar { background: rgba(255, 255, 255, 105); border-right: 1px solid rgba(255, 255, 255, 230); }
QGroupBox { background: rgba(255, 255, 255, 115); border: 1px solid rgba(255, 255, 255, 235); border-radius: 22px; margin-top: 18px; }
QGroupBox::title { background: transparent; border: none; color: $text; font-size: ${fs_t}pt; padding: 0 8px; left: 14px; }
QPushButton { background: rgba(255, 255, 255, 135); border: 1px solid rgba(255, 255, 255, 235); border-radius: 15px; padding: 7px 16px; }
QPushButton:hover { background: rgba(255, 255, 255, 215); border-color: #ffffff; }
QPushButton:checked { background: rgba(255, 255, 255, 235); border: 2px solid $accent; color: $text; font-weight: bold; }
QPushButton#primary { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $accent_light, stop:1 $accent); border: 1px solid rgba(255, 255, 255, 245); }
QListWidget#nav::item { border: 1px solid transparent; border-radius: 15px; margin: 2px 10px; }
QListWidget#nav::item:hover { background: rgba(255, 255, 255, 120); }
QListWidget#nav::item:selected { background: rgba(255, 255, 255, 215); border: 1px solid #ffffff; color: $text; font-weight: bold; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: rgba(255, 255, 255, 175); border: 1px solid rgba(255, 255, 255, 245); border-radius: 14px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 2px solid $accent; }
QProgressBar { background: rgba(255, 255, 255, 150); border: 1px solid rgba(255, 255, 255, 240); border-radius: 8px; max-height: 14px; min-height: 14px; }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $accent_light, stop:1 $accent); border-radius: 7px; }
QFrame#topBar { border-bottom: 1px solid rgba(255, 255, 255, 230); }
""",
        "chat": """
QFrame#header { background: rgba(255, 255, 255, 130); border-bottom: 1px solid rgba(255, 255, 255, 235); }
QLabel#mascotBubble { background: rgba(255, 255, 255, 200); border: 1px solid #ffffff; border-radius: 20px; border-top-left-radius: 6px; }
QLabel#userBubble { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $accent_light, stop:1 $accent); border: 1px solid #ffffff; border-radius: 20px; border-top-right-radius: 6px; }
QLineEdit#input { background: rgba(255, 255, 255, 190); border: 1px solid #ffffff; border-radius: 18px; }
QLineEdit#input:focus { border: 2px solid $accent; }
QPushButton#send { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $accent_light, stop:1 $accent); border: 1px solid #ffffff; border-radius: 18px; }
QPushButton#chip { background: rgba(255, 255, 255, 170); border: 1px solid #ffffff; border-radius: 16px; }
""",
        "widget": """
QFrame#card { background: rgba(255, 255, 255, 150); border: 1px solid rgba(255, 255, 255, 240); border-radius: 22px; }
QFrame#wHeader { background: rgba(255, 255, 255, 140); border-bottom: 1px solid rgba(255, 255, 255, 235); border-top-left-radius: 21px; border-top-right-radius: 21px; }
QFrame#wHeader QLabel { color: $text; }
QPushButton#wBtn { color: $text; }
QPushButton#act { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $accent_light, stop:1 $accent); border: 1px solid #ffffff; border-radius: 14px; }
QPushButton#soft { background: rgba(255, 255, 255, 170); border: 1px solid #ffffff; border-radius: 13px; }
""",
    },
    "pixel": {
        "settings": """
QFrame#sideBar { background: $sysbg; border-right: 4px solid $line; }
QLabel#sbTitle { color: $text; }
QListWidget#nav::item { margin: 3px 6px; border-radius: 0px; }
QListWidget#nav::item:hover { background: $hover; }
QListWidget#nav::item:selected { background: $text; border: 3px solid $text; color: $cream; }
QGroupBox { border-radius: 0px; margin-top: 18px; background: $cream; }
QGroupBox::title { background: $text; color: $cream; border: 3px solid $text; border-radius: 0px; padding: 1px 10px; }
QPushButton, QPushButton#primary { border-radius: 0px; border-bottom-width: 5px; border-right-width: 5px; }
QPushButton:pressed { border-bottom-width: 3px; border-right-width: 3px; }
QGroupBox { border-bottom-width: 5px; border-right-width: 5px; }
QPushButton:hover { background: $accent_light; }
QPushButton:pressed { background: $text; color: $cream; }
QPushButton:checked { background: $text; color: $cream; }
QPushButton#primary { background: $accent; color: $on_acc; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { border-radius: 0px; background: $field; }
QProgressBar { border-radius: 0px; min-height: 18px; max-height: 18px; background: $field; }
QProgressBar::chunk { background: $text; border-radius: 0px; margin: 2px; }
QFrame#topBar { border-bottom: 3px solid $line; }
QLabel#pageTitle { color: $text; }
QScrollBar::handle:vertical { border-radius: 0px; }
""",
        "chat": """
QFrame#header { background: $text; border-bottom: 4px solid $text; }
QLabel#title { color: $cream; }
QLabel#subtitle { color: $accent_light; }
QPushButton#iconBtn { color: $cream; border-radius: 0px; }
QPushButton#iconBtn:hover { background: rgba(255, 255, 255, 45); }
QLabel#mascotBubble, QLabel#userBubble, QLabel#typingBubble { border-radius: 0px; border-bottom-width: 5px; border-right-width: 5px; }
QPushButton#chip, QPushButton#send { border-bottom-width: 5px; border-right-width: 5px; }
QLabel#systemBubble, QLabel#errorBubble { border-radius: 0px; }
QLineEdit#input, QPushButton#send, QPushButton#chip { border-radius: 0px; }
QPushButton#send:pressed { background: $text; color: $cream; }
""",
        "widget": """
QFrame#card { border-radius: 0px; background: $cream; border-bottom-width: 5px; border-right-width: 5px; }
QFrame#wHeader { background: $text; border: none; border-bottom: 3px solid $text; border-radius: 0px; }
QFrame#wHeader QLabel { color: $cream; }
QPushButton#wBtn { color: $cream; border-radius: 0px; }
QPushButton#wBtn:hover { background: rgba(255, 255, 255, 45); }
QPushButton#act, QPushButton#soft, QLineEdit, QSpinBox { border-radius: 0px; }
QPushButton#act { border-bottom-width: 5px; border-right-width: 5px; }
QPushButton#act:pressed { background: $text; color: $cream; }
QProgressBar { border-radius: 0px; } QProgressBar::chunk { background: $text; border-radius: 0px; margin: 2px; }
""",
    },
    "gelap": {
        "settings": """
QFrame#sideBar { background: #0b0c10; border-right: 1px solid $line; }
QLabel#sbTitle { color: $accent; }
QListWidget#nav::item { border: none; border-left: 3px solid transparent; border-radius: 0px; margin: 1px 0px; padding: $pad_n; }
QListWidget#nav::item:hover { background: $hover; }
QListWidget#nav::item:selected { background: rgba(255, 255, 255, 16); border: none; border-left: 3px solid $accent; color: $accent; font-weight: bold; }
QGroupBox { background: $cream; border: 1px solid $line; border-top: 2px solid $accent; border-radius: 8px; margin-top: 14px; }
QGroupBox::title { background: transparent; border: none; color: $accent; padding: 0 6px; left: 8px; font-size: ${fs_s}pt; }
QPushButton { background: transparent; border: 1px solid $line; color: $text; border-radius: 6px; }
QPushButton:hover { border-color: $accent; color: $accent; background: rgba(255, 255, 255, 12); }
QPushButton:pressed { background: rgba(255, 255, 255, 30); color: $accent; }
QPushButton:checked { background: rgba(255, 255, 255, 16); border-color: $accent; color: $accent; font-weight: bold; }
QPushButton#primary { background: $accent; color: $on_acc; border: 1px solid $accent; }
QPushButton#primary:hover { background: $accent_dark; color: $on_acc; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { border-radius: 6px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid $accent; }
QProgressBar { border: none; border-radius: 3px; min-height: 6px; max-height: 6px; background: #262935; color: transparent; }
QProgressBar::chunk { background: $accent; border-radius: 3px; }
QFrame#topBar { border-bottom: 1px solid $line; }
QLabel#pageTitle { color: $text; }
""",
        "chat": """
QFrame#header { background: #0b0c10; border-bottom: 1px solid $line; }
QLabel#title { color: $accent; }
QLabel#mascotBubble { background: #20222b; border: none; border-radius: 10px; }
QLabel#userBubble { background: $accent; border: none; border-radius: 10px; color: $on_acc; }
QLabel#typingBubble { background: #20222b; border: none; border-radius: 10px; }
QPushButton#chip { background: transparent; border: 1px solid $line; border-radius: 8px; }
QPushButton#chip:hover { border-color: $accent; color: $accent; background: rgba(255, 255, 255, 10); }
QLineEdit#input { border: 1px solid $line; border-radius: 8px; }
QLineEdit#input:focus { border: 1px solid $accent; }
QPushButton#send { border: none; border-radius: 8px; }
""",
        "widget": """
QFrame#card { background: $cream; border: 1px solid $line; border-radius: 10px; }
QFrame#wHeader { background: #0b0c10; border: none; border-bottom: 2px solid $accent; border-top-left-radius: 9px; border-top-right-radius: 9px; }
QFrame#wHeader QLabel { color: $accent; }
QPushButton#wBtn { color: $text; }
QPushButton#act { border: none; border-radius: 7px; }
QPushButton#soft { background: transparent; border: 1px solid $line; border-radius: 7px; }
QPushButton#soft:hover { border-color: $accent; color: $accent; }
QProgressBar { border: none; border-radius: 3px; min-height: 6px; max-height: 6px; background: #262935; color: transparent; }
QProgressBar::chunk { background: $accent; border-radius: 3px; }
""",
    },
    "neon": {
        "settings": """
QFrame#sideBar { background: $side_bg; border: none; border-left: 2px solid $accent; }
QLabel#sbTitle { color: $accent; font-weight: bold; }
QListWidget#nav::item { border: 1px solid transparent; border-radius: 0px; margin: 2px 6px; }
QListWidget#nav::item:hover { border: 1px solid $accent; background: $hover; }
QListWidget#nav::item:selected { background: $accent; border: 1px solid #ffffff; color: $on_acc; font-weight: bold; }
QGroupBox { background: rgba(21, 11, 43, 220); border: 2px solid $accent; border-radius: 0px; margin-top: 16px; }
QGroupBox::title { background: $paper; border: 1px solid $accent; border-radius: 0px; color: $accent; padding: 0 10px; left: 10px; }
QPushButton { background: transparent; border: 2px solid $accent; border-radius: 0px; color: $text; }
QPushButton:hover { background: $hover; color: #ffffff; border-color: #ffffff; }
QPushButton:pressed, QPushButton:checked { background: $accent; color: $on_acc; border-color: #ffffff; }
QPushButton#primary { background: $accent; color: $on_acc; border: 2px solid #ffffff; font-weight: bold; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: $field; border: 2px solid $sep; border-radius: 0px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 2px solid $accent; }
QProgressBar { background: $field; border: 2px solid $accent; border-radius: 0px; color: $text; }
QProgressBar::chunk { background: $accent; border-radius: 0px; margin: 1px; }
QFrame#topBar { border-bottom: 2px solid $accent; }
QLabel#pageTitle { color: $accent; letter-spacing: 2px; }
QScrollBar::handle:vertical { border-radius: 0px; background: $accent; }
""",
        "chat": """
QFrame#header { background: $paper; border-bottom: 2px solid $accent; }
QLabel#title { color: $accent; }
QLabel#mascotBubble { background: $cream; border: 2px solid $accent; border-radius: 0px; }
QLabel#userBubble { background: $accent; border: 2px solid #ffffff; border-radius: 0px; color: $on_acc; }
QLabel#typingBubble { background: $cream; border: 2px solid $accent; border-radius: 0px; }
QLabel#systemBubble, QLabel#errorBubble { border-radius: 0px; }
QPushButton#chip { background: transparent; border: 1px solid $accent; border-radius: 0px; }
QPushButton#chip:hover { background: $hover; color: #ffffff; }
QLineEdit#input { border: 2px solid $sep; border-radius: 0px; }
QLineEdit#input:focus { border: 2px solid $accent; }
QPushButton#send { border: 2px solid #ffffff; border-radius: 0px; }
""",
        "widget": """
QFrame#card { background: rgba(21, 11, 43, 235); border: 2px solid $accent; border-radius: 0px; }
QFrame#wHeader { background: $paper; border: none; border-bottom: 2px solid $accent; border-radius: 0px; }
QFrame#wHeader QLabel { color: $accent; }
QPushButton#wBtn { color: $accent; }
QPushButton#act { border: 2px solid #ffffff; border-radius: 0px; }
QPushButton#soft { background: transparent; border: 1px solid $accent; border-radius: 0px; }
QPushButton#soft:hover { background: $hover; }
QProgressBar { border: 2px solid $accent; border-radius: 0px; background: $field; }
QProgressBar::chunk { background: $accent; border-radius: 0px; }
""",
    },
    "kertas": {
        "settings": """
QFrame#sideBar { background: $side_bg; border: none; border-right: 2px dashed $text; }
QLabel#sbTitle { color: $text; }
QListWidget#nav::item { border: none; border-bottom: 1px dashed $sep; border-radius: 0px; margin: 0px 8px; }
QListWidget#nav::item:hover { background: $hover; }
QListWidget#nav::item:selected { background: $accent_light; border: none; border-bottom: 3px solid $accent_dark; color: $text; font-weight: bold; }
QGroupBox { background: $cream; border: 1px solid $text; border-radius: 2px; border-bottom-width: 3px; border-right-width: 3px; margin-top: 16px; }
QGroupBox::title { background: $accent_light; border: none; border-radius: 2px; color: $text; padding: 0 8px; left: 12px; }
QPushButton { background: $field; border: 1px dashed $text; border-radius: 3px; color: $text; }
QPushButton:hover { background: $accent_light; border-style: solid; }
QPushButton:pressed, QPushButton:checked { background: $accent_light; border: 2px solid $text; color: $text; font-weight: bold; }
QPushButton#primary { background: $accent; color: $on_acc; border: 2px solid $text; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: $field; border: none; border-bottom: 2px solid $text; border-radius: 0px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: none; border-bottom: 3px solid $accent_dark; background: $accent_light; }
QProgressBar { background: $field; border: 1px dashed $text; border-radius: 2px; color: $text; }
QProgressBar::chunk { background: $accent_light; border-right: 2px solid $text; border-radius: 0px; }
QFrame#topBar { border-bottom: 2px solid $text; }
QLabel#pageTitle { color: $text; }
""",
        "chat": """
QFrame#header { background: $hdr_bg; border-bottom: 2px solid $text; }
QLabel#mascotBubble { background: $cream; border: 1px solid $text; border-radius: 3px; border-bottom-width: 3px; }
QLabel#userBubble { background: $accent_light; border: 1px dashed $text; border-radius: 3px; color: $text; }
QLabel#typingBubble { background: $cream; border: 1px dashed $text; border-radius: 3px; }
QPushButton#chip { background: $accent_light; border: none; border-bottom: 2px solid $text; border-radius: 2px; }
QLineEdit#input { border: none; border-bottom: 2px solid $text; border-radius: 0px; background: $field; }
QPushButton#send { border: 2px solid $text; border-radius: 3px; }
""",
        "widget": """
QFrame#card { background: $cream; border: 1px solid $text; border-radius: 2px; border-bottom-width: 3px; border-right-width: 3px; }
QFrame#wHeader { background: $accent_light; border: none; border-bottom: 1px dashed $text; border-radius: 0px; }
QFrame#wHeader QLabel { color: $text; }
QPushButton#wBtn { color: $text; }
QPushButton#act { border: 2px solid $text; border-radius: 3px; }
QPushButton#soft { background: $field; border: 1px dashed $text; border-radius: 3px; }
QProgressBar { border: 1px dashed $text; border-radius: 2px; background: $field; }
QProgressBar::chunk { background: $accent_light; border-right: 2px solid $text; border-radius: 0px; }
""",
    },
    "aqua": {
        "settings": """
QFrame#sideBar { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #e8f8fd, stop:1 #9fd8ec); border-right: 2px solid $line; }
QListWidget#nav::item { border-radius: 16px; margin: 3px 10px; }
QListWidget#nav::item:selected { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $accent, stop:1 $accent_light); border: 2px solid #ffffff; color: $on_acc; }
QGroupBox { background: $cream; border: 2px solid $line; border-radius: 18px; margin-top: 18px; }
QGroupBox::title { background: $line; color: #ffffff; border: none; border-radius: 10px; padding: 2px 14px; }
QPushButton { border-radius: 16px; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ffffff, stop:1 $sysbg); }
QPushButton#primary { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 $accent_light, stop:1 $accent); color: $on_acc; border: 2px solid #ffffff; }
QPushButton:checked { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 $accent_light, stop:1 $accent); }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { border-radius: 14px; }
QProgressBar { border-radius: 9px; } QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $accent_light, stop:1 $accent); border-radius: 7px; }
QFrame#topBar { border-bottom: 3px solid $line; }
QLabel#pageTitle { color: $line; }
QLabel#sbTitle { color: #0b3a52; letter-spacing: 1px; }
QScrollBar::handle:vertical { background: $accent; border-radius: 5px; }
QScrollBar:vertical { width: 12px; }
""",
        "chat": """
QFrame#header { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2a8fb5, stop:1 #4fc3dc); border-bottom: 2px solid #1f7596; }
QLabel#title, QLabel#subtitle { color: #ffffff; }
QPushButton#iconBtn { color: #ffffff; }
QLabel#mascotBubble { border-radius: 18px; border-bottom-left-radius: 4px; }
QLabel#userBubble { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 $accent_light, stop:1 $accent); border-radius: 18px; border-bottom-right-radius: 4px; }
QPushButton#chip, QPushButton#send, QLineEdit#input { border-radius: 18px; }
""",
        "widget": """
QFrame#card { border-radius: 18px; background: $cream; }
QFrame#wHeader { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2a8fb5, stop:1 #4fc3dc); border: none; border-top-left-radius: 16px; border-top-right-radius: 16px; }
QFrame#wHeader QLabel { color: #ffffff; }
QPushButton#wBtn { color: #ffffff; }
QPushButton#act, QPushButton#soft { border-radius: 14px; }
""",
    },
    "retro": {
        "settings": """
QFrame#sideBar { background: $side_bg; border-right: 4px solid $line; }
QLabel#sbTitle { color: $text; font-weight: bold; }
QListWidget#nav::item { border: 3px solid transparent; border-radius: 12px; margin: 3px 8px; font-weight: bold; }
QListWidget#nav::item:hover { background: #f6e7c8; }
QListWidget#nav::item:selected { background: #d9822b; border: 3px solid $line; color: #fffaf0; }
QGroupBox { background: $cream; border: 3px solid $line; border-radius: 16px; margin-top: 18px; }
QGroupBox::title { background: #d9822b; color: #fffaf0; border: 3px solid $line; border-radius: 12px; padding: 1px 12px; }
QPushButton { border-radius: 14px; border-bottom-width: 5px; background: #fbf0d8; font-weight: bold; }
QPushButton:hover { background: #f3c77a; }
QPushButton:pressed { border-bottom-width: 3px; background: #d9822b; color: #fffaf0; }
QPushButton:checked { background: #d9822b; color: #fffaf0; }
QPushButton#primary { background: #d9822b; color: #fffaf0; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { border-radius: 12px; }
QProgressBar { border-radius: 10px; min-height: 18px; max-height: 18px; }
QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #d9822b, stop:0.33 #d9822b, stop:0.34 #e3b86a, stop:0.66 #e3b86a, stop:0.67 #8a9a3c, stop:1 #8a9a3c); border-radius: 7px; }
QFrame#topBar { border-bottom: 4px double $line; }
QLabel#pageTitle { color: #b5481a; }
""",
        "chat": """
QFrame#header { background: #d9822b; border-bottom: 4px solid $line; }
QLabel#title, QLabel#subtitle { color: #fffaf0; }
QPushButton#iconBtn { color: #fffaf0; }
QLabel#mascotBubble { border-radius: 16px; border-bottom-width: 5px; }
QLabel#userBubble { background: #e3b86a; border-radius: 16px; border-bottom-width: 5px; color: $text; }
QPushButton#chip, QPushButton#send { border-radius: 14px; border-bottom-width: 5px; }
QLineEdit#input { border-radius: 14px; }
""",
        "widget": """
QFrame#card { border-radius: 16px; border-bottom-width: 5px; background: $cream; }
QFrame#wHeader { background: #d9822b; border: none; border-bottom: 3px solid $line; border-top-left-radius: 12px; border-top-right-radius: 12px; }
QFrame#wHeader QLabel { color: #fffaf0; }
QPushButton#wBtn { color: #fffaf0; }
QPushButton#act { border-radius: 12px; border-bottom-width: 5px; }
QPushButton#soft { border-radius: 12px; }
""",
    },
    "terminal": {
        "settings": """
QFrame#sideBar { background: #000000; border-right: 1px solid $line; }
QLabel#sbTitle { color: $text; }
QListWidget#nav::item { border: none; border-radius: 0px; margin: 0px; }
QListWidget#nav::item:hover { background: $hover; }
QListWidget#nav::item:selected { background: $text; color: #000000; border: none; font-weight: bold; }
QGroupBox { background: #000000; border: 1px solid $line; border-radius: 0px; margin-top: 14px; }
QGroupBox::title { background: #000000; border: none; color: $text; padding: 0 6px; left: 8px; }
QPushButton { background: #000000; border: 1px solid $line; border-radius: 0px; color: $text; }
QPushButton:hover { background: $hover; border-color: $text; }
QPushButton:pressed, QPushButton:checked { background: $text; color: #000000; }
QPushButton#primary { background: $text; color: #000000; border: 1px solid $text; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: #000000; border: 1px solid $line; border-radius: 0px; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid $text; }
QProgressBar { background: #000000; border: 1px solid $line; border-radius: 0px; color: $text; }
QProgressBar::chunk { background: $text; border-radius: 0px; margin: 1px; }
QFrame#topBar { border-bottom: 1px solid $line; }
QLabel#pageTitle { color: $text; }
QScrollBar::handle:vertical { border-radius: 0px; background: $line; }
""",
        "chat": """
QFrame#header { background: #000000; border-bottom: 1px solid $line; }
QLabel#mascotBubble { background: #04100a; border: 1px solid $line; border-radius: 0px; }
QLabel#userBubble { background: #000000; border: 1px solid $text; border-radius: 0px; color: $text; }
QLabel#typingBubble, QLabel#systemBubble, QLabel#errorBubble { border-radius: 0px; }
QPushButton#chip { background: #000000; border: 1px solid $line; border-radius: 0px; }
QPushButton#chip:hover { background: $hover; }
QLineEdit#input { background: #000000; border: 1px solid $line; border-radius: 0px; }
QPushButton#send { background: $text; color: #000000; border: none; border-radius: 0px; }
""",
        "widget": """
QFrame#card { background: #000000; border: 1px dotted $text; border-radius: 0px; }
QFrame#wHeader { background: #000000; border: none; border-bottom: 1px dotted $text; border-radius: 0px; }
QFrame#wHeader QLabel { color: $text; font-size: ${fs_s}pt; }
QPushButton#wBtn { color: $text; }
QPushButton#act, QPushButton#soft { background: #000000; border: 1px dashed $text; border-radius: 0px; color: $text; padding: 2px 6px; }
QPushButton#act:hover, QPushButton#soft:hover { background: $text; color: #000000; }
QProgressBar { border: none; border-bottom: 1px solid $line; border-radius: 0px; background: #000000; max-height: 6px; min-height: 6px; color: transparent; }
QProgressBar::chunk { background: $text; border-radius: 0px; }
""",
    },
    "hutan": {
        "settings": """
QFrame#sideBar { background: $side_bg; border: none; border-left: 5px solid #5c4326; }
QLabel#sbTitle { color: #2b3a24; }
QListWidget#nav::item { border: 2px solid transparent; border-radius: 8px; margin: 3px 8px; }
QListWidget#nav::item:hover { background: #d9e2c0; }
QListWidget#nav::item:selected { background: #5c4326; border: 2px solid #3d2c16; color: #ecf1d8; font-weight: bold; }
QGroupBox { background: $cream; border: 2px solid #5c4326; border-radius: 10px; margin-top: 18px; }
QGroupBox::title { background: #5c4326; color: #ecf1d8; border: none; border-radius: 6px; padding: 2px 12px; }
QPushButton { border-radius: 8px; border: 2px solid #5c4326; background: $cream; }
QPushButton:hover { background: #c4d1a4; }
QPushButton:pressed, QPushButton:checked { background: #5c4326; color: #ecf1d8; }
QPushButton#primary { background: #5c7a34; color: #f8faee; border: 2px solid #3d5420; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { border-radius: 7px; border: 2px solid #8a9a64; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 2px solid #5c7a34; }
QProgressBar { border-radius: 7px; border: 2px solid #5c4326; }
QProgressBar::chunk { background: #5c7a34; border-radius: 4px; }
QFrame#topBar { border-bottom: 3px solid #5c4326; }
QLabel#pageTitle { color: #3d5420; font-style: italic; }
QGroupBox { border-style: ridge; border-width: 4px; }
QPushButton { border-style: outset; }
QPushButton:pressed { border-style: inset; }
QLabel#sbSub { color: #3d5420; font-style: italic; }
QScrollBar::handle:vertical { background: #7a5a34; border-radius: 2px; }
QToolTip { background: #ecf1d8; color: #2b3a24; border: 2px solid #5c4326; }
""",
        "chat": """
QFrame#header { background: #7a5a34; border-bottom: 3px solid #5c4326; }
QLabel#title, QLabel#subtitle { color: #ecf1d8; }
QPushButton#iconBtn { color: #ecf1d8; }
QLabel#mascotBubble { border: 2px solid #5c4326; border-radius: 12px; }
QLabel#userBubble { background: #b5c48f; border: 2px solid #5c4326; border-radius: 12px; color: $text; }
QPushButton#send { background: #5c7a34; color: #f8faee; border: 2px solid #3d5420; border-radius: 10px; }
QPushButton#chip, QLineEdit#input { border-radius: 10px; }
""",
        "widget": """
QFrame#card { background: $cream; border: 3px solid #7a5a34; border-radius: 10px; }
QFrame#wHeader { background: #7a5a34; border: none; border-top-left-radius: 7px; border-top-right-radius: 7px; }
QFrame#wHeader QLabel { color: #ecf1d8; }
QPushButton#wBtn { color: #ecf1d8; }
QPushButton#act { background: #5c7a34; color: #f8faee; border: 2px solid #3d5420; border-radius: 8px; }
QPushButton#soft { border-radius: 8px; border: 2px solid #8a9a64; }
""",
    },
}


def _vars(accent=None):
    t = dict(tokens(accent))
    t.pop("paint", None)
    st = t["style"]
    t["bw1"] = 1 if t["bw"] >= 2 and st != "pixel" else t["bw"]
    t["sb_r"] = 0 if st == "pixel" else 4
    t["r_chunk"] = 0 if st == "pixel" else max(0, min(4, t["r_s"] // 2 + 1))
    t["r_handle"] = 0 if st == "pixel" else 7
    t["r_hdr"] = max(0, t["r_l"] - t["bw"])
    t["menu_bg"] = "#ffffff" if st == "kaca" else t["cream"] if st not in ("neon", "terminal") else "#150b2b" if st == "neon" else "#000000"
    t["dlg_bg"] = "#eef2fb" if st == "kaca" else t["paper"]
    ex = _EXTRA.get(st, {})
    for tgt in ("chat", "widget", "settings"):
        # tambahan tema menimpa templat dasar; pilihan 'sudut' pengguna tetap menang atas sudut bawaan tema
        t["x_" + tgt] = Template(ex.get(tgt, "")).safe_substitute(t)
    return t


def settings_qss(accent=None):
    return _SETTINGS.substitute(_vars(accent))


def chat_qss(accent=None):
    return _CHAT.substitute(_vars(accent))


def global_qss(accent=DEFAULT_ACCENT):
    return _GLOBAL.substitute(_vars(accent))


def widget_qss(accent=None):
    return _WIDGET.substitute(_vars(accent))
