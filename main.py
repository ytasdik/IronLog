"""Entry point: python3 main.py"""
from ironlog.ui import Back, Home, menu
from ironlog.tools import body, calculator, export, progress, settings
from ironlog.storage import db
from ironlog.exercises import my_exercises
from ironlog.routines import routines
from ironlog.editor import show_history
from ironlog.workout import workout
from ironlog.ui import R

def main():
    actions = [workout, routines, show_history, progress, body, calculator, export, settings, my_exercises]
    while True:
        labels = ["Resume workout" if db["active"] else "Start empty workout", "Routines", "History",
                  "Progress & PRs", "Bodyweight", "Plate & warmup calculator", "Export CSV", "Settings", "My exercises"]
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
