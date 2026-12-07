# KBWarrior

A typing speed test that runs entirely inside your terminal, with a retro
command-prompt look. Pick a mode, type the words, and get your WPM, accuracy
and rank. Your personal bests and a full history are saved automatically.

```
#   # ####  #   #  ###  ####  ####  #####  ###  ####
#  #  #   # #   # #   # #   # #   #   #   #   # #   #
###   ####  # # # ##### ####  ####    #   #   # ####
#  #  #   # ## ## #   # #  #  #  #    #   #   # #  #
#   # ####  #   # #   # #   # #   # #####  ###  #   #

             KBWarrior [Version 1.1.0]
       Train your fingers. Defeat your WPM.

   +- SELECT MODE -------------------------------+
   |                                              |
   |   [1]   15s  Sprint      best: 71 wpm        |
   | > [2]   30s  Classic     best: 64 wpm        |
   |   [3]   60s  Marathon    best: 58 wpm        |
   |   [4]  120s  Endurance   best: --            |
   |                                              |
   +----------------------------------------------+
    Tests played 12    Best 71.4 WPM    Rank WARRIOR

   [Up/Down] Select   [Enter] Start   [1-4] Quick start
                 [H] History   [Q] Quit
```

## Install

```
pip install kbwarrior
```

Then, in any terminal:

```
kbwarrior
```

Requires Python 3.8 or newer. On Windows the `windows-curses` package is
installed for you automatically. On Linux and macOS, `curses` is built in.

If the terminal says `kbwarrior` is not recognized, pip's scripts folder isn't
on your PATH. Run it as `python -m kbwarrior` instead (this always works), or
add the folder pip names in its install warning to your PATH. On Windows that is
usually `C:\Users\<you>\AppData\Local\Programs\Python\Python312\Scripts`.

To remove it: `pip uninstall kbwarrior`

### Run from source

```
git clone https://github.com/YOUR-USERNAME/kbwarrior
cd kbwarrior
pip install -e .
kbwarrior
```

On Windows, if `pip` is not recognized, use `python -m pip install -e .`
(or the full path to your `python.exe`).

## Features

- Named modes: Sprint (15s), Classic (30s), Marathon (60s) and Endurance (120s),
  each showing your personal best
- Live countdown and progress bar that turn yellow, then red, as time runs out
- Live WPM, accuracy, keystroke and error counters
- Colour-coded text: green is correct, red is a mistake, the cursor is highlighted
- Results screen with your rank (Rookie, Squire, Knight, Warrior, Champion, Legend),
  WPM, raw WPM, accuracy, character counts and a bar chart of your speed second by second
- History screen with every past test, your average and best WPM, and a trend graph
- Key hints on every screen in the form `[H] History`

Your terminal needs to be at least **50 columns x 15 rows**. Bigger looks nicer.
Windows Terminal or PowerShell gives the best colours, but classic `cmd` works too.

## Controls

| Where   | Key                     | Action                                    |
|---------|-------------------------|-------------------------------------------|
| Menu    | Up / Down (or k / j)    | Choose a mode                             |
| Menu    | 1-4                     | Pick a mode and start                     |
| Menu    | Enter / Space           | Start                                     |
| Menu    | H                       | Open your test history                    |
| Menu    | Q / Esc                 | Quit                                      |
| Test    | Any character           | Type (the timer starts on your first key) |
| Test    | Backspace               | Correct a mistake                         |
| Test    | Tab                     | Restart with new words                    |
| Test    | Esc                     | Back to the menu                          |
| Results | Enter / Tab             | Try again                                 |
| Results | Esc                     | Back to the menu                          |
| History | Up / Down / PgUp / PgDn | Scroll (newest first)                     |
| History | Esc / Enter             | Back to the menu                          |
| Any     | Ctrl+C                  | Quit immediately                          |

The results screen only reacts to Enter, Tab and Esc, so stray letters from
typing past the end of the timer can't close the game by accident.

## How scoring works

- **WPM** = (correct characters / 5) per minute. Mistakes you leave in the text don't count.
- **Raw WPM** = all typed characters / 5 per minute, including mistakes.
- **Accuracy** = share of keystrokes that were correct when pressed. Fixing a
  mistake with Backspace still counts it as an error.

## Your data

KBWarrior keeps three small files in your home folder:

| File                          | What it holds                                      |
|-------------------------------|----------------------------------------------------|
| `~/.kbwarrior_scores.json`    | Your best WPM for each duration                    |
| `~/.kbwarrior_history.json`   | Every finished test (most recent 500)              |
| `~/.kbwarrior_crash.log`      | The error details if the game ever crashes         |

Nothing is sent anywhere. Delete a file to reset it.

## Customising

Open `kbwarrior.py` and edit:

- `WORDS` to change the word pool
- `DURATIONS` and `MODE_NAMES` to change the available test lengths
- `RANKS` to change the rank thresholds

## Troubleshooting

- **"Terminal too small"**: enlarge the window or reduce the font size.
- **Colours look wrong or text is hard to see**: use a terminal that supports
  256 colours (`TERM=xterm-256color` on Linux/macOS).
- **`ModuleNotFoundError: curses` on Windows**: run `pip install windows-curses`
  (installing KBWarrior with pip does this for you).
- **The game closes with an error**: the details are saved to
  `~/.kbwarrior_crash.log`. Please include them when reporting a bug.
- **Esc feels slow**: some terminals add a delay to Esc. KBWarrior sets it low
  by default, and Tab and the menu keys work as alternatives.

## Contributing

Bug reports and pull requests are welcome. If something looks wrong in your
terminal, say which one you use (Windows Terminal, `cmd`, iTerm, GNOME Terminal...)
and its size.

## License

MIT. See [LICENSE](LICENSE).
