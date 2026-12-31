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

class Back(Exception): pass
class Home(Exception): pass

def ask(prompt="›"):
    s = input(f"{BASE}{RED}{B} {prompt} {R}{BASE}").strip()
    if s.lower() == "b": raise Back
    if s.lower() == "m": raise Home
    return s

def menu(title, items):
    head(title)
    for i, item in enumerate(items, 1):
        say(f" {RED}{i:>2}{FG}  {item}")
    say("  0  back    b = back    m = main menu", DIM)
    while True:
        c = ask()
        if c == "0": return None
        if c.isdecimal() and 0 < int(c) <= len(items): return int(c) - 1
        say("Pick a number from the list.", RED)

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

def parse_set(parts):
    """'weight reps [rpe] [w|d|f]' -> set dict, or raises ValueError."""
    parts = list(parts)
    kind = parts.pop().upper() if parts and parts[-1] in ("w", "d", "f") else "N"
    if len(parts) not in (2, 3): raise ValueError
    w, r = to_kg(float(parts[0])), int(parts[1])
    rpe = float(parts[2]) if len(parts) == 3 else None
    if not (0 <= w < 2000 and 0 < r < 10000 and (rpe is None or 1 <= rpe <= 10)):
        raise ValueError
    return {"w": w, "r": r, "rpe": rpe, "type": kind}

def by_reps(name):
    """Bodyweight and cardio work, or anything never loaded, is tracked by reps."""
    if name.endswith(("(Bodyweight)", "(Cardio)")): return True
    return not any(s["w"] for _, ss in history(name) for s in ss)

def history(name):
    return [(w["date"], e["sets"]) for w in db["workouts"] for e in w["exercises"] if e["name"] == name]

def best(name):
    sets = [s for _, ss in history(name) for s in working(ss) if s["r"]]
    return (max((s["w"] for s in sets), default=0), max(map(e1rm, sets), default=0))

# ---------- exercises ----------
def pick_exercise():
    """Returns a name, or None on blank. 'b' raises Back to the caller."""
    while True:
        q = ask("search exercise (name/muscle/equipment, + = new, blank = done)").lower()
        if not q:
            return None
        try:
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
        except Back:
            continue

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
            s = parse_set(parts)
        except (ValueError, IndexError):
            say("Didn't understand that.", RED); continue
        w, r, kind = s["w"], s["r"], s["type"]
        top, rm = best(name)
        earlier = working(ex["sets"])
        ex["sets"].append(s); save()
        say("✔ " + fmt(s), RED)
        if kind != "W" and past:
            if w == 0:
                reps = [x["r"] for _, ss in past for x in working(ss) if x["w"] == 0]
                reps += [x["r"] for x in earlier if x["w"] == 0]
                if reps and r > max(reps): say("★ REP PR", RED + B)
            elif w > max([top] + [x["w"] for x in earlier]):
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
        try:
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
                say(f"Done: {a['minutes']} min, {summary(a)}", RED + B)
                return
            elif ask("type yes to discard") == "yes":
                db["active"] = None; save(); return
        except Back:
            continue

# ---------- other screens ----------
def new_routine():
    name, exs = "", []
    while True:
        new = ask("routine name") or name   # Back here returns to the routine list
        if not new: return
        if not free_name(new): continue
        name = new
        try:
            while True:
                if exs: say("So far: " + ", ".join(exs), DIM)
                ex = pick_exercise()
                if not ex: break
                exs.append(ex)
        except Back:
            say("Rename, or press Enter to keep the name. b again cancels.", DIM)
            continue
        if exs:
            db["routines"][name] = exs; save()
        return

def free_name(name, current=None):
    if name != current and name in db["routines"]:
        say("A routine with that name already exists.", RED)
        return False
    return True

def edit_routine(name):
    while True:
        exs = db["routines"][name]
        i = menu("Edit " + name, ["Rename", "Add exercise", "Remove exercise", "Move exercise up"])
        if i is None: return
        try:
            if i == 0:
                new = ask("new name")
                if new and free_name(new, name):
                    db["routines"][new] = db["routines"].pop(name); name = new
            elif i == 1:
                ex = pick_exercise()
                if ex: exs.append(ex)
            else:
                j = menu("Which one?", exs)
                if j is None: continue
                if i == 2:
                    if len(exs) == 1: say("A routine needs one exercise. Delete the routine instead.", RED)
                    else: exs.pop(j)
                elif j: exs[j - 1], exs[j] = exs[j], exs[j - 1]
            save()
        except Back:
            continue

def routines():
    while True:
        names = list(db["routines"])
        i = menu("Routines", names + ["+ New routine"])
        if i is None:
            return
        try:
            if i == len(names):
                new_routine(); continue
            name = names[i]
            j = menu(name + ": " + ", ".join(db["routines"][name]), ["Start", "Delete", "Edit"])
            if j == 0:
                if db["active"]: say("Resuming your unfinished workout first.", RED)
                workout(name); return
            if j == 2: edit_routine(name)
            if j == 1 and ask("type yes to delete") == "yes":
                del db["routines"][name]; save()
        except Back:
            continue

def summary(w):
    reps = sum(x["r"] for e in w["exercises"] if e["name"].endswith("(Bodyweight)") for x in working(e["sets"]))
    text = f"volume {show(volume(w))} {db['unit']}"
    return text + (f", {reps} bodyweight reps" if reps else "")

def edit_sets(w, ex):
    while ex["sets"] or ask("no sets left. type yes to remove exercise") != "yes":
        i = menu(ex["name"], [fmt(x) for x in ex["sets"]] + ["+ Add set"])
        if i is None: return
        try:
            text = ask("weight reps [rpe] [w|d|f], or del").lower()
            if text == "del":
                if i < len(ex["sets"]): ex["sets"].pop(i)
            elif text:
                ex["sets"][i:i + 1] = [parse_set(text.split())]
            save()
        except ValueError:
            say("Didn't understand that.", RED)
        except Back:
            continue
    w["exercises"].remove(ex); save()

def edit_workout(w):
    while True:
        say(f"\n{w['date'][:10]}  {summary(w)}", DIM)
        if w["notes"]: say("Note: " + w["notes"], DIM)
        names = [f"{e['name']}: " + ", ".join(fmt(x) for x in e["sets"]) for e in w["exercises"]]
        n = len(names)
        i = menu(w["name"], names + ["+ Add exercise", "Rename", "Edit note", "DELETE workout"])
        if i is None: return
        try:
            if i < n:
                edit_sets(w, w["exercises"][i])
            elif i == n:
                name = pick_exercise()
                if name:
                    ex = {"name": name, "sets": []}
                    w["exercises"].append(ex)
                    edit_sets(w, ex)
                    if not ex["sets"] and ex in w["exercises"]: w["exercises"].remove(ex)
            elif i == n + 1:
                w["name"] = ask("new name") or w["name"]
            elif i == n + 2:
                w["notes"] = ask("note (blank clears)")
            elif ask("type yes to delete") == "yes":
                db["workouts"].remove(w); save(); return
            save()
        except Back:
            continue

def show_history():
    while True:
        recent = db["workouts"][::-1][:30]
        i = menu("History (newest 30)", [f"{w['date'][:10]}  {w['name']}  {w['minutes']} min" for w in recent])
        if i is None: return
        try:
            edit_workout(recent[i])
        except Back:
            continue

def chart(title, rows, weight=True):
    head(title)
    peak = max((v for _, v in rows), default=0)
    for label, v in rows[-12:]:
        say(f"{label[:10]} {RED}{'█' * int(30 * v / peak if peak else 0)}{FG} {show(v) if weight else v}")

def progress():
    name = pick_exercise()
    if not name: return
    rows = [(d, working(s)) for d, s in history(name) if working(s)]
    if not rows:
        say("No history yet.", DIM); return
    if by_reps(name):
        chart("Total reps / minutes", [(d, sum(x["r"] for x in ss)) for d, ss in rows], False)
        chart("Best set", [(d, max(x["r"] for x in ss)) for d, ss in rows], False)
        added = max(x["w"] for _, ss in rows for x in ss)
        if added: say(f"Best added weight {show(added)} {db['unit']}", RED + B)
        return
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
        try:
            i = menu("Ironlog", labels)
            if i is None: break
            actions[i]()
        except (Back, Home):
            pass

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        print(R)