# Technical notes

For players, everything you need is in the [README](README.md).

## What the patcher does

`default.xex` (the launcher) and `dat162.xex` (the Omake module, loaded for that mode only) are decrypted and unpacked, patched in memory, and written back unencrypted with basic compression and a fresh page hash chain. The RSA signature is left as it was, so the result only runs on a console that doesn't check it.

Both files are recognised by the SHA-1 of their unpacked image, and both results are checked against the build that was tested on hardware (`omake_patch.py`). The code is assembled from `lib/omake_code.py`; there is no binary data in this repository.

| File | Changed |
|---|---|
| `default.xex` | 12 words in place, plus about 1.3 KB of code and data in the padding after `.text` (8237BE00) |
| `dat162.xex` | 2 words in place, plus 124 bytes in the padding after `.text` (88156400) |

## Omake training

The mode dispatcher, setup, loader and unlock check all handle Omake training (mode 17), and so does the module. Missing were:

- its entry in the Training list (table entry at 828CEF38). The new list keeps the original four in place and adds Omake last, so saved cursor positions keep their meaning. The entry counts only when the game's own unlock check (82091520) passes;
- its case in the confirm switch (820CD1CC);
- its name in the training screen's header (820D3600).

## The multiplier

- It is the word at 888D5970 in `dat162`, 0 to 99999. Items raise it, kakusei drains it (faster the higher it is), a death leaves two thirds of it, and every stage start sets it to 0 (880593D8).
- The training settings are a 0x40-byte block per mode, saved with the system data. Word +0x20 is zero-filled and unused by the launcher and the modules checked; the setting lives there.
- The module already gets a pointer to that block in training (888D417C, zero otherwise). The patch copies the setting to the multiplier at the stage start reset, and once more when the fast-forward to a later starting point ends (88056004).
- On the training screen (drawing 820D3260, input 820D5648) row 10 gets its own drawing and button code when the mode is 17. Other modes go straight to the original code.
- The over level (+0x34 in the settings) can't rise in Omake: its timer is only ever set to 0 in this module. The code that reads the level is still there, so the setting is held at 0.

## Running it by hand

```
python omake_patch.py <game folder>
python omake_patch.py --undo <game folder>
```

Needs Python 3 and pycryptodome.
