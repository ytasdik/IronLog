"""Live workout logging."""
from datetime import datetime
import time
from .ui import B, BASE, Back, DIM, FG, RED, ask, head, menu, say
from .stats import assisted, cardio, fmt, history, parse_set, pr_message, summary
from .storage import db, save
from .exercises import pick_exercise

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
    group = [ex]
    if ex.get("ss"):
        group = [e for e in db["active"]["exercises"] if e.get("ss") == ex["ss"]]
    k, shown = group.index(ex), None
    say("u = undo, r90 = rest 90s, blank = done", DIM)
    while True:
        ex = group[k]; name = ex["name"]
        if ex is not shown:
            head(name); shown = ex
            past = history(name)
            if past: say("Last: " + ", ".join(fmt(x) for x in past[-1][1]), DIM)
            say("minutes|mm:ss [km] [rpe]" if cardio(name) else
                ("assistance" if assisted(name) else "weight") + " reps [rpe] [w|d|f]", DIM)
        parts = ask(f"set {len(ex['sets']) + 1}").lower().split()
        if not parts: return
        try:
            if parts == ["u"]:
                if ex["sets"]: ex["sets"].pop(); save(); say("Removed last set.", DIM)
                continue
            if len(parts) == 1 and parts[0].startswith("r"):
                db["rest"] = max(0, int(parts[0][1:])); save(); continue
            new = parse_set(parts, name)
        except ValueError:
            say("Didn't understand that.", RED); continue
        msg = pr_message(name, new, ex["sets"])
        ex["sets"].append(new); save()
        say("✔ " + fmt(new), RED)
        if msg: say("★ " + msg, RED + B)
        if k == len(group) - 1 and not cardio(name): rest(db["rest"])
        k = (k + 1) % len(group)

def superset(exs):
    names = [e["name"] for e in exs]
    a = menu("Superset: first exercise", names)
    if a is None: return
    b = menu("Pair with (same one = unlink)", names)
    if b is None: return
    if a == b:
        exs[a].pop("ss", None)
    else:
        group = exs[a].get("ss") or max([e.get("ss", 0) for e in exs]) + 1
        exs[a]["ss"] = exs[b]["ss"] = group
    for e in exs:  # drop groups of one
        if e.get("ss") and sum(x.get("ss") == e["ss"] for x in exs) < 2: del e["ss"]
    save()

def workout(routine=None):
    a = db["active"]
    if not a:
        a = db["active"] = {"name": routine or ask("workout name") or "Workout",
             "date": datetime.now().isoformat(timespec="minutes"), "notes": "",
             "exercises": [{"name": n, "sets": []} for n in db["routines"].get(routine, [])]}
        save()
    while True:
        items = [(f"[SS{e['ss']}] " if e.get("ss") else "") + f"{e['name']}  {DIM}{len(e['sets'])} sets{FG}" for e in a["exercises"]]
        i = menu(a["name"] + " (0 = pause)", items + ["+ Add exercise", "Add note", "FINISH", "Discard", "Superset"])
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
            elif i == n + 4:
                superset(a["exercises"])
            elif ask("type yes to discard") == "yes":
                db["active"] = None; save(); return
        except Back:
            continue
