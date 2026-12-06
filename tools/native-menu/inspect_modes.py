"""Read-only report of MM3's game-mode menus, for adding the System Link
modes (Capture the Gold, Hunter, Tag, Stayaway...) to split screen.

It reads the retail Data_hd.zip, never writes to it, and prints:
  * every game-mode constant the frontend references (constants/gameMode/...),
  * which frontend screens reference each constant,
  * the rows of every screen that sets a game mode, with each row's actions.

    python tools/native-menu/inspect_modes.py --archive game_files/Data/Data_hd.zip > modes.txt
"""
from collections import defaultdict
from pathlib import Path
import argparse
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_menu import Resource, row_button, rows  # noqa: E402

FRONTEND = "Menu/Frontend/"
MODE_PREFIX = "constants/gameMode/"


def describe(obj, depth=0, limit=4):
    """One action as 'Kind(name, name...)', nested actions included."""
    names = [ref.name for ref in obj.references() if ref.name]
    inner = [describe(ref.object, depth + 1) for ref in obj.references()
             if ref.object and not ref.object.kind.endswith("Data") and depth < limit
             and ref.object.kind not in ("Function",)]
    text = obj.kind + ("(" + ", ".join(names) + ")" if names else "")
    return text + (" [" + "; ".join(i for i in inner if i) + "]" if inner else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--all", action="store_true", help="list rows of every frontend screen")
    args = parser.parse_args()
    users = defaultdict(set)
    decoded = {}
    with zipfile.ZipFile(args.archive) as files:
        names = sorted(n for n in files.namelist() if n.startswith(FRONTEND) and not n.endswith("/"))
        for full in names:
            name = full[len(FRONTEND):]
            try:
                decoded[name] = Resource.decode(files.read(full))
            except ValueError as error:
                print(f"# {name}: not decoded ({error})")
                continue
            for string in decoded[name].strings:
                if string.startswith(MODE_PREFIX):
                    users[string].add(name)
    print("## Game-mode constants")
    for mode in sorted(users):
        print(f"{mode}: {', '.join(sorted(users[mode]))}")
    interesting = {n for screens in users.values() for n in screens}
    interesting |= {n for n in decoded if any(k in n.lower() for k in
                    ("multi", "split", "link", "live", "mode", "lobby", "session"))}
    print("\n## Frontend resources")
    print("\n".join(sorted(decoded)))
    for name in sorted(decoded if args.all else interesting):
        resource = decoded[name]
        print(f"\n## {name}")
        print("strings: " + ", ".join(s for s in resource.strings[1:]
                                      if not s.startswith("dice::meme::")))
        try:
            found = rows(resource)
        except ValueError as error:  # e.g. options/viewSetup has a non-retail button shape
            print(f"  rows not listed ({error})")
            continue
        for label, rect, row in found:
            button = row_button(row)
            action = button.parts[3].object
            print(f"  row {label} at {tuple(round(v) for v in rect)}: "
                  f"{describe(action) if action else '(no action)'}")


if __name__ == "__main__":
    main()
