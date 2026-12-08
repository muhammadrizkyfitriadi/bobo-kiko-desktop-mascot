"""Menjalankan perintah pengaturan dari chat (lihat setting_commands). Hanya memakai logika murni; tanpa Qt kecuali memperbarui jendela yang terbuka."""
import camera_config as cc
import face_logic as fl
import gesture_logic as gl
import asr_logic as al
import float_mode
import lyrics_fx as fx
import theme
from settings_logic import SettingsController

_PREF_MSG = {
    "activity_reactions": ("Aku akan bereaksi pada jam & aktivitasmu lagi. ⏰", "Oke, aku tidak akan menyapa/mengingatkan berdasarkan jam & aktivitas."),
    "mood_chatter": ("Aku boleh berceloteh sendiri lagi. 💬", "Oke, aku diam saja kalau tidak diajak bicara."),
    "temper_refuse": ("Kalau lagi marah, aku boleh menolak perintah gerak. 😤", "Oke, walau marah aku tetap menurut perintah gerak."),
    "temper_enabled": ("Aku bisa kesal lagi kalau lama dicuekin. 😠", "Oke, aku tidak akan ngambek lagi. 😊"),
}
HELP = ("Semua pengaturan bisa lewat chat. Contoh:\n"
        "• Lirik: \"nyalakan lirik\", \"gaya lirik karaoke\" (mulut/asap/karaoke/melintas), \"ganti gaya lirik\", \"besarkan lirik\", \"lirik telat 1 detik\", \"tes lirik\"\n"
        "• Posisi & huruf lirik: \"lirik di atas\" / \"posisi lirik kanan bawah\" / \"posisi lirik otomatis\", \"jarak lirik dari tepi 100\", \"huruf lirik comic\", \"warna lirik kuning\", \"garis tepi lirik tanpa\", \"lirik lebih transparan\", \"huruf lirik tebal\", \"latar lirik nyala\", \"reset tampilan lirik\"\n"
        "• Subtitle YouTube (cadangan lirik): \"nyalakan subtitle youtube\", \"matikan subtitle youtube\", \"pasang paket subtitle youtube\"\n"
        "• Pengenalan suara (lirik buatan sendiri dari suara lagu): \"nyalakan pengenalan suara\", \"pasang paket pengenalan suara\", \"model pengenalan suara base\", \"bahasa lagu jepang\", \"selalu pakai pengenalan suara\"\n"
        "• Cara bergerak: \"boleh melayang\" / \"jangan melayang, hanya jalan di bawah saja\" (berlaku untuk Bobo & Kiko)\n"
        "• Mode asisten: \"aktifkan mode asisten\" / \"matikan mode asisten\" / \"status mode asisten\" / \"mode asisten tanpa konfirmasi\" (lalu: rangkum layarku, buatkan email ..., catat ..., tanya berkas, buka youtube, salin)\n• Lirik manual: \"pakai lirik: <tempel lirik di sini>\" (boleh berstempel [00:12.00] atau biasa), \"pakai lirik dari file C:\\lagu.lrc\", \"hapus lirik manual\", \"status lirik manual\"\n• Tampilan (tema, bukan cuma warna): \"ganti tema kaca\" / \"tema pixel\" / \"tema gelap\" / \"tema neon\" / \"tema kertas\" / \"tema aqua\" / \"tema retro\" / \"tema terminal\" / \"tema hutan\" / \"tema kawaii\" / \"ganti tema\" (berikutnya), \"sudut tampilan bulat\" / \"sudut kotak\", \"huruf tampilan comic\", \"tampilan lega\" / \"tampilan padat\", \"perbesar teks tampilan\", \"ikuti warna maskot\", \"reset tampilan\"\n"
        "• Tema: \"ganti tema sakura\" (bambu/sakura/langit/jeruk/lavender)\n"
        "• Kebiasaan: \"nyalakan jalan otomatis saat windows menyala\", \"matikan celotehan\", \"matikan fitur ngambek\", \"tingkat baper sabar\"\n"
        "• Pengamat: \"aktifkan pengamat layar\", \"lirik layar tiap 20 menit\", \"matikan pengamat layar\"\n"
        "• Mengacau: \"aktifkan mode mengacau\", \"matikan aksi menggambar saat mengacau\", \"jeda mengacau 60-120 detik\"\n"
        "• Maskot: \"sembunyikan kiko\", \"tampilkan bobo\", \"reset suasana hati bobo\", \"lupakan semua ingatan\"\n"
        "• Kamera: \"nyalakan kamera\", \"pakai profil rapat\", \"pakai mahkota di wajahku\", \"tampilkan bobo di video\", \"ganti stiker jempol jadi 🔥\"\n"
        "• Widget: \"putar musik\", \"buka cuaca\", \"ciutkan semua widget\"\n"
        "• \"apa saja pengaturanmu sekarang\" untuk ringkasan. (Kunci API sengaja tidak bisa lewat chat; pakai ikon 🔑.)")


def _onoff(v):
    return "ON" if v else "OFF"


def run(ctx, cmd):
    """cmd = (op, arg) -> kalimat balasan."""
    op, arg = cmd
    ctl = SettingsController(ctx)
    try:
        return _run(ctx, ctl, op, arg) or ""
    except Exception as e:                                   # perintah salah tidak boleh menjatuhkan chat
        import crashlog
        crashlog.log_current("setting_exec")
        return f"Maaf, pengaturan itu gagal diubah ({type(e).__name__})."


def _run(ctx, ctl, op, arg):
    if op == "help":
        return HELP
    if op == "describe":
        return describe(ctx, ctl)
    if op == "apikey":
        return "Demi keamanan, kunci API tidak bisa diketik lewat chat (bisa tersimpan di riwayat). Klik ikon 🔑 di jendela chat atau Pengaturan → Chat."
    if op.startswith("assist."):
        import assistant_control
        import assistant_logic
        c = assistant_control.AssistantControl(ctx.get("settings"))
        k = op.split(".", 1)[1]
        if k == "on":
            if not c.consented():
                return assistant_logic.CONSENT_TEXT + "\n\nKalau setuju, ketik: \"aku setuju mode asisten\"."
            return c.set_enabled(True)[1]
        if k == "consent":
            return c.set_enabled(True, consent=True)[1]
        return {"off": lambda: c.set_enabled(False)[1], "status": c.status, "confirm": lambda: c.set_confirm_open(arg)}[k]()
    if op.startswith("yt."):
        svc = ctx.get("lyrics")
        if svc is None:
            return "Fitur lirik tidak tersedia."
        c = svc.control
        k = op.split(".", 1)[1]
        if k == "status":
            import yt_source
            miss = yt_source.missing_packages()
            return "Subtitle YouTube: " + ("ON" if c.yt_enabled() else "OFF") + (" · paket belum terpasang: " + ", ".join(miss) if miss else " · paket siap")
        return {"on": lambda: c.set_yt_enabled(True), "off": lambda: c.set_yt_enabled(False), "install": c.install_yt}[k]()
    if op.startswith("asr."):
        svc = ctx.get("lyrics")
        if svc is None:
            return "Fitur lirik tidak tersedia."
        c = svc.control
        k = op.split(".", 1)[1]
        if k == "on":
            if not c.asr_consented():
                return al.CONSENT_TEXT + "\n\nKalau setuju, ketik: \"aku setuju pengenalan suara\"."
            return c.set_asr_enabled(True)[1]
        if k == "consent":
            return c.set_asr_enabled(True, consent=True)[1]
        return {"off": lambda: c.set_asr_enabled(False)[1], "status": lambda: c.asr_status() or "Pengenalan suara: mati.",
                "install": c.install_asr, "model": lambda: c.set_asr_model(arg), "lang": lambda: c.set_asr_lang(arg),
                "always": lambda: c.set_asr_always(arg), "fallback": lambda: c.set_asr_always(False)}[k]()
    if op.startswith("lyrics.") or op == "install.winsdk":
        svc = ctx.get("lyrics")
        if svc is None:
            return "Fitur lirik tidak tersedia."
        c = svc.control
        if op == "install.winsdk":
            return c.install_winsdk()
        return {"on": lambda: c.set_enabled(True), "off": lambda: c.set_enabled(False), "cycle": c.cycle_style,
                "style": lambda: c.set_style(arg), "size": lambda: c.set_size(arg), "resize": lambda: c.resize(arg),
                "shift": lambda: c.shift(arg), "offset": lambda: c.set_offset(arg), "test": c.test, "status": c.status,
                "clear": c.clear_cache, "pos": lambda: c.set_pos(arg), "margin": lambda: c.set_margin(arg),
                "font": lambda: c.set_font(arg), "color": lambda: c.set_color(arg), "outline": lambda: c.set_outline(arg),
                "opacity": lambda: c.set_opacity(arg), "bold": lambda: c.set_bold(arg), "bg": lambda: c.set_bg(arg),
                "resetlook": c.reset_look, "manual": lambda: c.manual_text(arg), "manualfile": lambda: c.manual_file(arg),
                "manualdel": c.manual_remove, "manualinfo": c.manual_info}[op.split(".", 1)[1]]()
    if op in ("float.on", "float.off"):
        return float_mode.set_on(ctx.get("settings"), ctx.get("mascots") or [], op == "float.on")
    if op.startswith("ui."):
        u = ctx.get("ui")
        if u is None:
            return "Pengaturan tampilan tidak tersedia."
        k = op.split(".", 1)[1]
        return {"style": lambda: u.set_style(arg), "cycle": u.cycle_style, "round": lambda: u.set_round(arg), "font": lambda: u.set_font(arg),
                "density": lambda: u.set_density(arg), "size": lambda: u.set_size(arg), "bump": lambda: u.bump_size(arg),
                "reset": u.reset, "maskot": u.use_mascot_accent}[k]()
    if op in ("theme", "theme.cycle"):
        u = ctx.get("ui")
        if u is not None and op == "theme":                     # warna aksen: kini berlaku untuk semua jendela
            return u.set_preset(arg)
        names = list(theme.ACCENT_THEMES)
        cur = ctl.settings.get("ui_theme") if ctl.settings else theme.DEFAULT_THEME
        name = arg if op == "theme" else names[(names.index(cur) + 1) % len(names)] if cur in names else names[0]
        if ctl.settings:
            ctl.settings.set("ui_theme", name)
        try:                                                  # jendela pengaturan yang sedang terbuka ikut berubah
            import settings_window
            if settings_window._instance is not None:
                settings_window._instance._set_theme(name, save=False)
        except Exception:
            pass
        return f"Tema jendela pengaturan: {name} 🎨"
    if op == "autostart":
        return ctl.set_autostart(arg)[1]
    if op == "pref":
        key, on = arg
        ctl.set_pref(key, on)
        return _PREF_MSG[key][0 if on else 1]
    if op == "temper.level":
        ctl.set_temper_level(arg)
        return f"Tingkat baper: {['Sabar', 'Normal', 'Baperan'][arg - 1]}."
    if op.startswith("watch."):
        if op == "watch.on":
            state, msg = ctl.set_watch_enabled(True, consent=False)
            if msg == "Perlu persetujuan.":
                return ctl.consent_text() + "\n\nKalau setuju, ketik: \"aku setuju pengamat layar\"."
            return msg
        if op == "watch.consent":
            return ctl.set_watch_enabled(True, consent=True)[1]
        if op == "watch.minutes":
            ctl.set_watch_numbers(arg, ctl.watch_cap())
            return f"Jeda rata-rata lirikan layar: {ctl.watch_minutes()} menit."
        if op == "watch.cap":
            ctl.set_watch_numbers(ctl.watch_minutes(), arg)
            return f"Batas lirikan layar: {ctl.watch_cap()} kali per hari."
    if op == "chaos.mode":
        if not ctl.chaos_available():
            return "Mode mengacau tidak tersedia."
        mode, on = arg
        import desk_rules as dr
        ctl.set_chaos_mode(mode, on)
        return f"Aksi \"{dr.MODE_LABEL[mode]}\" saat mengacau: {_onoff(on)}."
    if op == "chaos.interval":
        if not ctl.chaos_available():
            return "Mode mengacau tidak tersedia."
        ctl.set_chaos_interval(*arg)
        lo, hi = ctl.chaos_intervals()
        return f"Jeda antar aksi mengacau: {lo}–{hi} detik."
    if op == "visible":
        who, on = arg
        hit = []
        for m in ctl.mascots:
            if who == "all" or m.cfg["name"].lower() == who:
                ctl.set_visible(m.cfg["name"], on)
                hit.append(m.cfg["name"])
        return (" & ".join(hit) + (" kembali tampil. 🐼" if on else " bersembunyi dulu. 🙈")) if hit else "Maskot itu tidak ada."
    if op == "reset.mood":
        names = [m.cfg["name"] for m in ctl.mascots if arg == "all" or m.cfg["name"].lower() == arg]
        for n in names:
            ctl.reset_mood(n)
        return ("Suasana hati, kedekatan, dan aksesori " + " & ".join(names) + " diatur ulang.") if names else "Maskot itu tidak ada."
    if op == "forget":
        ctl.forget_all()
        return "Semua catatan yang kuingat sudah kulupakan. 🧹"
    if op == "widgets.all":
        if ctl.mgr is None:
            return "Widget tidak tersedia."
        ctl.widgets_all(arg)
        return {"collapse": "Semua widget kuciutkan.", "expand": "Semua widget kubentangkan.", "close": "Semua widget kututup."}[arg]
    if op.startswith("cam."):
        return _camera(ctx, op, arg)
    return ""


def _camera(ctx, op, arg):
    cam = ctx.get("camera")
    if cam is None:
        return "Fitur kamera tidak tersedia (" + str(ctx.get("camera_error") or "gagal dimuat") + ")."
    if op == "cam.start":
        if cam.running():
            return "Kamera sudah menyala. 🎥"
        return "Kamera dinyalakan. 🎥 (pilih \"OBS Virtual Camera\" di aplikasi rapatmu)" if cam.start(False) else \
            "Kamera belum bisa dinyalakan. Cek paket & model di Pengaturan → Kamera."
    if op == "cam.stop":
        if not cam.running():
            return "Kamera memang sedang mati."
        cam.stop()
        return "Kamera dihentikan total."
    if op == "cam.fx_on":
        if not cam.running():
            return "Kamera belum menyala. Bilang \"nyalakan kamera\" dulu."
        cam.set_effects(True)
        return "Efek kamera dinyalakan. ✨"
    if op == "cam.install":
        return "Memasang paket kamera... (butuh beberapa menit)" if cam.install_packages() else "Masih ada proses lain berjalan."
    if op == "cam.model":
        return "Mengunduh model... " if cam.download_model() else "Masih ada proses lain berjalan."
    cfg = cam.cfg
    if op == "cam.profile" or op == "cam.profile_name":
        names = [p["name"] for p in cfg["profiles"]]
        if op == "cam.profile_name":
            i, name = arg
            if not 0 <= i < len(names):
                return "Profil itu tidak ada (1–3)."
            cam.rename_profile(i, name)
            return f"Profil {i + 1} sekarang bernama \"{cam.cfg['profiles'][i]['name']}\"."
        tok = arg.lower()
        if tok == "next":
            i = (cfg["active_profile"] + 1) % len(names)
        elif tok.isdigit() and 1 <= int(tok) <= len(names):
            i = int(tok) - 1
        else:
            i = next((k for k, n in enumerate(names) if n.lower() == tok), -1)
        if i < 0:
            return "Profil itu tidak ada. Pilihan: " + ", ".join(names) + "."
        cam.set_profile(i)
        return f"Profil kamera: {cam.cfg['profiles'][i]['name']} ✔"
    if op == "cam.face":
        if arg:
            cam.set_face(on=True)
            return "Aksesori wajah dinyalakan (pilih aksesorinya, mis. \"pakai mahkota di wajahku\")."
        cam.set_face(on=False)
        return "Aksesori wajah dimatikan."
    if op == "cam.face_item":
        item, on = arg
        cam.toggle_face_item(item, on)
        if on:
            cam.set_face(on=True)
        msg = f"{fl.LABEL[item]}: {_onoff(on)}"
        if on and not cam.has_face_model():
            msg += " (model wajah belum diunduh: bilang \"unduh model wajah\")"
        return msg
    if op == "cam.buddy":
        cam.set_buddy(on=arg)
        return "Maskot di pojok video: " + _onoff(arg) + (" 🐼" if arg else "")
    if op == "cam.buddy_who":
        cam.set_buddy(who=arg, on=True)
        return f"Di video: {arg}."
    if op == "cam.buddy_corner":
        cam.set_buddy(corner=arg, on=True)
        return f"Maskot di video pindah ke pojok {arg}."
    if op == "cam.buddy_size":
        cam.set_buddy(size=max(8, min(35, arg)))
        return f"Ukuran maskot di video: {cam.cfg['buddy']['size']}%."
    if op == "cam.gesture_sticker":
        g, e = arg
        cam.set_gesture(g, sticker="emoji:" + e, on=True)
        return f"Stiker gestur {gl.LABEL[g]} sekarang {e}"
    if op == "cam.gesture_on":
        g, on = arg
        cam.set_gesture(g, on=on)
        return f"Gestur {gl.LABEL[g]}: {_onoff(on)}"
    return ""


def describe(ctx, ctl):
    L = []
    svc = ctx.get("lyrics")
    if svc is not None:
        c = svc.control
        L.append(f"🎤 Lirik: {_onoff(c.enabled())}, gaya {fx.STYLE_LABEL[c.style()]}, ukuran {c.size()}, geser {c.offset()} ms")
        lo = c.look()
        L.append(f"🔤 Lirik: posisi {fx.POS_LABEL[c.pos()]}, jarak tepi {c.margin()} px, huruf {lo['font']}{' tebal' if lo['bold'] else ''}, warna {lo['color']}, garis tepi {lo['outline']}, kepekatan {lo['opacity']}%, latar {_onoff(lo['bg'])}")
    if svc is not None:
        c = svc.control
        L.append(f"📺 Subtitle YouTube: {_onoff(c.yt_enabled())}")
        L.append(f"🎧 Pengenalan suara: {_onoff(c.asr_enabled())}" + (f", model {c.asr_model()}, bahasa {al.LANGS[c.asr_lang()]}, {'selalu' if c.asr_always() else 'hanya bila lirik online tidak ada'}" if c.asr_enabled() else ""))
    L.append("☁ Gerak: " + ("boleh melayang di layar" if float_mode.is_on(ctx.get("settings")) else "hanya berjalan di bawah"))
    u = ctx.get("ui")
    if u is not None:
        L.append(u.describe())
    L.append(f"🎨 Tema: {ctl.settings.get('ui_theme') if ctl.settings else '-'}")
    L.append(f"🏠 Jalan otomatis: {_onoff(ctl.autostart_on())} · Reaksi aktivitas: {_onoff(ctl.pref('activity_reactions'))} · Celotehan: {_onoff(ctl.pref('mood_chatter'))}")
    L.append(f"😠 Ngambek: {_onoff(ctl.pref('temper_enabled'))} (tingkat {['Sabar', 'Normal', 'Baperan'][ctl.temper_level() - 1]}, menolak perintah {_onoff(ctl.pref('temper_refuse'))})")
    if ctl.watch_available():
        L.append(f"👀 Pengamat layar: {_onoff(ctl.watch_enabled())} (±{ctl.watch_minutes()} menit, maks {ctl.watch_cap()}/hari)")
    if ctl.chaos_available():
        on = [lbl for _k, lbl, v in ctl.chaos_modes() if v]
        L.append(f"🌀 Mengacau: {_onoff(ctl.chaos_enabled())} — aksi: {', '.join(on) or 'tidak ada'}")
    cam = ctx.get("camera")
    if cam is not None:
        c = cam.cfg
        L.append(f"📷 Kamera: {'menyala' if cam.running() else 'mati'}, profil {cc.profile_name(c)}, aksesori wajah {_onoff(c['face']['on'])}, maskot di video {_onoff(c['buddy']['on'])}")
    vis = [f"{r['name']} {'tampil' if r['visible'] else 'sembunyi'}" for r in ctl.mascot_rows()]
    if vis:
        L.append("🐼 " + ", ".join(vis))
    if ctl.mgr is not None:
        op = [lbl for _k, lbl, on in ctl.widget_rows() if on]
        L.append("🧩 Widget terbuka: " + (", ".join(op) or "tidak ada"))
    return "\n".join(L)
