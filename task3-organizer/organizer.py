import logging
import os
import shutil
import sys
from pathlib import Path

# ---------- 1. Which extension goes into which folder ----------
CATEGORIES = {
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt",
                  ".xls", ".xlsx", ".csv", ".ppt", ".pptx"],
    "Images":    [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"],
    "Videos":    [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Archives":  [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code":      [".py", ".js", ".ts", ".html", ".css", ".java",
                  ".c", ".cpp", ".json", ".sh"],
}

# Flip it into the form {'.pdf': 'Documents', '.jpg': 'Images', ...}
EXTENSION_MAP = {ext: folder
                 for folder, extensions in CATEGORIES.items()
                 for ext in extensions}

SCRIPT_DIR = Path(__file__).resolve().parent
LOG_FILE = SCRIPT_DIR / "organizer.log"


# ---------- 2. Logging (to the screen AND to organizer.log) ----------
def setup_logging():
    logger = logging.getLogger("organizer")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                  "%Y-%m-%d %H:%M:%S")
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger


# ---------- 3. Handle files with the same name ----------
def unique_destination(destination):
    """If 'report.pdf' exists, return 'report (1).pdf', 'report (2).pdf', ..."""
    if not destination.exists():
        return destination

    counter = 1
    while True:
        new_name = f"{destination.stem} ({counter}){destination.suffix}"
        candidate = destination.with_name(new_name)
        if not candidate.exists():
            return candidate
        counter += 1


# ---------- 4. The main work ----------
def organize(folder, dry_run, logger):
    moved = 0
    skipped = 0
    errors = 0
    per_category = {name: 0 for name in CATEGORIES}

    try:
        with os.scandir(folder) as entries:
            files = [e for e in entries if e.is_file()]
    except PermissionError:
        logger.error(f"No permission to read the folder: {folder}")
        return moved, skipped, errors + 1, per_category

    for entry in files:
        # Never touch this script or its log file
        if entry.name in ("organizer.py", "organizer.log"):
            continue

        extension = Path(entry.name).suffix.lower()
        category = EXTENSION_MAP.get(extension)

        if category is None:
            skipped += 1
            logger.info(f"SKIPPED  {entry.name} (unknown type '{extension}')")
            continue

        target_folder = folder / category
        destination = unique_destination(target_folder / entry.name)

        if dry_run:
            logger.info(f"PREVIEW  {entry.name} -> {category}/{destination.name}")
            moved += 1
            per_category[category] += 1
            continue

        try:
            target_folder.mkdir(exist_ok=True)
            destination = unique_destination(target_folder / entry.name)
            shutil.move(entry.path, str(destination))
            logger.info(f"MOVED    {entry.name} -> {category}/{destination.name}")
            moved += 1
            per_category[category] += 1
        except PermissionError:
            errors += 1
            logger.error(f"No permission to move: {entry.name}")
        except FileExistsError:
            errors += 1
            logger.error(f"File already exists: {entry.name}")
        except OSError as problem:
            errors += 1
            logger.error(f"Could not move {entry.name}: {problem}")

    return moved, skipped, errors, per_category


# ---------- 5. Summary ----------
def print_summary(folder, dry_run, moved, skipped, errors, per_category):
    line = "=" * 44
    title = "PREVIEW SUMMARY (nothing was moved)" if dry_run else "EXECUTION SUMMARY"
    print("\n" + line)
    print(f"{title:^44}")
    print(line)
    print(f"Folder: {folder}")
    print("-" * 44)
    for name, count in per_category.items():
        print(f"{name:<12}{count:>6} file(s)")
    print("-" * 44)
    label = "Would move" if dry_run else "Total moved"
    print(f"{label:<12}{moved:>6}")
    print(f"{'Skipped':<12}{skipped:>6}")
    print(f"{'Errors':<12}{errors:>6}")
    print(line)
    print(f"Log saved to: {LOG_FILE}")


# ---------- 6. Main ----------
def main():
    print("=== AUTOMATED FILE ORGANIZER ===")

    if len(sys.argv) > 1:
        answer = sys.argv[1]
    else:
        answer = input("Folder to organize (press Enter for your Downloads folder): ").strip()

    folder = Path(answer.strip('"')) if answer else Path.home() / "Downloads"

    if not folder.is_dir():
        print(f"Error: '{folder}' is not a folder.")
        return

    preview = input("Preview only, without moving files? [Y/n]: ").strip().lower()
    dry_run = preview != "n"

    logger = setup_logging()
    logger.info(f"Started on: {folder} (preview={dry_run})")

    moved, skipped, errors, per_category = organize(folder, dry_run, logger)
    print_summary(folder, dry_run, moved, skipped, errors, per_category)

    if dry_run and moved > 0:
        print("\nHappy with the preview? Run again and answer 'n' to move the files.")


if __name__ == "__main__":
    main()