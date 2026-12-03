import gzip
import itertools
import os
import shutil
import subprocess
import sys
from pathlib import Path

SPECIAL_CHARS = list("!@#$%^&*()-_=+[]{}|;:',.<>?/~")

COMMON_NUMBERS = [
    "1", "7", "11", "12", "21", "99", "100",
    "123", "1234", "12345", "123456", "786",
    "1998", "1999", "2000", "2001", "2002", "2003",
    "2024", "2025", "2026",
]

COMMON_YEARS = [
    "1990", "1995", "1998", "1999", "2000", "2001", "2002",
    "2003", "2004", "2005", "2020", "2021", "2022", "2023",
    "2024", "2025", "2026",
]

LEET_MAP = str.maketrans({
    "a": "@",
    "A": "@",
    "e": "3",
    "E": "3",
    "i": "1",
    "I": "1",
    "o": "0",
    "O": "0",
    "s": "$",
    "S": "$",
    "t": "7",
    "T": "7",
})

CANDIDATE_TXT_PATHS = [
    Path("/usr/share/wordlists/rockyou.txt"),
    Path("/usr/share/wordlist/rockyou.txt"),
]

CANDIDATE_GZ_PATHS = [
    Path("/usr/share/wordlists/rockyou.txt.gz"),
    Path("/usr/share/wordlist/rockyou.txt.gz"),
]

BANNER = r"""
  ██╗     ███████╗██╗  ██╗██╗ ██████╗ ███████╗███╗   ██╗
  ██║     ██╔════╝╚██╗██╔╝██║██╔════╝ ██╔════╝████╗  ██║
  ██║     █████╗   ╚███╔╝ ██║██║  ███╗█████╗  ██╔██╗ ██║
  ██║     ██╔══╝   ██╔██╗ ██║██║   ██║██╔══╝  ██║╚██╗██║
  ███████╗███████╗██╔╝ ██╗██║╚██████╔╝███████╗██║ ╚████║
  ╚══════╝╚══════╝╚═╝  ╚═╝╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝
      ⚡ LEXIGEN v1.8  |  Leet, Date-Sym-Year & Adaptive Engine ⚡
"""


def print_banner() -> None:
    print("\033[1;96m" + BANNER + "\033[0m")
    print("\033[1;95m  ✦━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━✦\033[0m")


def detect_hardware_profile(output_path: str) -> dict:
    """Detects CPU cores, available RAM, and free disk space for adaptive scaling."""
    cpu_cores = os.cpu_count() or 2

    avail_ram_bytes = 512 * 1024 * 1024
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        try:
            with meminfo.open("r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        kb = int(line.split()[1])
                        avail_ram_bytes = kb * 1024
                        break
        except (OSError, ValueError):
            pass

    target_dir = Path(output_path).resolve().parent
    if not target_dir.exists():
        target_dir = Path.cwd()
    statvfs = os.statvfs(target_dir)
    free_disk_bytes = statvfs.f_frsize * statvfs.f_bavail

    avail_ram_mb = avail_ram_bytes // (1024 * 1024)
    free_disk_mb = free_disk_bytes // (1024 * 1024)

    if cpu_cores >= 8 and avail_ram_mb >= 8192 and free_disk_mb >= 20480:
        tier = "HI-TECH"
        max_file_bytes = 120 * 1024 * 1024
        max_combinations = 10_000_000
        rockyou_sample = 2500
        seen_cache = 1_500_000
    elif cpu_cores >= 4 and avail_ram_mb >= 3072 and free_disk_mb >= 5120:
        tier = "BALANCED"
        max_file_bytes = 40 * 1024 * 1024
        max_combinations = 3_000_000
        rockyou_sample = 1000
        seen_cache = 750_000
    else:
        tier = "CONSTRAINED"
        max_file_bytes = 12 * 1024 * 1024
        max_combinations = 800_000
        rockyou_sample = 350
        seen_cache = 250_000

    disk_cap_bytes = int(free_disk_bytes * 0.03)
    ram_cap_bytes = int(avail_ram_bytes * 0.12)
    effective_file_bytes = max(2 * 1024 * 1024, min(max_file_bytes, disk_cap_bytes, ram_cap_bytes))

    avg_line_bytes = 13
    effective_max_lines = min(
        max_combinations,
        max(50_000, effective_file_bytes // avg_line_bytes),
    )

    return {
        "tier": tier,
        "cpu_cores": cpu_cores,
        "avail_ram_mb": int(avail_ram_mb),
        "free_disk_mb": int(free_disk_mb),
        "max_combinations": int(effective_max_lines),
        "max_file_bytes": int(effective_file_bytes),
        "rockyou_sample": rockyou_sample,
        "seen_cache": seen_cache,
    }


def resolve_rockyou_file() -> Path:
    for txt_path in CANDIDATE_TXT_PATHS:
        if txt_path.is_file():
            print(f"\033[1;92m  ✔ Wordlist Ready   :\033[0m {txt_path}")
            return txt_path

    for gz_path in CANDIDATE_GZ_PATHS:
        if gz_path.is_file():
            target_txt = gz_path.with_suffix("")
            print(f"\033[1;93m  ⚡ Archive Found    :\033[0m {gz_path}")
            print(f"\033[1;93m  ⏳ Decompressing    : {target_txt}\033[0m")
            try:
                subprocess.run(["gunzip", "-k", "-f", str(gz_path)], check=True)
            except (subprocess.SubprocessError, FileNotFoundError):
                with gzip.open(gz_path, "rb") as f_in, open(target_txt, "wb") as f_out:
                    shutil.copyfileobj(f_in, f_out)
            if target_txt.is_file():
                print(f"\033[1;92m  ✔ Extracted File   :\033[0m {target_txt}")
                return target_txt

    raise FileNotFoundError(
        "Could not locate rockyou.txt or rockyou.txt.gz in /usr/share/wordlists/ or /usr/share/wordlist/."
    )


def load_words(filepath: Path, max_words: int) -> list[str]:
    words: list[str] = []
    with filepath.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            word = line.strip()
            if word:
                words.append(word)
                if len(words) >= max_words:
                    break
    return words


def _leet_forms(text: str) -> list[str]:
    return [
        text,
        text.translate(LEET_MAP),
        text.lower().translate(LEET_MAP),
        text.capitalize().translate(LEET_MAP),
    ]


def _variants(raw: str) -> list[str]:
    cleaned = raw.strip()
    if not cleaned:
        return []
    out: list[str] = [cleaned, cleaned.lower(), cleaned.capitalize()]
    out.extend(_leet_forms(cleaned))
    for part in cleaned.replace("-", " ").replace("_", " ").split():
        if part:
            out.extend([part, part.lower(), part.capitalize()])
            out.extend(_leet_forms(part))
    return out


def collect_person_info() -> tuple[list[str], list[str], list[str], list[str]]:
    print("\n\033[1;96m  ╔════════════════════════════════════════════════════╗\033[0m")
    print("\033[1;96m  ║          LEXIGEN - TARGET PROFILE INTAKE           ║\033[0m")
    print("\033[1;96m  ╚════════════════════════════════════════════════════╝\033[0m")

    cards = [
        (
            "01 // IDENTITY DETAILS",
            "\033[1;93m",
            [
                ("First Name", "name"),
                ("Last Name / Surname", "surname"),
                ("Nickname / Username / Tag", "nick"),
            ],
        ),
        (
            "02 // DATES & FAVORITE NUMBERS",
            "\033[1;92m",
            [
                ("Birth Year (e.g. 2002)", "year"),
                ("Birth Day & Month (e.g. 1508)", "date"),
                ("Lucky / Favorite Number", "num"),
            ],
        ),
        (
            "03 // RELATIONSHIPS & LIFESTYLE",
            "\033[1;95m",
            [
                ("Partner / Pet / Close Friend", "word"),
                ("City / School / Company / Brand", "word"),
                ("Hobby / Sport / Interest", "word"),
            ],
        ),
    ]

    person_tokens: list[str] = []
    date_tokens: list[str] = []
    year_tokens: list[str] = list(COMMON_YEARS)
    num_tokens: list[str] = list(COMMON_NUMBERS)

    for title, color, prompts in cards:
        print(f"\n{color}  ┌── {title}\033[0m")
        for label, key in prompts:
            val = input(f"{color}  │\033[0m  {label:<32} › ").strip()
            if not val:
                continue
            if key == "year":
                year_tokens.insert(0, val)
                if len(val) == 4 and val.isdigit():
                    year_tokens.insert(1, val[2:])
                num_tokens.insert(0, val)
            elif key == "date":
                date_tokens.append(val)
                num_tokens.insert(0, val)
            elif key == "num":
                num_tokens.insert(0, val)
            person_tokens.extend(_variants(val))
        print(f"{color}  └────────────────────────────────────────────────────\033[0m")

    print("\n\033[1;94m  ┌── 04 // ADDITIONAL CUSTOM WORDS\033[0m")
    extra_raw = input("\033[1;94m  │\033[0m  Enter extra words (comma-separated) › ").strip()
    print("\033[1;94m  └────────────────────────────────────────────────────\033[0m")
    if extra_raw:
        for item in extra_raw.split(","):
            w = item.strip()
            if w:
                if w.isdigit():
                    num_tokens.insert(0, w)
                    if len(w) == 4:
                        year_tokens.insert(0, w)
                    elif len(w) in {2, 4}:
                        date_tokens.append(w)
                person_tokens.extend(_variants(w))

    if not date_tokens:
        date_tokens = ["0101", "1402", "1508", "2512", "07", "11", "21"]

    return (
        list(dict.fromkeys(person_tokens)),
        list(dict.fromkeys(date_tokens)),
        list(dict.fromkeys(year_tokens)),
        list(dict.fromkeys(num_tokens)),
    )


def _date_symbol_year_patterns(
    person_tokens: list[str],
    date_tokens: list[str],
    year_tokens: list[str],
):
    """Yields date + special_char + year and word-linked date/year combinations."""
    for dt in date_tokens:
        for yr in year_tokens:
            yield f"{dt}{yr}"
            yield f"{yr}{dt}"
            for sym in SPECIAL_CHARS:
                yield f"{dt}{sym}{yr}"
                yield f"{yr}{sym}{dt}"
                yield f"{sym}{dt}{sym}{yr}"

        for token in person_tokens[:25]:
            for yr in year_tokens[:12]:
                for sym in SPECIAL_CHARS:
                    yield f"{token}{sym}{dt}{sym}{yr}"
                    yield f"{token}{dt}{sym}{yr}"
                    yield f"{dt}{sym}{yr}{sym}{token}"


def _token_leet_and_symbol_patterns(person_tokens: list[str], num_tokens: list[str]):
    """Yields plain, leet, numeric, and all-special-character variations."""
    for token in person_tokens:
        for form in _leet_forms(token):
            yield form
            for num in num_tokens:
                yield f"{form}{num}"
                yield f"{num}{form}"
            for sym in SPECIAL_CHARS:
                yield f"{form}{sym}"
                yield f"{sym}{form}"
                yield f"{sym}{form}{sym}"
                for num in num_tokens[:8]:
                    yield f"{form}{sym}{num}"
                    yield f"{form}{num}{sym}"


def _profile_rockyou_pairs(person_tokens: list[str], rockyou_words: list[str]):
    """Yields paired combinations between profile tokens (including leet) and rockyou words."""
    for p_word in person_tokens:
        leet_p = p_word.translate(LEET_MAP)
        for r_word in rockyou_words:
            yield f"{p_word}{r_word}"
            yield f"{r_word}{p_word}"
            if leet_p != p_word:
                yield f"{leet_p}{r_word}"
                yield f"{r_word}{leet_p}"
            for sym in SPECIAL_CHARS:
                yield f"{p_word}{sym}{r_word}"
                yield f"{r_word}{sym}{p_word}"
                if leet_p != p_word:
                    yield f"{leet_p}{sym}{r_word}"


def _pool_combinations(combined_pool: list[str], priority_set: set[str]):
    """Yields broader combined pool pairs with and without special character separators."""
    for w1, w2 in itertools.product(combined_pool, repeat=2):
        if w1 in priority_set and w2 in priority_set:
            continue
        yield f"{w1}{w2}"
        sym = SPECIAL_CHARS[(len(w1) + len(w2)) % len(SPECIAL_CHARS)]
        yield f"{w1}{sym}{w2}"


def generate_combinations(
    wordlist_path: Path,
    person_tokens: list[str],
    date_tokens: list[str],
    year_tokens: list[str],
    num_tokens: list[str],
    output_path: str,
    hw_profile: dict,
) -> int:
    rockyou_words = load_words(wordlist_path, max_words=hw_profile["rockyou_sample"])
    combined_pool = list(dict.fromkeys(person_tokens + rockyou_words))
    priority_set = set(person_tokens)

    max_combinations = hw_profile["max_combinations"]
    max_file_bytes = hw_profile["max_file_bytes"]
    max_seen_cache = hw_profile["seen_cache"]

    streams = [
        _date_symbol_year_patterns(person_tokens, date_tokens, year_tokens),
        _token_leet_and_symbol_patterns(person_tokens, num_tokens),
        _profile_rockyou_pairs(person_tokens, rockyou_words),
        _pool_combinations(combined_pool, priority_set),
    ]

    seen: set[str] = set()
    count = 0
    bytes_written = 0

    with open(output_path, "w", encoding="utf-8") as out:
        while count < max_combinations and bytes_written < max_file_bytes:
            progressed = False
            for stream in streams:
                if count >= max_combinations or bytes_written >= max_file_bytes:
                    break
                try:
                    candidate = next(stream)
                except StopIteration:
                    continue
                progressed = True

                if len(seen) < max_seen_cache:
                    if candidate in seen:
                        continue
                    seen.add(candidate)

                line = f"{candidate}\n"
                encoded = line.encode("utf-8", errors="ignore")
                if bytes_written + len(encoded) > max_file_bytes:
                    return count

                out.write(line)
                bytes_written += len(encoded)
                count += 1

                if count % 500_000 == 0:
                    size_mb = bytes_written / (1024 * 1024)
                    print(f"\033[1;93m  ⏳ Progress: {count:,} entries ({size_mb:.1f} MB)\033[0m")

            if not progressed:
                break

    return count


def main() -> None:
    if sys.version_info < (3, 9):
        print("\033[1;91m  ✘ Python 3.9+ is required to run LexiGen.\033[0m")
        return

    print_banner()
    try:
        wordlist_file = resolve_rockyou_file()
    except FileNotFoundError as exc:
        print(f"\033[1;91m  ✘ Error: {exc}\033[0m")
        return

    person_tokens, date_tokens, year_tokens, num_tokens = collect_person_info()

    print("\n\033[1;96m  ┌── 05 // ADAPTIVE HARDWARE PROFILE & OUTPUT\033[0m")
    output_file = (
        input("\033[1;96m  │\033[0m  Output filename [lexigen_output.txt] › ").strip()
        or "lexigen_output.txt"
    )
    hw = detect_hardware_profile(output_file)
    print(f"\033[1;96m  │\033[0m  Detected Tier      : {hw['tier']} ({hw['cpu_cores']} cores)")
    print(f"\033[1;93m  │\033[0m  Available RAM      : {hw['avail_ram_mb']:,} MB")
    print(f"\033[1;93m  │\033[0m  Free Disk Space    : {hw['free_disk_mb']:,} MB")
    print(
        f"\033[1;92m  │\033[0m  Adaptive Limit     : {hw['max_combinations']:,} entries "
        f"(max {hw['max_file_bytes'] / (1024 * 1024):.0f} MB)"
    )
    print("\033[1;96m  └────────────────────────────────────────────────────\033[0m")

    print("\n\033[1;92m  ⚡ Generating combinations adapted to this machine...\033[0m")
    total = generate_combinations(
        wordlist_path=wordlist_file,
        person_tokens=person_tokens,
        date_tokens=date_tokens,
        year_tokens=year_tokens,
        num_tokens=num_tokens,
        output_path=output_file,
        hw_profile=hw,
    )
    final_mb = Path(output_file).stat().st_size / (1024 * 1024) if Path(output_file).exists() else 0.0
    print(
        f"\033[1;92m  ✔ Completed! Wrote {total:,} combinations ({final_mb:.2f} MB) to '{output_file}'.\033[0m"
    )


if __name__ == "__main__":
    main()
