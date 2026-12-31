"""Searching and managing exercises."""
from .ui import Back, DIM, RED, ask, menu, say
from .data import LIB
from .storage import db, save

def library():
    out = {}
    for muscle, groups in LIB.items():
        for g in groups.split(";"):
            eq, names = g.split(":")
            for n in names.split(","):
                out[f"{n} ({eq})"] = muscle
    out.update(db["custom"])
    return out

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

def rename_exercise(old, new):
    db["custom"][new] = db["custom"].pop(old)
    sessions = db["workouts"] + ([db["active"]] if db["active"] else [])
    for w in sessions:
        for e in w["exercises"]:
            if e["name"] == old: e["name"] = new
    for r in db["routines"].values():
        r[:] = [new if n == old else n for n in r]

def my_exercises():
    while True:
        names = list(db["custom"])
        i = menu("My exercises", names)
        if i is None: return
        try:
            j = menu(names[i], ["Rename", "Change muscle group", "Delete"])
            if j == 0:
                new = ask("new name")
                if new in library(): say("That name is taken.", RED)
                elif new: rename_exercise(names[i], new)
            elif j == 1:
                db["custom"][names[i]] = ask("muscle group") or db["custom"][names[i]]
            elif j == 2 and ask("type yes (history is kept)") == "yes":
                del db["custom"][names[i]]
            save()
        except Back:
            continue
