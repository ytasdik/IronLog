"""Routine screens."""
from .ui import Back, DIM, RED, ask, menu, say
from .storage import db, save
from .exercises import pick_exercise
from .workout import workout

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
