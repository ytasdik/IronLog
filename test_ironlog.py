import json, os, subprocess, tempfile
T = os.path.join(tempfile.gettempdir(), "ironlog_test.json")
def run(keys):
    r = subprocess.run([__import__("sys").executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")], input=keys, text=True,
        capture_output=True, timeout=30, env={**os.environ, "IRONLOG_DATA": T})
    assert r.returncode == 0 and "Traceback" not in r.stderr, r.stderr
    return json.load(open(T)), r.stdout
if os.path.exists(T): os.remove(T)
d, _ = run("8\n2\n0\n1\nA\n1\npull up bodyweight\n1\n0 8\n\n4\n0\n")
assert d["workouts"][0]["exercises"][0]["sets"][0]["r"] == 8
# edit the set, then add one
d, _ = run("3\n1\n1\n1\n0 10\n2\n0 6\n0\n0\n0\n0\n")
assert [x["r"] for x in d["workouts"][0]["exercises"][0]["sets"]] == [10, 6]
_, out = run("4\npull up bodyweight\n1\n0\n")
assert "TOTAL REPS" in out
d, out = run("2\n1\nP\nsquat barbell\n1\n\n2\nP\nb\n0\n0\n")
assert "already exists" in out and d["routines"]["P"] == ["Squat (Barbell)"]
d, _ = run("2\n1\n3\n2\nbench press barbell\n1\n4\n2\n1\nQ\n0\n0\n0\n0\n")
assert d["routines"]["Q"] == ["Bench Press (Barbell)", "Squat (Barbell)"], d["routines"]
d, _ = run("3\n1\n5\nyes\n0\n0\n")
assert d["workouts"] == []
# past workout with cardio
d, out = run("3\n1\n2026-01-05\nOld\n30\n1\nrunning\n1\n1\n25:30 5\n0\n0\n0\n0\n")
assert d["workouts"][0]["exercises"][0]["sets"][0]["km"] == 5 and "5:06/km" in out
# superset alternates between two exercises
d, _ = run("1\nS\n1\nbench press barbell\n1\nr0\n\n2\nsquat barbell\n1\n\n7\n1\n2\n1\n60 8\n80 5\n\n0\n0\n")
assert [len(e["sets"]) for e in d["active"]["exercises"]] == [1, 1]
# custom exercise rename, bodyweight edit
d, _ = run("5\n1\n70\n2\n72\n0\n0\n")
assert d["body"][0][1] == 72
d, _ = run("2\n2\nC\n+\nMy Lift\nBack\n\n0\n9\n1\n1\nNew Lift\n0\n0\n")
assert d["routines"]["C"] == ["New Lift"] and "New Lift" in d["custom"], d
print("ALL PASSED")
