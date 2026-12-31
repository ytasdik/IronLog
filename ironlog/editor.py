"""History and editing past workouts."""
from datetime import datetime
from .ui import Back, DIM, RED, ask, menu, number, say
from .stats import cardio, fmt, parse_set, summary
from .storage import db, save
from .exercises import pick_exercise

def edit_sets(w, ex):
    while True:
        i = menu(ex["name"], [fmt(x) for x in ex["sets"]] + ["+ Add set"])
        if i is None: break
        try:
            text = ask("minutes [km] [rpe], or del" if cardio(ex["name"]) else "weight reps [rpe] [w|d|f], or del").lower()
            if text == "del":
                if i < len(ex["sets"]): ex["sets"].pop(i)
            elif text:
                ex["sets"][i:i + 1] = [parse_set(text.split(), ex["name"])]
            save()
        except ValueError:
            say("Didn't understand that.", RED)
        except Back:
            continue
    if not ex["sets"]:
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
            elif i == n + 1:
                w["name"] = ask("new name") or w["name"]
            elif i == n + 2:
                w["notes"] = ask("note (blank clears)")
            elif ask("type yes to delete") == "yes":
                db["workouts"].remove(w); save(); return
            save()
        except Back:
            continue

def add_past():
    try:
        day = datetime.strptime(ask("date YYYY-MM-DD"), "%Y-%m-%d")
        if day > datetime.now(): raise ValueError
    except ValueError:
        say("Use a real date that isn't in the future.", RED); return
    w = {"name": ask("workout name") or "Workout", "date": day.isoformat(timespec="minutes"),
         "notes": "", "exercises": [], "minutes": int(number("duration in minutes", 0))}
    db["workouts"].append(w)
    db["workouts"].sort(key=lambda x: x["date"])
    try:
        edit_workout(w)
    finally:  # never keep an empty workout
        if w in db["workouts"] and not w["exercises"]: db["workouts"].remove(w)
        save()

def show_history():
    while True:
        recent = db["workouts"][::-1][:30]
        i = menu("History (newest 30)", [f"{w['date'][:10]}  {w['name']}  {w['minutes']} min" for w in recent] + ["+ Add past workout"])
        if i is None: return
        try:
            edit_workout(recent[i]) if i < len(recent) else add_past()
        except Back:
            continue
