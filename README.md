# Ironlog

A red-on-black workout logger for the terminal, inspired by the Strong app. Python 3.8+, no dependencies.

## Run

```
python3 main.py
```

## Features

- Sets with RPE, warmup, drop and failure types, supersets and a rest timer
- Cardio with time, distance and pace
- Built-in exercise library plus your own exercises
- Routines, editable history and adding past workouts
- PRs, progress charts and bodyweight tracking
- Plate and warmup calculator, kg/lb, CSV export

## Controls

Type a menu number. `b` goes back, `m` returns to the main menu, `0` is back in menus.
Press Ctrl+C during the rest countdown to skip it.

| Exercise | Set input | Example |
|---|---|---|
| Weighted | `weight reps [rpe] [w/d/f]` | `60 8 8.5` |
| Bodyweight | added weight, then reps | `0 12` |
| Assisted | assistance, then reps | `30 8` |
| Cardio | `minutes [km] [rpe]` | `25:30 5` |

For a superset, add both exercises, choose **Superset**, pick the two, then log either one.
A custom exercise is treated as cardio only if its name ends in `(Cardio)`.

## Data

Saved to `~/.ironlog.json`. Back it up. Set `IRONLOG_DATA` to use another file.

## Tests

```
python3 test_ironlog.py
```

## Limitations

No sync, watch app or exercise instructions. Distance is in km only.

## Project layout

`main.py` starts the app. The code is in `ironlog/`:

| Module | Job |
|---|---|
| `storage.py` | load and save the data file |
| `ui.py` | colours, prompts, menus |
| `stats.py` | units, set parsing, records |
| `workout.py` | live logging and supersets |
| `routines.py`, `editor.py` | routines and past workouts |
| `exercises.py`, `data.py` | exercise search and library |
| `tools.py` | progress, bodyweight, calculator, export, settings |
