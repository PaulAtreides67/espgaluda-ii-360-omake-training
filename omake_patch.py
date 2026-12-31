#!/usr/bin/env python3
"""omake_patch.py: Omake! training with a multiplier setting for Espgaluda II (Xbox 360).

  python omake_patch.py <game folder or its default.xex>          patch
  python omake_patch.py --undo <game folder or its default.xex>   put the original files back

Changes two files in the game folder: default.xex and dat162.xex. Each original is kept beside it as
<name>.bak, and a second run starts again from the .bak files. Nothing is written unless both files are
recognised and both results match the tested build.
"""
import contextlib
import hashlib
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
import omake_code  # noqa: E402
from xexbuild import build_xex  # noqa: E402
from xexcommon import be32, unpack_image  # noqa: E402

VERSION = "1.0"

# name, what builds it, SHA-1 of: the original file, the original's unpacked image, the patched image, the tested file
FILES = [
    ("default.xex", omake_code.patch_default,
     "12dfadda6f2afa0ed007e413ae7acd52af782ab5", "f388f2b79cf110c460dccec06bb09700fe5c5d2d", "d781e59d5a97eaf6be8ee242437e5613b97e7a31", "e4b2688aee147547530c724f56a82679caba6ef0"),
    ("dat162.xex", omake_code.patch_dat162,
     "bbfebabd532d2ba5cc99ae4d8b803cc694fc74f2", "f5f8999eaa323a6e6892a7724187487d420510f6", "aa85f8b8f2e9e54d0259d3447bd2071e84247e2e", "12626f7331afe4d5a99c7e2c96aa5fd61b56d5f3"),
]


class PatchError(Exception):
    pass


def sha1(data):
    return hashlib.sha1(data).hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def game_folder(arg):
    p = os.path.abspath(arg.strip().strip('"'))
    if os.path.isfile(p):
        p = os.path.dirname(p)
    if not os.path.isdir(p):
        raise PatchError("Folder not found: %s" % p)
    # default.xex.bak alone: an earlier run was cut off between moving the original and writing the new file
    if not any(os.path.isfile(os.path.join(p, n)) for n in ("default.xex", "default.xex.bak")):
        raise PatchError("There is no default.xex in %s.\nPick the Espgaluda II game folder." % p)
    return p


def identify(data, spec):
    """('original', image), ('patched', None) or ('other', None), by what the file unpacks to."""
    try:
        image, _ = unpack_image(data)
    except Exception:  # damaged, or packed in a way the retail files are not
        return "other", None
    h = sha1(image)
    if h == spec[3]:
        return "original", image
    return ("patched" if h == spec[4] else "other"), None


def load_originals(folder):
    """{name: (file bytes, image)}. Uses <name>.bak when present."""
    out, problems, already = {}, [], 0
    for spec in FILES:
        name = spec[0]
        path = os.path.join(folder, name)
        bak = path + ".bak"
        if os.path.isfile(bak):
            data = read(bak)
            kind, image = identify(data, spec)
            if kind != "original":
                problems.append("%s.bak is not the original game file." % name)
                continue
            # a file some other tool wrote after our backup would be lost: refuse it
            if os.path.isfile(path) and identify(read(path), spec)[0] == "other":
                problems.append("%s was changed by another tool." % name)
                continue
            out[name] = (data, image)
        elif not os.path.isfile(path):
            problems.append("%s is missing." % name)
        else:
            data = read(path)
            kind, image = identify(data, spec)
            if kind == "original":
                out[name] = (data, image)
            elif kind == "patched":
                already += 1
                problems.append("%s is already patched, but its .bak (the original) is gone." % name)
            else:
                problems.append("%s is not the file this patch expects (another version of the game, "
                                "or changed by another tool)." % name)
    if already == len(FILES):
        raise PatchError("This game folder is already patched. Nothing to do.")
    if problems:
        raise PatchError("Nothing was changed:\n  " + "\n  ".join(problems))
    return out


def build(spec, data, image):
    name, make, orig_file, _, want_image, want_file = spec
    try:
        new = make(image)
        out = build_xex(data[:be32(data, 8)], new)
        ok = sha1(new) == want_image and unpack_image(out)[0] == new
    except (AssertionError, ValueError) as e:
        raise PatchError("Building %s failed: %s" % (name, e))
    if not ok or (sha1(data) == orig_file and sha1(out) != want_file):
        raise PatchError("The new %s does not match the tested build. Nothing was changed." % name)
    return out


def patch(folder):
    originals = load_originals(folder)
    print("Checking your files ... OK")
    results = {}
    for spec in FILES:
        print("Building %s ..." % spec[0])
        results[spec[0]] = build(spec, *originals[spec[0]])
    # Write every new file before moving an original: if the drive fills up, the game folder is still as it was.
    try:
        for name in results:
            with open(os.path.join(folder, name) + ".new", "wb") as f:
                f.write(results[name])
    except OSError:
        for name in results:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(folder, name) + ".new")
        raise
    for name in results:
        path = os.path.join(folder, name)
        if not os.path.isfile(path + ".bak"):
            os.replace(path, path + ".bak")
        os.replace(path + ".new", path)
        print("  patched %s" % name)
    print("\nDone. Copy default.xex and dat162.xex to the game folder on your console.\n"
          "Keep the .bak files on your PC: undo_patch.bat needs them.")


def undo(folder):
    restore, missing = [], []
    for spec in FILES:
        name = spec[0]
        path = os.path.join(folder, name)
        if os.path.isfile(path + ".bak"):
            if identify(read(path + ".bak"), spec)[0] != "original":
                raise PatchError("%s.bak is not the original game file. Nothing was changed." % name)
            restore.append(name)
        elif not os.path.isfile(path) or identify(read(path), spec)[0] != "original":
            missing.append(name)
    if missing:
        raise PatchError("No original (.bak) found for: %s. Nothing was changed." % ", ".join(missing))
    if not restore:
        raise PatchError("This folder already holds the original files. Nothing to do.")
    for name in restore:
        path = os.path.join(folder, name)
        os.replace(path + ".bak", path)
        print("  restored %s" % name)
    print("\nDone. The game folder holds the original files again.")


def main(argv):
    print("Espgaluda II - Omake! training %s\n" % VERSION)
    args = argv[1:]
    undoing = args[:1] == ["--undo"]
    if undoing:
        args = args[1:]
    if len(args) != 1:
        print(__doc__.strip())
        return 2
    try:
        folder = game_folder(args[0])
        print("Game folder: %s\n" % folder)
        (undo if undoing else patch)(folder)
    except (PatchError, OSError) as e:
        print("ERROR: %s" % e)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
