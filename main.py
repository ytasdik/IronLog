#!/usr/bin/env python3
"""IRONLOG: a terminal workout logger. Python 3.8+, standard library only."""
import csv, json, os, sys, time
from datetime import datetime
from pathlib import Path

DATA = Path(os.environ.get("IRONLOG_DATA", Path.home() / ".ironlog.json"))
os.system("")  # enables ANSI colours on Windows terminals
BG, FG = "\033[48;2;0;0;0m", "\033[38;2;230;230;230m"
RED, DIM, B, R = "\033[38;2;255;45;45m", "\033[38;2;130;130;130m", "\033[1m", "\033[0m"
BASE = BG + FG

# muscle -> equipment:exercises
LIB = {
 "Chest": "Barbell:Bench Press,Incline Bench Press,Decline Bench Press;Dumbbell:Bench Press,Incline Press,Fly,Incline Fly;Machine:Chest Press,Pec Deck;Cable:Crossover,Low-to-High Fly;Bodyweight:Push Up,Chest Dip,Decline Push Up",
 "Back": "Barbell:Deadlift,Bent Over Row,Pendlay Row,T-Bar Row,Rack Pull;Dumbbell:Row,Chest Supported Row,Pullover;Machine:Row,Assisted Pull Up,Back Extension;Cable:Lat Pulldown,Close Grip Pulldown,Seated Row,Straight Arm Pulldown;Bodyweight:Pull Up,Chin Up,Inverted Row",
 "Shoulders": "Barbell:Overhead Press,Push Press,Upright Row;Dumbbell:Shoulder Press,Arnold Press,Lateral Raise,Front Raise,Rear Delt Fly,Shrug;Machine:Shoulder Press,Reverse Fly;Cable:Lateral Raise,Face Pull;Bodyweight:Pike Push Up,Handstand Push Up",
 "Biceps": "Barbell:Curl,Preacher Curl;EZ Bar:Curl;Dumbbell:Curl,Hammer Curl,Incline Curl,Concentration Curl;Machine:Preacher Curl;Cable:Curl,Rope Hammer Curl",
 "Triceps": "Barbell:Close Grip Bench Press;EZ Bar:Skullcrusher;Dumbbell:Overhead Extension,Kickback;Cable:Pushdown,Rope Pushdown,Overhead Extension;Bodyweight:Triceps Dip,Bench Dip,Diamond Push Up",
 "Quads": "Barbell:Squat,Front Squat;Dumbbell:Goblet Squat,Bulgarian Split Squat,Lunge,Step Up;Machine:Leg Press,Hack Squat,Leg Extension,Smith Squat;Bodyweight:Squat,Walking Lunge,Pistol Squat",
 "Hamstrings & Glutes": "Barbell:Romanian Deadlift,Sumo Deadlift,Good Morning,Hip Thrust;Dumbbell:Romanian Deadlift;Machine:Lying Leg Curl,Seated Leg Curl,Hip Abduction;Cable:Pull Through,Kickback;Kettlebell:Swing;Bodyweight:Glute Bridge,Nordic Curl",
 "Calves": "Machine:Standing Calf Raise,Seated Calf Raise,Calf Press;Dumbbell:Calf Raise",
 "Core": "Bodyweight:Crunch,Sit Up,Plank,Side Plank,Hanging Leg Raise,Russian Twist,Mountain Climber,Dead Bug;Cable:Crunch,Woodchop,Pallof Press;Other:Ab Wheel Rollout",
 "Full Body & Cardio": "Barbell:Power Clean,Snatch,Clean and Jerk,Thruster;Kettlebell:Turkish Get Up,Clean;Bodyweight:Burpee;Cardio:Running,Cycling,Rowing Machine,Elliptical,Stair Climber,Jump Rope,Walking,Swimming",
}

def library():
    out = {}
    for muscle, groups in LIB.items():
        for g in groups.split(";"):
            eq, names = g.split(":")
            for n in names.split(","):
                out[f"{n} ({eq})"] = muscle
    out.update(db["custom"])
    return out

def load():
    d = {"unit": "kg", "rest": 90, "workouts": [], "routines": {}, "custom": {}, "body": [], "active": None}
    if DATA.exists():
        try:
            d.update(json.loads(DATA.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            sys.exit(f"Can't read {DATA}. Fix or move it; refusing to overwrite your history.")
    return d

def save():
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=1), encoding="utf-8")
    tmp.replace(DATA)

db = load()

# ---------- UI ----------
def say(text="", color=FG):
    print(f"{BASE}{color}{text}\033[K{BASE}")

def head(title):
    say(); say(f" ▌{title.upper()}", RED + B); say("─" * 50, RED)

def ask(prompt="›"):
    return input(f"{BASE}{RED}{B} {prompt} {R}{BASE}").strip()

def menu(title, items):
    head(title)
    for i, item in enumerate(items, 1):
        say(f" {RED}{i:>2}{FG}  {item}")
    say("  0  back", DIM)
    c = ask()
    return int(c) - 1 if c.isdecimal() and 0 < int(c) <= len(items) else None

def number(prompt, default=None):
    while True:
        s = ask(prompt)
        if not s:
            return default
        try:
            v = float(s)
            if 0 <= v < 100000:
                return v
        except ValueError:
            pass
        say("Enter a positive number.", RED)

# weights are stored in kg
FACTOR = {"kg": 1.0, "lb": 2.20462}
def show(kg): return f"{round(kg * FACTOR[db['unit']], 1):g}"
def to_kg(v): return v / FACTOR[db["unit"]]
def e1rm(s): return s["w"] * (1 + s["r"] / 30) if s["r"] > 1 else s["w"]  # Epley
def working(sets): return [s for s in sets if s["type"] != "W"]
def volume(w): return sum(s["w"] * s["r"] for e in w["exercises"] for s in working(e["sets"]))

def fmt(s):
    tag = {"N": "", "W": " [warmup]", "D": " [drop]", "F": " [failure]"}[s["type"]]
    rpe = f" @RPE {s['rpe']:g}" if s.get("rpe") else ""
    return f"{show(s['w'])} {db['unit']} × {s['r']}{rpe}{tag}"

def history(name):
    return [(w["date"], e["sets"]) for w in db["workouts"] for e in w["exercises"] if e["name"] == name]

def best(name):
    sets = [s for _, ss in history(name) for s in working(ss) if s["r"]]
    return (max((s["w"] for s in sets), default=0), max(map(e1rm, sets), default=0))

# ---------- exercises ----------
def pick_exercise():
    while True:
        q = ask("search exercise (name/muscle/equipment, + = new, blank = back)").lower()
        if not q:
            return None
        if q == "+":
            name = ask("new exercise name")
            muscle = ask("muscle group") or "Other"
            if name:
                db["custom"][name] = muscle; save()
                return name
            continue
        hits = [n for n, m in library().items() if all(t in f"{n} {m}".lower() for t in q.split())]
        if not hits:
            say("Nothing found.", DIM); continue
        i = menu(f"{len(hits)} match(es)", hits[:30])
        if i is not None:
            return hits[i]

# ---------- workout ----------
def rest(seconds):
    try:
        for t in range(int(seconds), 0, -1):
            print(f"\r{BASE}{RED} REST {t//60}:{t%60:02d}  (Ctrl+C skips) \033[K", end="", flush=True)
            time.sleep(1)
        print("\a", end="")
    except KeyboardInterrupt:
        pass
    print("\r\033[K", end="")

def log_exercise(ex):
    name = ex["name"]
    past = history(name)
    head(name)
    if past:
        say("Last: " + ", ".join(fmt(s) for s in past[-1][1]), DIM)
    say("Enter: weight reps [rpe] [w|d|f]   e.g. 60 8 8.5", DIM)
    say("u = undo, r90 = rest 90s, blank = done. Bodyweight/cardio: weight 0, reps = count or minutes", DIM)
    while True:
        parts = ask(f"set {len(ex['sets']) + 1}").lower().split()
        if not parts:
            return
        if parts == ["u"]:
            if ex["sets"]:
                ex["sets"].pop(); save(); say("Removed last set.", DIM)
            continue
        try:
            if len(parts) == 1 and parts[0].startswith("r"):
                db["rest"] = max(0, int(parts[0][1:])); save(); continue
            kind = parts.pop().upper() if parts[-1] in ("w", "d", "f") else "N"
            w, r = to_kg(float(parts[0])), int(parts[1])
            rpe = float(parts[2]) if len(parts) > 2 else None
            if not (0 <= w < 2000 and 0 < r < 10000 and (rpe is None or 1 <= rpe <= 10)):
                raise ValueError
        except (ValueError, IndexError):
            say("Didn't understand that.", RED); continue
        top, rm = best(name)
        s = {"w": w, "r": r, "rpe": rpe, "type": kind}
        earlier = working(ex["sets"])
        ex["sets"].append(s); save()
        say("✔ " + fmt(s), RED)
        if kind != "W" and past:
            if w > max([top] + [x["w"] for x in earlier]):
                say("★ WEIGHT PR", RED + B)
            elif e1rm(s) > max([rm] + [e1rm(x) for x in earlier]) + 0.01:
                say("★ ESTIMATED 1RM PR", RED + B)
        rest(db["rest"])

def workout(routine=None):
    a = db["active"]
    if not a:
        a = db["active"] = {"name": routine or ask("workout name") or "Workout",
             "date": datetime.now().isoformat(timespec="minutes"), "notes": "",
             "exercises": [{"name": n, "sets": []} for n in db["routines"].get(routine, [])]}
        save()
    while True:
        items = [f"{e['name']}  {DIM}{len(e['sets'])} sets{FG}" for e in a["exercises"]]
        i = menu(a["name"] + " (0 = pause)", items + ["+ Add exercise", "Add note", "FINISH", "Discard"])
        n = len(items)
        if i is None:
            return
        if i < n:
            log_exercise(a["exercises"][i])
        elif i == n:
            name = pick_exercise()
            if name:
                a["exercises"].append({"name": name, "sets": []}); save()
                log_exercise(a["exercises"][-1])
        elif i == n + 1:
            a["notes"] = ask("note"); save()
        elif i == n + 2:
            a["exercises"] = [e for e in a["exercises"] if e["sets"]]
            if not a["exercises"]:
                say("No sets logged. Use Discard instead.", RED); continue
            a["minutes"] = int((datetime.now() - datetime.fromisoformat(a["date"])).total_seconds() // 60)
            db["workouts"].append(a); db["active"] = None; save()
            say(f"Done: {a['minutes']} min, volume {show(volume(a))} {db['unit']}", RED + B)
            return
        elif ask("type yes to discard") == "yes":
            db["active"] = None; save(); return

# ---------- other screens ----------
def routines():
    names = list(db["routines"])
    i = menu("Routines", names + ["+ New routine"])
    if i is None:
        return
    if i == len(names):
        name, exs = ask("routine name"), []
        while name:
            ex = pick_exercise()
            if not ex: break
            exs.append(ex); say("Added " + ex, RED)
        if name and exs:
            db["routines"][name] = exs; save()
        return
    name = names[i]
    j = menu(name + ": " + ", ".join(db["routines"][name]), ["Start", "Delete"])
    if j == 0:
        if db["active"]: say("Resuming your unfinished workout first.", RED)
        workout(name)
    elif j == 1 and ask("type yes to delete") == "yes":
        del db["routines"][name]; save()

def show_history():
    head("History (last 10)")
    for w in db["workouts"][-10:]:
        say(f"{w['date'][:10]}  {w['name']}  {w['minutes']} min  {show(volume(w))} {db['unit']}", RED)
        for e in w["exercises"]:
            say(f"   {e['name']}: " + ", ".join(fmt(s) for s in e["sets"]))
        if w["notes"]: say("   " + w["notes"], DIM)

def chart(title, rows):
    head(title)
    peak = max((v for _, v in rows), default=0)
    for label, v in rows[-12:]:
        say(f"{label[:10]} {RED}{'█' * int(30 * v / peak if peak else 0)}{FG} {show(v)}")

def progress():
    name = pick_exercise()
    if not name: return
    rows = [(d, working(s)) for d, s in history(name) if working(s)]
    if not rows:
        say("No history yet.", DIM); return
    top, rm = best(name)
    say(f"Best weight {show(top)} | Best est. 1RM {show(rm)} {db['unit']}", RED + B)
    chart("Estimated 1RM", [(d, max(map(e1rm, s))) for d, s in rows])
    chart("Volume", [(d, sum(x["w"] * x["r"] for x in s)) for d, s in rows])

def body():
    v = number(f"bodyweight in {db['unit']} (blank = just view)")
    if v:
        db["body"].append([datetime.now().date().isoformat(), to_kg(v)]); save()
    chart("Bodyweight", db["body"])

def calculator():
    target = number(f"target weight ({db['unit']})")
    if not target: return
    bar, plates = (20, [25, 20, 15, 10, 5, 2.5, 1.25]) if db["unit"] == "kg" else (45, [45, 35, 25, 10, 5, 2.5])
    left, used = max(0, (target - bar) / 2), []
    for p in plates:
        while left >= p - 1e-9:
            used.append(p); left -= p
    say(f"Bar {bar} + each side: {used or 'nothing'}", RED)
    if left > 0.01 or target < bar: say("Exact weight isn't loadable with these plates.", DIM)
    say("Warmups: " + ", ".join(f"{max(bar, round(target * p / 2.5) * 2.5):g}×{r}" for p, r in ((.4, 8), (.6, 5), (.8, 3))))

def export():
    path = Path("ironlog_export.csv").resolve()
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["date", "workout", "exercise", "set", "weight_" + db["unit"], "reps", "rpe", "type"])
        for w in db["workouts"]:
            for e in w["exercises"]:
                for i, s in enumerate(e["sets"], 1):
                    out.writerow([w["date"], w["name"], e["name"], i, show(s["w"]), s["r"], s["rpe"], s["type"]])
    say(f"Saved {path}", RED)

def settings():
    i = menu("Settings", [f"Unit: {db['unit']}", f"Rest timer: {db['rest']}s"])
    if i == 0: db["unit"] = "lb" if db["unit"] == "kg" else "kg"
    elif i == 1: db["rest"] = int(number("seconds", db["rest"]))
    save()

def main():
    actions = [workout, routines, show_history, progress, body, calculator, export, settings]
    while True:
        labels = ["Resume workout" if db["active"] else "Start empty workout", "Routines", "History",
                  "Progress & PRs", "Bodyweight", "Plate & warmup calculator", "Export CSV", "Settings"]
        i = menu("Ironlog", labels)
        if i is None: break
        actions[i]()

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        print(R)