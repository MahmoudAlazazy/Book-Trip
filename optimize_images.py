from PIL import Image
from pathlib import Path
import shutil
import datetime

root = Path.cwd()
assets = root / "assets"
stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
backup = root / f"backup_before_webp_{stamp}"

if not assets.exists():
    raise SystemExit("ERROR: assets folder not found")

# Full original assets backup
shutil.copytree(assets, backup / "assets")

converted = {}
saved = 0
skipped = 0

print("\nStarting safe WebP conversion...\n")

for path in sorted(assets.rglob("*")):
    if not path.is_file() or path.suffix.lower() not in (".png", ".jpg", ".jpeg"):
        continue

    try:
        with Image.open(path) as img:
            # Preserve transparent images for a separate optimization pass
            if "A" in img.getbands():
                skipped += 1
                continue

            output = path.with_suffix(".webp")

            if output.exists():
                print(f"SKIP existing: {output.name}")
                skipped += 1
                continue

            img.convert("RGB").save(
                output, "WEBP", quality=85, method=6
            )

            old_size = path.stat().st_size
            new_size = output.stat().st_size

            # Only replace when saving at least 5%
            if new_size >= old_size * 0.95:
                output.unlink()
                skipped += 1
                continue

            relative_old = path.relative_to(root).as_posix()
            relative_new = output.relative_to(root).as_posix()

            converted[relative_old] = relative_new
            saved += old_size - new_size

            print(
                f"OK: {path.name} | "
                f"{old_size/1024/1024:.2f} MB -> "
                f"{new_size/1024/1024:.2f} MB"
            )

    except Exception as e:
        print(f"ERROR: {path.name}: {e}")

# Update literal references in project source/config files
extensions = {
    ".dart", ".yaml", ".yml", ".json", ".xml",
    ".arb", ".html", ".css", ".md"
}

changed_files = 0

for file in root.rglob("*"):
    if not file.is_file() or file.suffix.lower() not in extensions:
        continue

    if any(part in {
        ".git", ".dart_tool", "build", ".idea",
        ".vscode"
    } or part.startswith("backup_before_webp_")
       for part in file.relative_to(root).parts):
        continue

    try:
        content = file.read_text(encoding="utf-8")
        updated = content

        for old, new in converted.items():
            updated = updated.replace(old, new)
            updated = updated.replace(old.replace("/", "\\"), new)

        if updated != content:
            relative = file.relative_to(root)
            backup_file = backup / "source" / relative
            backup_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, backup_file)
            file.write_text(updated, encoding="utf-8")
            changed_files += 1

    except (UnicodeDecodeError, PermissionError):
        continue

# Remove originals only after creating backup and updating references
for old in converted:
    original = root / old
    if original.exists():
        original.unlink()

print("\n" + "=" * 45)
print("CONVERSION FINISHED")
print(f"Converted images: {len(converted)}")
print(f"Skipped images: {skipped}")
print(f"Updated source/config files: {changed_files}")
print(f"Estimated saved: {saved/1024/1024:.2f} MB")
print(f"Backup: {backup}")
print("=" * 45)
