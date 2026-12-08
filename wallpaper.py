#!/usr/bin/env python3
"""Apply a track wallpaper and restore the last wallpaper selected outside this plugin."""
from contextlib import suppress
from pathlib import Path
import fcntl
import json
import os
import subprocess
import sys
import tempfile

HOME = Path.home()
BUNDLED = Path(__file__).resolve().parent / "wallpapers"
WALLPAPERS = (HOME / os.environ["OMARCHY_RADIO_WALLPAPERS"]) if os.environ.get("OMARCHY_RADIO_WALLPAPERS") else BUNDLED
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
CURRENT = HOME / ".local/state/omarchy/current"
STATE_DIR = Path(os.environ.get("XDG_STATE_HOME") or HOME / ".local/state") / "omarchy-radio-wallpaper"
STATE = STATE_DIR / "background.json"


def selected_background():
    try:
        result = subprocess.run(
            ["omarchy-shell", "shell", "selectedBackground"],
            capture_output=True, text=True, timeout=4, check=True,
        )
        path = Path(result.stdout.strip())
        if path.is_absolute():
            return path.resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return (CURRENT / "background").resolve()


def switch(path):
    subprocess.run(["omarchy", "theme", "bg", "set", str(path)], timeout=15, check=True)


def save(state):
    with tempfile.NamedTemporaryFile(mode="w", dir=STATE_DIR, delete=False) as handle:
        temp = Path(handle.name)
        json.dump(state, handle)
    try:
        temp.replace(STATE)
    finally:
        temp.unlink(missing_ok=True)


def theme_wallpaper():
    backgrounds = (CURRENT / "theme/backgrounds").glob("*")
    return next((p.resolve() for p in sorted(backgrounds)
                 if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES), None)


def restorable(path):
    """The wallpaper to return to: the user's own, or the theme's first one."""
    return path if path.is_file() else theme_wallpaper()


def load():
    with suppress(FileNotFoundError):
        state = json.loads(STATE.read_text())
        state.setdefault("applied", [state.pop("wallpaper", None)])  # 1.2.0 state
        return state
    return None


def restore(state, current):
    if str(current) in state["applied"]:
        previous = restorable(Path(state["previous"]))
        if previous is None:
            raise OSError("the previous wallpaper and theme wallpapers are unavailable")
        switch(previous)
    STATE.unlink(missing_ok=True)


def reconcile(action, owner, filename):
    STATE_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE_DIR / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = load()
        if action == "release" and (not state or state["owner"] != owner):
            return
        if not filename:
            if state:
                restore(state, selected_background())
            return
        if Path(filename).name != filename or Path(filename).suffix.lower() not in IMAGE_SUFFIXES:
            raise ValueError("invalid catalog filename")
        wallpaper = (WALLPAPERS / filename).resolve()
        current = selected_background()
        if not wallpaper.is_file():
            if state:
                restore(state, current)
            raise OSError(f"wallpaper unavailable: {filename}")
        owns_current = state and str(current) in state["applied"]
        if current == wallpaper and not owns_current:
            return  # The user selected this image independently.
        previous = restorable(Path(state["previous"]) if owns_current else current)
        if previous is None:
            raise OSError("could not save the previous wallpaper")
        if current != wallpaper:
            # Until the switch is confirmed, either image may be on screen.
            save({"owner": owner, "previous": str(previous),
                  "applied": [str(current), str(wallpaper)] if owns_current else [str(wallpaper)]})
            switch(wallpaper)
        save({"owner": owner, "previous": str(previous), "applied": [str(wallpaper)]})


def main():
    action, owner, *args = sys.argv[1:]
    if action not in {"reconcile", "release"}:
        raise ValueError("unknown action")
    reconcile(action, owner, args[0] if args else "")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
