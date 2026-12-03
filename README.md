# LexiGen
LexiGen is a tool that generates password combinations with automatic rockyou.txt detection and generates a file according to system capacity.
# LexiGen v1.8 — Adaptive Wordlist & Pattern Combination Engine

LexiGen is a command-line Python utility that resolves a local `rockyou.txt` wordlist (decompressing `.gz` archives via `gunzip` when needed), collects target profile details through an interactive terminal interface, and generates multi-type string combinations scaled to the host system's hardware capabilities.

## Features

- **Automatic Wordlist Detection & Decompression:** Checks `/usr/share/wordlists/rockyou.txt` and `/usr/share/wordlist/rockyou.txt`. If only a `.gz` archive is found in those locations, it decompresses the `.txt` file using `gunzip` (with a Python `gzip` fallback).
- **Interactive Profile Intake:** Prompts for identity details, dates and numbers, relationship/lifestyle terms, and custom comma-separated words.
- **Multi-Type Pattern Generation:**
  - **Date, Symbol & Year Patterns:** Combines dates, symbols, and years (`<date><sym><year>`, `<year><sym><date>`, `<sym><date><sym><year>`, and word-linked variants).
  - **Leet Mode Substitutions:** Generates character-substituted forms (`a -> @`, `e -> 3`, `i -> 1`, `o -> 0`, `s -> $`, `t -> 7`) across original, lowercase, and capitalized tokens.
  - **Special Characters & Numbers:** Applies standard punctuation/symbols (`!@#$%^&*()-_=+[]{}|;:',.<>?/~`) and common/profile numbers as prefixes, suffixes, wrappers, and separators.
  - **Wordlist Pairing:** Pairs profile tokens (including leet variants) with sampled `rockyou.txt` entries and combined pool pairs.
- **Adaptive Hardware Scaling:** Inspects CPU cores, available RAM (`/proc/meminfo`), and free disk space (`os.statvfs`) to classify the machine (`HI-TECH`, `BALANCED`, or `CONSTRAINED`) and bound output line count and file size accordingly.

## Requirements

- Python 3.9+ (uses only standard library modules: `gzip`, `itertools`, `os`, `shutil`, `subprocess`, `sys`, `pathlib`)
- Linux / Kali-compatible environment with `/usr/share/wordlists/rockyou.txt` (or `.gz`) and `gunzip`

## Usage

1. Save the script as `lexigen.py`.
2. Run it from your terminal:

```bash
python3 lexigen.py
