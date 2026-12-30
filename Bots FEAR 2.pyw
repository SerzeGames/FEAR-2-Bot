"""Fenêtre pour ajouter, modifier et retirer les bots de FEAR 2 (double-clic)."""
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
import unicodedata
from tkinter import messagebox, ttk

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from f2 import query  # noqa: E402

NONE = 0xFF
BUDGET = 15
# index in the game's list, French name, cost (read again from the game once connected)
GUNS = [
    [0, "Pistolet", 1],
    [4, "Fusil à pompe", 2],
    [7, "Pistolet mitrailleur", 3],
    [3, "Hammerhead", 4],
    [5, "Fusil à pompe automatique", 5],
    [2, "Fusil semi-automatique", 7],
    [1, "Fusil d'assaut", 8],
    [6, "Fusil de sniper", 9],
]
GRENADES = [
    [8, "Grenade EMP", 1],
    [9, "Grenade incendiaire", 2],
    [10, "Grenade à fragmentation", 3],
    [11, "Mine de proximité", 4],
]
CLASSES = [
    [0, "Éclaireur (sans armure)", 0],
    [1, "Soldat (armure légère)", 4],
    [2, "Tank (armure lourde)", 8],
]
MEDKIT = [3, "Trousse de soin", 3]
TEAMS = [("Replica", "replica"), ("ATC", "atc")]
# aim and reaction of the bot, 0..100 for the game
LEVELS = [(0, "Débutant"), (25, "Facile"), (50, "Normal"), (75, "Difficile"), (100, "Expert")]
# names of the weapons in the game -> what the list shows
HELD = {
    "Pistol": "Pistolet", "Shotgun": "Fusil à pompe", "Submachinegun": "Pistolet mitrailleur",
    "Nail Gun": "Hammerhead", "Shotgun_Clip": "Pompe automatique", "Semi-auto rifle": "Semi-automatique",
    "Assault Rifle": "Fusil d'assaut", "Sniper Rifle": "Sniper", "FlameThrower": "Lance-flammes",
    "Energy_Weapon": "Plasma", "Missile Launcher": "Lance-missiles", "Laser": "Laser",
    "Dual Pistols": "Deux pistolets",
}


def kit_hex(first, second, grenades, medkit, armour):
    g = (list(grenades) + [NONE] * 4)[:4]
    slots = [first, second] + g + [0, 0, 0, NONE, MEDKIT[0] if medkit else NONE, armour]
    return "".join("%02X" % v for v in slots)


def read_kit(text):
    v = bytes.fromhex(text)
    return v[0], v[1], [g for g in v[2:6] if g != NONE], MEDKIT[0] in v[9:11], v[11]


def level_name(value):
    return min(LEVELS, key=lambda l: abs(l[0] - value))[1]


def clean_name(text):
    """The game channel takes plain ASCII; a space travels as '~'."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9 _\-\[\]().!]", "", text).strip()[:20].replace(" ", "~")


class Window(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bots FEAR 2")
        self.resizable(False, True)
        self.jobs, self.results = queue.Queue(), queue.Queue()
        self.bots, self.connected, self.costs_read = {}, None, False
        self.name = tk.StringVar(value="Bot3")
        self.team = tk.StringVar(value="replica")
        self.first = tk.StringVar()
        self.second = tk.StringVar()
        self.level = tk.StringVar(value="Normal")
        self.klass = tk.IntVar(value=0)
        self.medkit = tk.BooleanVar(value=False)
        self.no_bonus = tk.BooleanVar(value=False)
        self.melee = tk.BooleanVar(value=True)
        self.grenades = {g[0]: tk.BooleanVar(value=False) for g in GRENADES}
        self.status = tk.StringVar(value="Recherche de la partie...")
        self.build()
        self.labels()
        self.first.set(self.gun_label(7))
        self.second.set(self.gun_label(4))
        for v in [self.first, self.second, self.klass, self.medkit] + list(self.grenades.values()):
            v.trace_add("write", lambda *_: self.points())
        self.points()
        threading.Thread(target=self.work, daemon=True).start()
        self.after(100, self.collect)
        self.refresh()

    # ------------------------------------------------------------ layout
    def build(self):
        pad = {"padx": 8, "pady": 4}
        form = ttk.LabelFrame(self, text="Bot")
        form.grid(row=0, column=0, sticky="nsew", **pad)
        ttk.Label(form, text="Nom").grid(row=0, column=0, sticky="w", **pad)
        ttk.Entry(form, textvariable=self.name, width=24).grid(row=0, column=1, sticky="we", **pad)
        ttk.Label(form, text="Équipe").grid(row=1, column=0, sticky="w", **pad)
        teams = ttk.Frame(form)
        teams.grid(row=1, column=1, sticky="w", **pad)
        for text, value in TEAMS:
            ttk.Radiobutton(teams, text=text, value=value, variable=self.team).pack(side="left", padx=(0, 12))
        ttk.Label(form, text="Classe").grid(row=2, column=0, sticky="nw", **pad)
        self.class_box = ttk.Frame(form)
        self.class_box.grid(row=2, column=1, sticky="w", **pad)
        self.class_buttons = []
        for c in CLASSES:
            b = ttk.Radiobutton(self.class_box, value=c[0], variable=self.klass)
            b.pack(anchor="w")
            self.class_buttons.append(b)
        ttk.Label(form, text="Arme 1").grid(row=3, column=0, sticky="w", **pad)
        self.first_box = ttk.Combobox(form, textvariable=self.first, state="readonly", width=32)
        self.first_box.grid(row=3, column=1, sticky="we", **pad)
        ttk.Label(form, text="Arme 2").grid(row=4, column=0, sticky="w", **pad)
        self.second_box = ttk.Combobox(form, textvariable=self.second, state="readonly", width=32)
        self.second_box.grid(row=4, column=1, sticky="we", **pad)
        ttk.Label(form, text="Grenades").grid(row=5, column=0, sticky="nw", **pad)
        box = ttk.Frame(form)
        box.grid(row=5, column=1, sticky="w", **pad)
        self.grenade_buttons = []
        for g in GRENADES:
            b = ttk.Checkbutton(box, variable=self.grenades[g[0]])
            b.pack(anchor="w")
            self.grenade_buttons.append(b)
        ttk.Label(form, text="Soin").grid(row=6, column=0, sticky="w", **pad)
        self.medkit_button = ttk.Checkbutton(form, variable=self.medkit)
        self.medkit_button.grid(row=6, column=1, sticky="w", **pad)
        ttk.Label(form, text="Difficulté (visée)").grid(row=7, column=0, sticky="w", **pad)
        ttk.Combobox(form, textvariable=self.level, state="readonly", width=32,
                     values=[l[1] for l in LEVELS]).grid(row=7, column=1, sticky="we", **pad)
        ttk.Checkbutton(form, text="Ne ramasse pas les armes bonus (sauf en cas d'urgence)",
                        variable=self.no_bonus).grid(row=8, column=0, columnspan=2, sticky="w", **pad)
        ttk.Checkbutton(form, text="Mêlée au corps à corps (coup d'arme, glissade, coup de pied sauté)",
                        variable=self.melee).grid(row=9, column=0, columnspan=2, sticky="w", **pad)
        self.points_label = tk.Label(form, font=("Segoe UI", 11, "bold"))
        self.points_label.grid(row=10, column=0, columnspan=2, **pad)
        self.add_button = ttk.Button(form, text="Ajouter ce bot", command=self.add)
        self.add_button.grid(row=11, column=0, columnspan=2, sticky="we", **pad)

        right = ttk.LabelFrame(self, text="Bots dans la partie")
        right.grid(row=0, column=1, sticky="nsew", **pad)
        right.rowconfigure(0, weight=1)
        columns = [("name", "Nom", 110), ("team", "Équipe", 65), ("class", "Classe", 75), ("level", "Visée", 70), ("bonus", "Bonus", 50), ("melee", "Mêlée", 50), ("weapon", "Arme en main", 130), ("health", "Vie", 50)]
        self.table = ttk.Treeview(right, columns=[c[0] for c in columns], show="headings", height=12, selectmode="browse")
        for key, text, width in columns:
            self.table.heading(key, text=text)
            self.table.column(key, width=width, anchor="w")
        self.table.grid(row=0, column=0, columnspan=2, sticky="nsew", **pad)
        self.table.bind("<<TreeviewSelect>>", self.selected)
        self.change_button = ttk.Button(right, text="Appliquer ces réglages au bot choisi", command=self.change)
        self.change_button.grid(row=1, column=0, sticky="we", **pad)
        self.remove_button = ttk.Button(right, text="Retirer le bot choisi", command=self.remove)
        self.remove_button.grid(row=1, column=1, sticky="we", **pad)

        bottom = ttk.Frame(self)
        bottom.grid(row=1, column=0, columnspan=2, sticky="we", **pad)
        ttk.Label(bottom, textvariable=self.status).pack(side="left")
        self.inject_button = ttk.Button(bottom, text="Activer le mod dans le jeu", command=self.inject)
        self.rowconfigure(0, weight=1)

    @staticmethod
    def text(item):
        return "%s - %d pt%s" % (item[1], item[2], "s" if item[2] > 1 else "")

    def gun_label(self, index):
        return next((self.text(g) for g in GUNS if g[0] == index), "Aucune")

    def gun_index(self, label):
        return next((g[0] for g in GUNS if self.text(g) == label), NONE)

    def labels(self):
        first, second = self.gun_index(self.first.get()), self.gun_index(self.second.get())
        for b, c in zip(self.class_buttons, CLASSES):
            b.config(text=self.text(c))
        for b, g in zip(self.grenade_buttons, GRENADES):
            b.config(text=self.text(g))
        self.medkit_button.config(text=self.text(MEDKIT))
        self.first_box.config(values=[self.text(g) for g in GUNS])
        self.second_box.config(values=["Aucune"] + [self.text(g) for g in GUNS])
        return first, second

    # ------------------------------------------------------------ kit
    def kit(self):
        return (self.gun_index(self.first.get()), self.gun_index(self.second.get()),
                [g[0] for g in GRENADES if self.grenades[g[0]].get()], self.medkit.get(), self.klass.get())

    def cost(self):
        first, second, grenades, medkit, armour = self.kit()
        total = sum(g[2] for i in (first, second) for g in GUNS if g[0] == i)
        total += sum(g[2] for g in GRENADES if g[0] in grenades)
        return total + (MEDKIT[2] if medkit else 0) + next(c[2] for c in CLASSES if c[0] == armour)

    def points(self):
        first, second = self.kit()[:2]
        cost, same = self.cost(), first == second
        good = cost <= BUDGET and not same and first != NONE
        text = "Deux fois la même arme" if same else "%d / %d points" % (cost, BUDGET)
        if cost > BUDGET and not same:
            text += " : trop cher"
        self.points_label.config(text=text, fg="#1a7f37" if good else "#c62828")
        ready = good and bool(self.connected)
        self.add_button.config(state="normal" if ready else "disabled")
        self.change_button.config(state="normal" if ready and self.table.selection() else "disabled")
        self.remove_button.config(state="normal" if self.connected and self.table.selection() else "disabled")

    def selected(self, _event=None):
        bot = self.chosen()
        if bot:
            first, second, grenades, medkit, armour = read_kit(bot["kit"])
            self.name.set(bot["name"])
            self.team.set("replica" if bot["team"] == "0" else "atc")
            self.first.set(self.gun_label(first))
            self.second.set(self.gun_label(second))
            for index, var in self.grenades.items():
                var.set(index in grenades)
            self.medkit.set(medkit)
            self.klass.set(armour if armour in (0, 1, 2) else 0)
            self.level.set(level_name(bot["skill"]))
            self.no_bonus.set(bot["no_bonus"])
            self.melee.set(bot["melee"])
        self.points()

    def chosen(self):
        s = self.table.selection()
        return self.bots.get(s[0]) if s else None

    # ------------------------------------------------------------ orders
    def skill(self):
        return next(l[0] for l in LEVELS if l[1] == self.level.get())

    def add(self):
        name = clean_name(self.name.get()) or "Bot"
        self.send("add", "bot addbot %s %s %s %d %d %d" % (name, kit_hex(*self.kit()), self.team.get(), self.skill(), self.no_bonus.get(), self.melee.get()))
        self.status.set("%s arrive dans la partie..." % name.replace("~", " "))
        used = {b["name"] for b in self.bots.values()} | {name.replace("~", " ")}
        self.name.set(next("Bot%d" % i for i in range(1, 99) if "Bot%d" % i not in used))

    def change(self):
        bot = self.chosen()
        if bot:
            self.send("change", "bot change %s %s %s %d %d %d" % (bot["id"], kit_hex(*self.kit()), self.team.get(), self.skill(), self.no_bonus.get(), self.melee.get()))
            self.status.set("%s : visée, armes bonus et mêlée changées tout de suite, équipement et équipe à sa prochaine vie." % bot["name"])

    def remove(self):
        bot = self.chosen()
        if bot:
            self.send("remove", "bot remove %s" % bot["id"])
            self.status.set("%s quitte la partie." % bot["name"])

    def inject(self):
        subprocess.Popen([sys.executable.replace("pythonw", "python"), os.path.join(ROOT, "tools", "inject.py")], cwd=ROOT)
        self.status.set("Accepte la demande de Windows, puis attends quelques secondes...")

    # ------------------------------------------------------------ game channel, on its own thread
    def send(self, what, line):
        self.jobs.put((what, line))
        self.jobs.put(("list", "bot list"))

    def work(self):
        while True:
            what, line = self.jobs.get()
            try:
                self.results.put((what, query(line, timeout=5)))
            except OSError:
                self.results.put((what, None))

    def refresh(self):
        if self.jobs.empty():
            if self.connected and not self.costs_read:
                self.jobs.put(("costs", "bot kits"))
            self.jobs.put(("list", "bot list"))
        self.after(1500, self.refresh)

    def collect(self):
        while not self.results.empty():
            what, answer = self.results.get()
            if what == "list":
                self.show(answer)
            elif what == "costs" and answer:
                self.read_costs(answer)
            elif answer is not None and ("error" in answer or "failed" in answer or "not hosting" in answer or "unknown" in answer):
                messagebox.showwarning("Bots FEAR 2", "Le jeu a refusé :\n" + answer.strip())
        self.after(100, self.collect)

    def read_costs(self, answer):
        costs = {"WeaponItems": {}, "GearItems": {}}
        part = None
        for line in answer.splitlines():
            head = re.match(r"(\w+Items):", line)
            item = re.match(r"\s+(\d+) .*?cost\s+(\d+)", line)
            if head:
                part = costs.get(head.group(1))
            elif item and part is not None:
                part[int(item.group(1))] = int(item.group(2))
        if not costs["WeaponItems"]:
            return
        first, second = self.gun_index(self.first.get()), self.gun_index(self.second.get())
        for item in GUNS + GRENADES:
            item[2] = costs["WeaponItems"].get(item[0], item[2])
        for item in CLASSES + [MEDKIT]:
            item[2] = costs["GearItems"].get(item[0], item[2])
        self.labels()
        self.first.set(self.gun_label(first))
        self.second.set(self.gun_label(second))
        self.costs_read = True

    def show(self, answer):
        was, self.connected = self.connected, answer is not None
        if not self.connected:
            self.costs_read = False
            self.status.set("Pas de partie : héberge une partie dans FEAR 2, puis active le mod.")
            if not self.inject_button.winfo_ismapped():
                self.inject_button.pack(side="right")
        elif was is not True:
            self.inject_button.pack_forget()
            self.status.set("Connecté à la partie.")
        bots = {}
        for line in (answer or "").splitlines():
            f = line.split("|")
            if len(f) >= 7:
                bots[f[0]] = dict(zip(("id", "name", "team", "kit", "alive", "weapon", "health"), f))
                bots[f[0]]["skill"] = int(f[8]) if len(f) > 8 else 50
                bots[f[0]]["no_bonus"] = len(f) > 9 and f[9].strip() == "1"
                bots[f[0]]["melee"] = len(f) <= 10 or f[10].strip() != "0"
        for gone in set(self.table.get_children()) - set(bots):
            self.table.delete(gone)
        for key, b in bots.items():
            armour = int(b["kit"][22:24], 16)
            values = (b["name"], {"0": "Replica", "1": "ATC"}.get(b["team"], "?"),
                      {0: "Éclaireur", 1: "Soldat", 2: "Tank"}.get(armour, "?"), level_name(b["skill"]), "Non" if b["no_bonus"] else "Oui", "Oui" if b["melee"] else "Non",
                      HELD.get(b["weapon"], b["weapon"]) if b["alive"] == "1" else "(mort)", b["health"])
            if self.table.exists(key):
                self.table.item(key, values=values)
            else:
                self.table.insert("", "end", iid=key, values=values)
        self.bots = bots
        self.points()


if __name__ == "__main__":
    Window().mainloop()
