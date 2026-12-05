# KBWarrior

A typing speed test that runs entirely inside your terminal, with a retro
command-prompt look. It has no dependencies beyond Python itself.

```
#   # #### #   #   ###  ####  ####  ##### ###  ####
#  #  #   # #   #  #   # #   # #   #   #  #   # #   #
###   #### # # #  ##### ####  ####    #  #   # ####
...
C:\KBWARRIOR> select --time
```

## Features

- Menu with named modes: Sprint (15s), Classic (30s), Marathon (60s) and Endurance (120s),
  each showing your personal best
- Live test screen with a countdown and progress bar that turn yellow, then red, as time runs out
- Live WPM, accuracy, keystroke and error counters
- Colour-coded text: green is correct, red is a mistake, the cursor is highlighted
- Results screen with your rank (Rookie, Squire, Knight, Warrior, Champion, Legend),
  WPM, raw WPM, accuracy, character counts and a bar chart of your speed second by second
- History screen with every past test, your average and best WPM, and a trend graph
- Key hints on every screen in the form `[H] History`

## Requirements

- Python 3.8 or newer
- A terminal at least **50 columns x 14 rows** (bigger looks nicer)

**Linux / macOS:** nothing to install, `curses` is built in.

**Windows:** install the curses port once:

```
pip install windows-curses
```

Windows Terminal or PowerShell gives the best colours, but classic `cmd` works too.

## Run

The quickest way, from the project folder:

```
python kbwarrior.py
```

### Install it as a command (recommended)

Install once, then just type `kbwarrior` in any terminal, from any folder.
In the project folder (the one containing `pyproject.toml`) run:

```
pip install -e .
```

On Windows this also installs `windows-curses` for you. After that:

```
kbwarrior
```

The `-e` means "editable": the command runs the file in your project folder, so
edits and updates to `kbwarrior.py` take effect immediately. Don't move or
delete the folder afterwards. If you'd rather make a standalone copy, use
`pip install .` instead (re-run it after any update).

To remove it: `pip uninstall kbwarrior`

If the terminal says `kbwarrior` is not recognized, pip's `Scripts` folder
isn't on your PATH. Either add it (pip prints its location in a warning during
install; for the standard Windows install it is
`C:\Users\<you>\AppData\Local\Programs\Python\Python312\Scripts`), or run
it as `python -m kbwarrior` which always works.

## Controls

| Where   | Key                | Action                         |
|---------|--------------------|--------------------------------|
| Menu    | Up / Down (or k/j) | Choose a duration              |
| Menu    | 1-4                | Pick a duration and start      |
| Menu    | Enter / Space      | Start                          |
| Menu    | H                  | Open your test history         |
| Menu    | Q / Esc            | Quit                           |
| History | Up / Down / PgUp / PgDn | Scroll (newest first)     |
| History | Esc / Enter        | Back to the menu               |
| Test    | Any character      | Type (the timer starts on your first key) |
| Test    | Backspace          | Correct a mistake              |
| Test    | Tab                | Restart with new words         |
| Test    | Esc                | Back to the menu               |
| Results | Enter / Tab        | Try again                      |
| Results | Esc                | Back to the menu (then Q to quit) |
| Any     | Ctrl+C             | Quit immediately               |

## How scoring works

- **WPM** = (correct characters / 5) per minute. Mistakes you leave in the text don't count.
- **Raw WPM** = all typed characters / 5 per minute, including mistakes.
- **Accuracy** = share of keystrokes that were correct when pressed. Fixing a
  mistake with Backspace still counts it as an error.

## Personal bests

Your best WPM for each duration is stored in `~/.kbwarrior_scores.json`
(your home folder). Delete that file to reset your scores.

## History

Every finished test is logged to `~/.kbwarrior_history.json` (your home folder):
date, duration, WPM, raw WPM and accuracy. Press **H** on the menu to browse it,
newest first. The top of the screen shows how many tests you've taken, your
average and best WPM, and a small trend graph of your recent tests. The record
holder is marked with `*`. The most recent 500 tests are kept. Delete the file
to clear your history.

## Customising

Open `kbwarrior.py` and edit:

- `WORDS` to change the word pool
- `DURATIONS` to change the available test lengths
- `RANKS` to change the rank thresholds

## Troubleshooting

- **"Terminal too small"**: enlarge the window or reduce the font size.
- **Colours look wrong or text is hard to see**: use a terminal that supports
  256 colours (`TERM=xterm-256color` on Linux/macOS).
- **`ModuleNotFoundError: curses` on Windows**: run `pip install windows-curses`
  (or install KBWarrior with `pip install -e .`, which does it for you).
- **Crashes**: the error is saved to `~/.kbwarrior_crash.log` in your home folder.
- **Esc feels slow**: some terminals add a delay to Esc; KBWarrior sets it low
  by default, but you can use Tab or the menu keys instead.
