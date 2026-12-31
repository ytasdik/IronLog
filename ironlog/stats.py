"""Units, set parsing, records and formatting."""
from .storage import db

FACTOR = {"kg": 1.0, "lb": 2.20462}

def show(kg): return f"{round(kg * FACTOR[db['unit']], 1):g}"

def to_kg(v): return v / FACTOR[db["unit"]]

def e1rm(s): return s["w"] * (1 + s["r"] / 30) if s["r"] > 1 else s["w"]

def working(sets): return [s for s in sets if s["type"] != "W"]

def cardio(name): return name.endswith("(Cardio)")

def assisted(name): return name.startswith("Assisted ")

def volume(w):  # assistance isn't weight lifted, so it doesn't count
    return sum(s["w"] * s["r"] for e in w["exercises"] if not assisted(e["name"]) for s in working(e["sets"]))

def pace(s):
    sec = round(s["r"] * 60 / s["km"])
    return f"{sec // 60}:{sec % 60:02d}/km"

def fmt(s):
    if "km" in s:
        return f"{s['r']:g} min" + (f", {s['km']:g} km, {pace(s)}" if s["km"] else "")
    tag = {"N": "", "W": " [warmup]", "D": " [drop]", "F": " [failure]"}[s["type"]]
    rpe = f" @RPE {s['rpe']:g}" if s.get("rpe") else ""
    return f"{show(s['w'])} {db['unit']} × {s['r']}{rpe}{tag}"

def parse_cardio(parts):
    """'minutes|mm:ss [km] [rpe]'"""
    if not 1 <= len(parts) <= 3: raise ValueError
    m, _, sec = parts[0].partition(":")
    mins = round(float(m) + float(sec or 0) / 60, 2)
    km = float(parts[1]) if len(parts) > 1 else 0.0
    rpe = float(parts[2]) if len(parts) > 2 else None
    if not (0 < mins < 10000 and 0 <= km < 10000 and (rpe is None or 1 <= rpe <= 10)):
        raise ValueError
    return {"w": 0, "r": mins, "km": km, "rpe": rpe, "type": "N"}

def parse_set(parts, name=""):
    """'weight reps [rpe] [w|d|f]' -> set dict, or raises ValueError."""
    if cardio(name): return parse_cardio(parts)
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

def pr_message(name, s, earlier):
    past = [x for _, ss in history(name) for x in working(ss)]
    if not history(name) or s["type"] == "W": return None
    done = past + working(earlier)
    if not done: return None
    if cardio(name):
        return "DISTANCE PR" if s.get("km", 0) > max(x.get("km", 0) for x in done) else None
    if assisted(name):
        low = min(x["w"] for x in done)
        if s["w"] < low: return "LEAST ASSISTANCE PR"
        return "REP PR" if s["w"] == low and s["r"] > max(x["r"] for x in done if x["w"] == low) else None
    if s["w"] == 0:
        reps = [x["r"] for x in done if x["w"] == 0]
        return "REP PR" if reps and s["r"] > max(reps) else None
    if s["w"] > max(x["w"] for x in done): return "WEIGHT PR"
    return "ESTIMATED 1RM PR" if e1rm(s) > max(map(e1rm, done)) + 0.01 else None

def summary(w):
    reps = sum(x["r"] for e in w["exercises"] if e["name"].endswith("(Bodyweight)") for x in working(e["sets"]))
    text = f"volume {show(volume(w))} {db['unit']}"
    return text + (f", {reps} bodyweight reps" if reps else "")
