"""Pengatur 'kehidupan' maskot: mood & kedekatan, reaksi pada aktivitas, memberi makan, aksesori, mini-game."""
import datetime
import os
import random

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor, QGuiApplication

import accessories
import activity as act
import mood_logic as ml
import props

DEFAULT_LINES = {
    "feed": ["Bambu! Terima kasih!", "Nyam nyam, enak!"],
    "feed_drop": ["Wah, langsung ke mulut!"],
    "feed_lost": ["Yah, keduluan...", "Aku nggak kebagian..."],
    "dress_on": ["Bagus nggak?", "Wah, aku jadi gaya!"],
    "dress_off": ["Oke, kulepas."],
    "win": ["Aku menang!", "Yeay, juara!"],
    "lose": ["Yah, kalah...", "Lain kali aku menang!"],
    "user_win": ["Kamu hebat!", "Wah, kamu cepat banget!"],
    "race_ready": ["Siap-siap..."],
    "race_pick_ok": ["Tebakanmu benar! 🎉"],
    "race_pick_bad": ["Yah, tebakanmu meleset."],
}

CATCH_SECONDS = 30.0


def line(m, key):
    pool = (m.cfg.get("life_lines") or {}).get(key) or DEFAULT_LINES.get(key) or [""]
    return random.choice(pool).replace("{friend}", (m.friends[0].cfg["name"] if m.friends else "teman"))


class LifeSystem:
    def __init__(self, mascots, base_dir):
        self.mascots = mascots
        self.store = ml.LifeStore(os.path.join(base_dir, "life_state.json"))
        self.moods = {}
        for m in mascots:
            mood = self.store.load(m.cfg["name"])
            self.moods[m.cfg["name"]] = mood
            m.mood = mood
            m.life = self
        self.activity = act.Activity()
        self.settings = None          # app_settings.AppSettings (diisi main)
        self.camera = None            # camera_controller.CameraController (diisi main)
        self.temper_next = {}
        self.refused_in_row = 0
        self.bamboo = None
        self.game = None
        self.ball = self.hud = self.flag = None
        self.say_clock = random.uniform(60, 120)
        self.save_clock = 0.0
        self.timer = QTimer()
        self.timer.timeout.connect(lambda: self.tick(1.0))
        self.timer.start(1000)
        self.game_timer = QTimer()
        self.game_timer.timeout.connect(self.game_tick)

    # ----- umum
    def hour(self):
        return datetime.datetime.now().hour

    def busy(self, m):
        return m.state in ("drag", "fall", "land") or m.chatting

    def speaker(self):
        free = [m for m in self.mascots if not self.busy(m)]
        return random.choice(free) if free else None

    def save(self):
        return self.store.save(self.moods)

    # ----- detik demi detik
    def tick(self, dt):
        idle = act.idle_seconds()
        active = True if idle is None else idle < 120
        rate = ml.TEMPER_RATE.get(int(self.settings.get("temper_level")) if self.settings else 2, 1.0)
        on = self.pref("temper_enabled")
        for m in self.mascots:
            m.mood.tick(dt)
            m.mood.tick_temper(dt, active, rate * float(m.cfg.get("temper_rate", 1.0)), on)
        try:
            self.temper_tick(dt, on, active)
        except Exception:
            pass
        self.save_clock += dt
        if self.save_clock >= 60:
            self.save_clock = 0.0
            self.save()
        self.say_clock -= dt
        if self.say_clock <= 0:
            self.say_clock = random.uniform(120, 240)
            self.mood_chatter()
        try:
            for ev in self.activity.update(dt, act.idle_seconds(), self.hour(), datetime.date.today()):
                self.on_activity(ev)
        except Exception:
            pass

    # ----- ngambek
    def tlines(self, m, key):
        pool = ((m.cfg.get("temper_lines") or {}).get(key)) or ml.DEFAULT_TEMPER_LINES.get(key) or []
        return random.choice(pool) if pool else ""

    def chaos_multiplier(self):
        """Pengali jadwal mode mengacau: makin kesal makin sering (hanya berlaku bila pengguna sudah mengaktifkan mode mengacau)."""
        if not self.pref("temper_enabled"):
            return 1.0
        return max((ml.CHAOS_MULT[m.mood.temper()] for m in self.mascots), default=1.0)

    def temper_tick(self, dt, on, active):
        for m in self.mascots:
            if m.mood.reconciled:
                m.mood.reconciled = False
                self.reconcile(m)
        if not on or not active or self.game:
            return
        for m in self.mascots:
            name = m.cfg["name"]
            st = m.mood.temper()
            if st == 0:
                self.temper_next[name] = 60.0
                continue
            self.temper_next[name] = self.temper_next.get(name, 60.0) - dt
            if self.temper_next[name] > 0:
                continue
            self.temper_next[name] = random.uniform(*{1: (90, 150), 2: (60, 100), 3: (40, 70)}[st])
            if self.busy(m) or m.state not in ("idle", "hover", "sit", "look", "walk", "follow"):
                continue
            other = next((o for o in self.mascots if o is not m and o.mood.temper() == 0 and o.mood.quiet < 180), None)
            if other is not None and random.random() < 0.5:
                m.say(self.tlines(m, "cemburu").format(other=other.cfg["name"]), 5000)
                continue
            m.say(self.tlines(m, ("kesal", "marah", "ngamuk")[st - 1]), 5000)
            acts = m.available_actions()
            if st == 1 and random.random() < 0.4 and m.state != "follow":
                m.start_follow(announce=False)           # menguntit kursor minta perhatian
            elif st >= 2:
                pick = [a for a in (("jump", "run", "roll", "flip") if st == 3 else ("jump", "run")) if a in acts]
                if pick:
                    m.queue_commands([(random.choice(pick), None)])

    def reconcile(self, m):
        m.mood.bond += 2.0
        m.mood.dirty = True
        m.say(self.tlines(m, "damai"), 5000)
        if "wave" in m.available_actions() and m.state in ("idle", "hover", "sit", "look"):
            m.queue_commands([("wave", None)])

    def temper_refuse(self, m):
        """True bila maskot menolak perintah gerak karena sedang kesal. Maksimal 2 penolakan berturut-turut, lalu mengalah."""
        if not (self.pref("temper_enabled") and self.pref("temper_refuse")):
            return False
        if self.refused_in_row >= 2:
            self.refused_in_row = 0
            return False
        if random.random() < ml.REFUSE_CHANCE.get(m.mood.temper(), 0.0):
            self.refused_in_row += 1
            return True
        self.refused_in_row = 0
        return False

    def sorry(self, m):
        mood = m.mood
        if mood.temper() == 0:
            return self.tlines(m, "maaf_santai")
        mood.event("sorry")
        mood.event("pet")
        return self.tlines(m, "maaf_ok")

    def pref(self, key):
        return True if self.settings is None else bool(self.settings.get(key))

    def mood_chatter(self):
        if not self.pref("mood_chatter"):
            return
        m = self.speaker()
        if m is None or self.game or m.state not in ("idle", "hover", "sit", "look"):
            return
        n = m.mood.name(self.hour())
        pool = (m.cfg.get("mood_lines") or {}).get(n) or ml.DEFAULT_LINES.get(n)
        if pool and random.random() < 0.6:
            m.say(random.choice(pool), 4500)

    # ----- reaksi aktivitas
    def on_activity(self, ev):
        if self.game or not self.pref("activity_reactions"):
            return
        if ev == "away":
            for m in self.mascots:
                if m.state in ("idle", "hover", "sit", "look") and random.random() < 0.7:
                    m.queue_commands([("sleep", None)])
            return
        sp = self.speaker()
        if sp is None:
            return
        pool = (sp.cfg.get("activity_lines") or {}).get(ev) or act.DEFAULT_ACTIVITY_LINES.get(ev) or []
        text = random.choice(pool) if pool else ""
        if ev == "back":
            for m in self.mascots:
                if m.state == "sleep":
                    m.set_state(m.idle_state())
            sp.mood.event("pet")
            if text:
                sp.alert(text)
        elif ev == "late_night":
            if text:
                sp.say(text, 7000)
            if sp.state in ("idle", "hover", "sit", "look"):
                sp.queue_commands([("sleep" if random.random() < 0.4 else "yawn", None)])
        elif ev == "long_work":
            if text:
                sp.alert(text)
        elif text:
            sp.say(text, 6000)

    # ----- memberi makan
    def feed(self):
        if self.game:
            return "Lagi main game, selesaikan dulu ya!"
        if self.bamboo is not None and not self.bamboo.eaten:
            return "Bambunya masih ada di layar, lihat dong! 🎋"
        pos = QCursor.pos()
        b = props.Bamboo()
        b.on_land = self._bamboo_landed
        b.on_drop = self._bamboo_dropped
        b.drop_at(pos.x(), pos.y() - 120)
        self.bamboo = b
        return "Bambu segar dijatuhkan! Seret ke maskot atau tunggu mereka datang 🎋"

    def _bamboo_dropped(self, b):
        rect = b.frameGeometry()
        for m in self.mascots:
            if m.frameGeometry().intersects(rect) and not b.eaten:
                self._eat(m, b, direct=True)
                return

    def _bamboo_landed(self, b):
        if b.eaten:
            return
        cx = b.center_x()
        order = sorted((m for m in self.mascots if not self.busy(m)), key=lambda m: abs(m.center()[0] - cx))
        for m in order:
            tx = cx - m.width() / 2.0
            m.go_to(tx, pose="run", speed=m.cfg["run_speed"] * 0.8,
                    done=lambda m=m: self._eat(m, b), abort=None, timeout=25.0,
                    fail=lambda m=m: m.say(line(m, "feed_lost"), 3000))

    def _eat(self, m, b, direct=False):
        if b.eaten:
            m.say(line(m, "feed_lost"), 3000)
            m.set_state(m.idle_state())
            return
        b.finish()
        self.bamboo = None
        m.set_state("eat")
        m.say(line(m, "feed_drop" if direct else "feed"), 3000)
        m.mood.event("feed")
        for o in self.mascots:
            if o is not m:
                o.mood.event("friend")

    # ----- aksesori
    def dress(self, m, item, on):
        if item == "all":
            m.mood.worn = []
            m.refresh_look()
            m.mood.dirty = True
            return f"{m.cfg['name']} melepas semua aksesori."
        item = accessories.normalize(item)
        if item is None:
            return "Aksesori itu belum ada. Pilihan: " + ", ".join(accessories.ITEMS) + "."
        worn = m.mood.worn
        if on and item not in worn:
            if item in ("kacamata", "kacamata hitam"):     # satu kacamata saja
                worn[:] = [w for w in worn if w not in ("kacamata", "kacamata hitam")]
            if item in ("topi", "mahkota"):
                worn[:] = [w for w in worn if w not in ("topi", "mahkota")]
            worn.append(item)
            m.mood.event("dress")
            m.say(line(m, "dress_on"), 3000)
        elif not on and item in worn:
            worn.remove(item)
            m.say(line(m, "dress_off"), 2500)
        m.mood.dirty = True
        m.refresh_look()
        return f"{m.cfg['name']} {'memakai' if on else 'melepas'} {item}."

    # ----- status
    def status(self, m=None):
        ms = [m] if m is not None else self.mascots
        return "\n".join(x.mood.status_text(x.cfg["name"], self.hour()) for x in ms)

    # ----- perintah dari chat / menu
    def execute(self, m, cmd):
        kind, arg = cmd
        if kind == "feed":
            return self.feed()
        if kind == "status":
            return self.status()
        if kind == "dress":
            item, on = arg
            return self.dress(m, item, on)
        if kind == "settings":
            op = getattr(m, "open_settings", None)
            if op:
                op()
                return "Jendela pengaturan dibuka ⚙"
            return "Pengaturan tidak tersedia."
        if kind == "camera":
            cam = getattr(self, "camera", None)
            if cam is None or not cam.running():
                return "Kamera sedang tidak aktif."
            cam.set_effects(False)
            return "Efek kamera kumatikan. 🎥✋ (kamera tetap tampil polos; hentikan total di Pengaturan → Kamera)"
        if kind == "sorry":
            return self.sorry(m)
        if kind == "watch":
            if self.settings is not None:
                self.settings.set("watch_enabled", False)
            return "Oke, aku tidak akan melirik layarmu lagi. 👀✋ (bisa dinyalakan lagi di Pengaturan)"
        if kind == "memory":
            mem = getattr(m, "memory", None)
            return ("Yang kuingat:\n" + mem.status_text()) if mem is not None else "Aku belum punya ingatan."
        if kind == "chaos":
            ch = getattr(m, "chaos", None)
            return ch.execute(arg) if ch is not None else "Mode mengacau tidak tersedia."
        if kind == "game":
            gk, pick = arg
            return self.start_catch() if gk == "catch" else self.start_race(pick)
        return ""

    # ----- permainan
    def area(self):
        return (QGuiApplication.primaryScreen()).availableGeometry()

    def stop_game(self, announce=True):
        g = self.game
        if not g:
            return
        self.game = None
        self.game_timer.stop()
        for w in (self.ball, self.hud, self.flag):
            if w is not None:
                w.hide()
                w.deleteLater()
        self.ball = self.hud = self.flag = None
        for m in self.mascots:
            if m.state == "errand":
                m.errand = None
            m.obey = False
            m.set_state(m.idle_state())
        if announce:
            self._finish_report(g)

    # --- tangkap bola
    def start_catch(self):
        if self.game:
            return "Permainan masih berjalan!"
        if self.bamboo is not None and not self.bamboo.eaten:
            return "Habiskan bambunya dulu ya 🎋"
        area = self.area()
        scores = {"Kamu": 0}
        for m in self.mascots:
            scores[m.cfg["name"]] = 0
        self.game = {"kind": "catch", "t": CATCH_SECONDS, "scores": scores, "caught": 0}
        self.ball = props.Ball()
        self.ball.on_click = self._ball_clicked
        self.ball.respawn(area, self._ball_speed())
        self.hud = props.Hud()
        self.hud.show()
        for m in self.mascots:
            m.obey = True
            m.go_to(lambda: self.ball.center(), pose="run", speed=m.cfg["run_speed"] * 0.9, air=True, timeout=CATCH_SECONDS + 5)
            m.say("Kejar bolanya!", 1800)
        self.game_timer.start(16)
        self._hud()
        return "Tangkap bola dimulai! Klik bolanya secepat mungkin ⚽ (30 detik)"

    def _ball_speed(self):
        return min(420.0, 190.0 + 18.0 * (self.game or {}).get("caught", 0))

    def _hud(self):
        g = self.game
        if not g or self.hud is None:
            return
        parts = "  ".join(f"{k} {v}" for k, v in g["scores"].items())
        self.hud.set_text(f"⚽ {max(0, int(g['t'] + 0.99))} dtk   {parts}")

    def _ball_clicked(self):
        g = self.game
        if g and g["kind"] == "catch":
            g["scores"]["Kamu"] += 1
            self._ball_scored()

    def _ball_scored(self):
        g = self.game
        g["caught"] += 1
        self.ball.respawn(self.area(), self._ball_speed())
        self._hud()

    def game_tick(self):
        g = self.game
        if not g:
            return
        dt = 0.016
        if g["kind"] == "catch":
            g["t"] -= dt
            self.ball.step(dt, self.area(), self._ball_speed())
            bx, by = self.ball.center()
            for m in self.mascots:
                if m.state == "errand" and m.frameGeometry().adjusted(10, 10, -10, -10).contains(int(bx), int(by)):
                    g["scores"][m.cfg["name"]] += 1
                    m.say(random.choice(["Dapat!", "Hap!", "Yeay!"]), 1000)
                    self._ball_scored()
                    break
            self._hud()
            for m in self.mascots:                         # mascot yang terseret/terlepas ikut lagi
                if m.state in ("idle", "hover") and not self.busy(m):
                    m.go_to(lambda: self.ball.center(), pose="run", speed=m.cfg["run_speed"] * 0.9, air=True, timeout=CATCH_SECONDS + 5)
            if g["t"] <= 0:
                self.stop_game(True)
        elif g["kind"] == "race":
            self._race_tick(dt)

    def _finish_report(self, g):
        if g["kind"] != "catch":
            return
        sc = g["scores"]
        best = max(sc.values())
        winners = [k for k, v in sc.items() if v == best]
        ms = {m.cfg["name"]: m for m in self.mascots}
        for m in self.mascots:
            m.mood.event("game")
        if best == 0:
            msg = "Tidak ada yang kena bola, seri!"
        elif "Kamu" in winners and len(winners) == 1:
            msg = f"Kamu menang! ({best} tangkapan) 🎉"
            for m in self.mascots:
                m.say(line(m, "user_win"), 4000)
                m.mood.event("game_win")
        else:
            wn = [w for w in winners if w != "Kamu"]
            msg = f"{' & '.join(wn)} menang dengan {best} tangkapan!"
            for k in wn:
                ms[k].say(line(ms[k], "win"), 4000)
                ms[k].queue_commands([("dance", None)])
                ms[k].mood.event("game_win")
            for k, m in ms.items():
                if k not in wn:
                    m.say(line(m, "lose"), 3500)
        if self.mascots:
            self.mascots[0].say(msg, 7000)
        self.last_report = msg

    # --- balapan
    def start_race(self, pick=None):
        if self.game:
            return "Permainan masih berjalan!"
        if len(self.mascots) < 2:
            return "Balapan butuh minimal dua maskot."
        if self.bamboo is not None and not self.bamboo.eaten:
            return "Habiskan bambunya dulu ya 🎋"
        a = self.area()
        racers = self.mascots[:2]
        start_x = a.left() + 40
        finish_x = a.right() - 80 - racers[0].width()
        names = {m.cfg["name"].lower(): m for m in racers}
        self.game = {"kind": "race", "phase": "line", "racers": racers, "pick": names.get(pick) if pick else None,
                     "finish_x": finish_x, "order": [], "t": 0.0, "surge": 0.0, "ready": set(), "timeout": 40.0}
        self.flag = props.Flag()
        self.flag.put(finish_x + racers[0].width() + 10, a.bottom() - self.flag.height() + 1)
        self.flag.show()
        self.hud = props.Hud()
        self.hud.show()
        self.hud.set_text("🏁 Balapan! Menuju garis start...")
        for i, m in enumerate(racers):
            m.obey = True
            gx = start_x + i * (m.width() + 8)
            m.go_to(gx, pose="walk", speed=m.cfg["run_speed"] * 0.7, done=lambda m=m: self._at_line(m), timeout=30.0,
                    abort=self._race_cancel)
        self.game_timer.start(16)
        extra = f" Kamu menjagokan {pick.capitalize()}." if pick else ""
        return "Balapan dimulai! 🏁" + extra

    def _race_cancel(self):
        if self.game and self.game["kind"] == "race" and self.game["phase"] != "over":
            self.game["phase"] = "over"
            QTimer.singleShot(50, lambda: self.stop_game(False))
            if self.mascots:
                self.mascots[0].say("Balapan dibatalkan.", 2500)

    def _at_line(self, m):
        g = self.game
        if not g or g["kind"] != "race":
            return
        m.face(1)
        m.set_state("idle")
        m.obey = True
        g["ready"].add(m)
        if len(g["ready"]) == len(g["racers"]) and g["phase"] == "line":
            g["phase"] = "countdown"
            for i, word in enumerate(("3", "2", "1", "Mulai!")):
                QTimer.singleShot(900 * (i + 1), lambda w=word, last=(i == 3): self._countdown(w, last))

    def _countdown(self, word, last):
        g = self.game
        if not g or g["phase"] != "countdown":
            return
        if self.hud is not None:
            self.hud.set_text(f"🏁 {word}")
        for m in g["racers"]:
            m.say(word, 700)
        if last:
            g["phase"] = "run"
            for m in g["racers"]:
                m.go_to(g["finish_x"], pose="run", speed=self._race_speed(m), done=lambda m=m: self._crossed(m),
                        timeout=40.0, abort=self._race_cancel)

    def _race_speed(self, m, surge=1.0):
        base = 240.0 * (0.88 + 0.24 * m.cfg["run_speed"] / 280.0)
        return base * surge

    def _race_tick(self, dt):
        g = self.game
        if g["phase"] == "run":
            g["surge"] -= dt
            if g["surge"] <= 0:
                g["surge"] = 0.4
                for m in g["racers"]:
                    if m.errand:
                        m.errand["speed"] = self._race_speed(m, random.uniform(0.55, 1.45))
            if g["order"] and g["t"] > 0:
                g["t"] -= dt
                if g["t"] <= 0:
                    self._race_over()
        elif g["phase"] == "line":
            g["timeout"] -= dt
            if g["timeout"] <= 0:
                self._race_cancel()

    def _crossed(self, m):
        g = self.game
        if not g or m in g["order"]:
            return
        g["order"].append(m)
        m.set_state("idle")
        if len(g["order"]) == 1:
            g["t"] = 6.0                        # tunggu yang kedua paling lama 6 detik
            if self.hud is not None:
                self.hud.set_text(f"🏁 {m.cfg['name']} juara!")
        if len(g["order"]) == len(g["racers"]):
            self._race_over()

    def _race_over(self):
        g = self.game
        if not g or g["phase"] == "over":
            return
        g["phase"] = "over"
        order = list(g["order"])
        winner = order[0] if order else g["racers"][0]
        for m in g["racers"]:
            m.mood.event("game")
            if m is winner:
                m.mood.event("game_win")
                m.say(line(m, "win"), 4000)
                m.queue_commands([("dance", None)])
            else:
                m.say(line(m, "lose"), 4000)
                m.queue_commands([("sit", None)])
        pick = g["pick"]
        msg = f"{winner.cfg['name']} juara balapan!"
        if pick is not None:
            msg += " " + (line(winner, "race_pick_ok") if pick is winner else line(winner, "race_pick_bad"))
        self.last_report = msg
        if self.hud is not None:
            self.hud.set_text("🏁 " + msg)
        QTimer.singleShot(5000, lambda: self.stop_game(False))
