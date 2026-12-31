"""Colours, prompts and menus."""
import os


os.system("")  # enables ANSI colours on Windows terminals
BG, FG = "\033[48;2;0;0;0m", "\033[38;2;230;230;230m"

RED, DIM, B, R = "\033[38;2;255;45;45m", "\033[38;2;130;130;130m", "\033[1m", "\033[0m"

BASE = BG + FG

class Back(Exception): pass

class Home(Exception): pass

def say(text="", color=FG):
    print(f"{BASE}{color}{text}\033[K{BASE}")

def head(title):
    say(); say(f" ▌{title.upper()}", RED + B); say("─" * 50, RED)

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
