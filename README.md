# Espgaluda II (Xbox 360) – Omake! training

**Omake!**, the unlockable extra mode in Espgaluda II, is missing from the game's Training menu. This patch adds it, along with a setting no other mode has: the **starting multiplier**.

Most of Omake! training was already in the game, finished but left out of the menu. This patch puts it back.

## What you get

- **Omake! in the Training menu.** Pick your stage, starting point, power and everything else, just like in the other training modes.
- **A Multiplier setting.** Start with any multiplier from **0 to 99999**. Practice a boss with a full multiplier, or a stage with the value you'd really have by then, without building it up first.

| Button | Multiplier |
|---|---|
| D-pad left / right | -100 / +100 (hold to keep going) |
| Left stick left / right | the same, up to 1000 at a time when pushed all the way |
| X / A | -10000 / +10000 |

The multiplier takes the place of *Over Level* on the Omake! training screen, because the over level never goes up in Omake!. The game remembers your setting, and restarting from the pause menu brings the multiplier back to it.

The other modes play exactly as before, and your saves, scores and replays are untouched.

Tested on a real Xbox 360 (RGH).

## What you need

- **Your own copy of Espgaluda II for Xbox 360**, as a folder of loose files: `default.xex`, `dat00.xex`, `dat162.xex` and so on. The game isn't included in this download. If yours is an ISO or a Games on Demand package, extract it to a folder first.
- An **RGH/JTAG Xbox 360** that runs games from its hard drive or USB.
- **Omake! unlocked.** It appears in Training once you've unlocked it for normal play. If you don't have it yet, finish the game once.
- A Windows PC with **Python 3** ([python.org](https://www.python.org/downloads/)). When you install it, tick **"Add python.exe to PATH"**. The first time you run the patcher, it also downloads a small Python add-on (pycryptodome) that it needs to read the game's files, so be online for that first run.

## How to install

1. Download `espgaluda-ii-omake-training-1.0.zip` from the [Releases](../../releases) page and unzip it.
2. Drag your Espgaluda II game folder onto **`omake_patch.bat`**.
3. Wait a few seconds until it says **Done**.
4. Copy **`default.xex`** and **`dat162.xex`** to the game folder on your console, replacing the old ones. You need both.

Then go to **Training** in the main menu. Omake! is the last entry.

## Going back

Drag the game folder on your PC onto **`undo_patch.bat`**, then copy the same two files to your console again. This needs the `.bak` files the patcher made, so keep them.

## If something goes wrong

- **Omake! isn't in the Training menu.** Check that you can pick it for normal play. If you can't, it isn't unlocked on the profile you're using.
- **The multiplier always starts at 0.** `dat162.xex` wasn't copied to the console.
- **The patcher says a file isn't the one it expects.** You have another version of the game, or another tool has changed the file. The patcher leaves your files alone in that case.
- Running the patcher twice is safe: it always starts again from the originals.

## Credits

Espgaluda II © CAVE. This is an unofficial fan patch, not connected with CAVE or Microsoft.

How the patch works, for developers: see [TECHNICAL.md](TECHNICAL.md).

## License

The patcher is free to use and share under the MIT license (see `LICENSE`). It contains no game files.
