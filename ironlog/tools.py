"""Progress, bodyweight, calculator, export and settings."""
from pathlib import Path
import csv
from datetime import datetime
from .ui import B, DIM, FG, RED, ask, head, menu, number, say
from .stats import assisted, best, by_reps, cardio, e1rm, history, pace, show, to_kg, working
from .storage import db, save
from .exercises import pick_exercise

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
    if cardio(name):
        chart("Distance (km)", [(d, sum(x.get("km", 0) for x in ss)) for d, ss in rows], False)
        timed = [x for _, ss in rows for x in ss if x.get("km")]
        if timed: say("Best pace " + pace(min(timed, key=lambda x: x["r"] / x["km"])), RED + B)
        return
    if assisted(name):
        chart("Lowest assistance (less is better)", [(d, min(x["w"] for x in ss)) for d, ss in rows])
        chart("Total reps", [(d, sum(x["r"] for x in ss)) for d, ss in rows], False)
        return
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
    while True:
        chart("Bodyweight", db["body"])
        recent = db["body"][::-1][:20]
        i = menu("Entries", ["+ Log today"] + [f"{d}  {show(v)} {db['unit']}" for d, v in recent])
        if i is None: return
        if i == 0:
            v = number(f"bodyweight in {db['unit']}")
            if v: db["body"].append([datetime.now().date().isoformat(), to_kg(v)])
        else:
            entry = recent[i - 1]
            text = ask("new weight, or del").lower()
            if text == "del": db["body"].remove(entry)
            else:
                try:
                    v = float(text)
                    if not 0 < v < 1000: raise ValueError
                    entry[1] = to_kg(v)
                except ValueError:
                    say("Unchanged.", DIM)
        save()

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
        out.writerow(["date", "workout", "exercise", "set", "weight_" + db["unit"], "reps", "rpe", "type", "km"])
        for w in db["workouts"]:
            for e in w["exercises"]:
                for i, s in enumerate(e["sets"], 1):
                    out.writerow([w["date"], w["name"], e["name"], i, show(s["w"]), s["r"], s["rpe"], s["type"], s.get("km", "")])
    say(f"Saved {path}", RED)

def settings():
    i = menu("Settings", [f"Unit: {db['unit']}", f"Rest timer: {db['rest']}s"])
    if i == 0: db["unit"] = "lb" if db["unit"] == "kg" else "kg"
    elif i == 1: db["rest"] = int(number("seconds", db["rest"]))
    save()
