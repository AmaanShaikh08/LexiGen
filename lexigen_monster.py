import gzip
import itertools
import shutil
import subprocess
from pathlib import Path

SPECIAL_CHARS = list("!@#$%^&*()-_=+[]{}|;:',.<>?/~")

COMMON_NUMBERS = [
    "0", "1", "7", "11", "12", "21", "69", "77", "88", "99",
    "100", "123", "1234", "12345", "123456", "321", "786", "1990",
    "1995", "1998", "1999", "2000", "2001", "2002", "2003", "2004",
    "2005", "2020", "2021", "2022", "2023", "2024", "2025", "2026",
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
      ⚡ LEXIGEN v1.3  |  Unlimited & Multi-Type Wordlist Engine ⚡
"""


def print_banner() -> None:
    print("\033[1;96m" + BANNER + "\033[0m")
    print("\033[1;95m  ✦━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━✦\033[0m")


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


def load_words(filepath: Path, max_words: int = 5000) -> list[str]:
    words: list[str] = []
    with filepath.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            word = line.strip()
            if word:
                words.append(word)
                if len(words) >= max_words:
                    break
    return words


def _variants(raw: str) -> list[str]:
    cleaned = raw.strip()
    if not cleaned:
        return []
    base_forms = [
        cleaned,
        cleaned.lower(),
        cleaned.capitalize(),
        cleaned.upper(),
        cleaned.translate(LEET_MAP),
        cleaned.lower().translate(LEET_MAP),
        cleaned.capitalize().translate(LEET_MAP),
    ]
    out: list[str] = list(base_forms)
    for part in cleaned.replace("-", " ").replace("_", " ").split():
        if part:
            out.extend([
                part,
                part.lower(),
                part.capitalize(),
                part.upper(),
                part.translate(LEET_MAP),
                part.lower().translate(LEET_MAP),
                part.capitalize().translate(LEET_MAP),
            ])
    return out


def collect_person_info() -> tuple[list[str], list[str]]:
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
                ("Birth Year (e.g. 2002)", "byear"),
                ("Birth Day & Month (e.g. 1508)", "bday"),
                ("Lucky / Favorite Number", "favnum"),
            ],
        ),
        (
            "03 // RELATIONSHIPS & LIFESTYLE",
            "\033[1;95m",
            [
                ("Partner / Pet / Close Friend", "circle"),
                ("City / School / Company / Brand", "place"),
                ("Hobby / Sport / Interest", "vibe"),
            ],
        ),
    ]

    person_tokens: list[str] = []
    num_tokens: list[str] = list(COMMON_NUMBERS)

    for title, color, prompts in cards:
        print(f"\n{color}  ┌── {title}\033[0m")
        for label, key in prompts:
            val = input(f"{color}  │\033[0m  {label:<32} › ").strip()
            if not val:
                continue
            if key in {"byear", "bday", "favnum"}:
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
                person_tokens.extend(_variants(w))

    return list(dict.fromkeys(person_tokens)), list(dict.fromkeys(num_tokens))


def generate_combinations(
    wordlist_path: Path,
    person_tokens: list[str],
    num_tokens: list[str],
    output_path: str = "lexigen_output.txt",
) -> int:
    rockyou_words = load_words(wordlist_path)
    combined_pool = list(dict.fromkeys(person_tokens + rockyou_words))
    priority_set = set(person_tokens)

    count = 0
    with open(output_path, "w", encoding="utf-8") as out:
        # 1. All token variations: plain, numbers, special chars, and combined patterns
        for token in person_tokens:
            out.write(f"{token}\n")
            count += 1

            for num in num_tokens:
                out.write(f"{token}{num}\n")
                out.write(f"{num}{token}\n")
                count += 2

            for sym in SPECIAL_CHARS:
                out.write(f"{token}{sym}\n")
                out.write(f"{sym}{token}\n")
                out.write(f"{sym}{token}{sym}\n")
                count += 3

                for num in num_tokens:
                    out.write(f"{token}{sym}{num}\n")
                    out.write(f"{token}{num}{sym}\n")
                    out.write(f"{sym}{token}{num}\n")
                    count += 3

        # 2. Pair combinations between profile tokens and wordlist pool (plain & symbol-joined)
        for p_word in person_tokens:
            for other in combined_pool:
                out.write(f"{p_word}{other}\n")
                out.write(f"{other}{p_word}\n")
                count += 2

                for sym in SPECIAL_CHARS:
                    out.write(f"{p_word}{sym}{other}\n")
                    out.write(f"{other}{sym}{p_word}\n")
                    count += 2

        # 3. Full pool combinations across all types (no cap)
        for w1, w2 in itertools.product(combined_pool, repeat=2):
            if w1 in priority_set and w2 in priority_set:
                continue
            out.write(f"{w1}{w2}\n")
            count += 1
            for sym in SPECIAL_CHARS:
                out.write(f"{w1}{sym}{w2}\n")
                count += 1

    return count


def main() -> None:
    print_banner()
    try:
        wordlist_file = resolve_rockyou_file()
    except FileNotFoundError as exc:
        print(f"\033[1;91m  ✘ Error: {exc}\033[0m")
        return

    person_tokens, num_tokens = collect_person_info()

    print("\n\033[1;96m  ┌── 05 // OUTPUT FILE\033[0m")
    output_file = (
        input("\033[1;96m  │\033[0m  Output filename [lexigen_output.txt] › ").strip()
        or "lexigen_output.txt"
    )
    print("\033[1;96m  └────────────────────────────────────────────────────\033[0m")

    print("\n\033[1;92m  ⚡ Generating all password combination types (unlimited)...\033[0m")
    total = generate_combinations(
        wordlist_path=wordlist_file,
        person_tokens=person_tokens,
        num_tokens=num_tokens,
        output_path=output_file,
    )
    print(f"\033[1;92m  ✔ Completed! Wrote {total:,} combinations to '{output_file}'.\033[0m")


if __name__ == "__main__":
    main()
