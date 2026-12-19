from __future__ import annotations

import argparse
import os
import stat
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

DEFAULT_MIN_AGE_HOURS = 24
FILE_ATTRIBUTE_REPARSE_POINT = 0x0400


@dataclass
class ScanResult:
    files: list[Path]
    total_bytes: int
    skipped: int
    errors: int


@dataclass
class CleanResult:
    deleted: int
    freed_bytes: int
    failed: int


def is_reparse_point(path: Path) -> bool:
    """Return True for symlinks, junctions and Windows reparse points."""
    try:
        info = path.lstat()
    except OSError:
        return True
    if stat.S_ISLNK(info.st_mode):
        return True
    return bool(getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT)


def get_safe_temp_directory() -> Path | None:
    """Allow only the current user's LOCALAPPDATA/Temp directory."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None
    base = Path(local_app_data)
    candidate = base / "Temp"
    try:
        if not base.is_dir() or is_reparse_point(base):
            return None
        if not candidate.is_dir() or is_reparse_point(candidate):
            return None
        resolved_base = base.resolve(strict=True)
        resolved_candidate = candidate.resolve(strict=True)
        if resolved_candidate.parent != resolved_base:
            return None
        if resolved_candidate.name.casefold() != "temp":
            return None
        return resolved_candidate
    except (OSError, RuntimeError):
        return None


def is_within_root(path: Path, root: Path) -> bool:
    try:
        path.resolve(strict=True).relative_to(root)
        return True
    except (OSError, RuntimeError, ValueError):
        return False


def scan_directory(root: Path, min_age_hours: int) -> ScanResult:
    files: list[Path] = []
    total_bytes = skipped = errors = 0
    cutoff = datetime.now().timestamp() - min_age_hours * 3600

    def walk(directory: Path) -> None:
        nonlocal total_bytes, skipped, errors
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    try:
                        info = entry.stat(follow_symlinks=False)
                        attributes = getattr(info, "st_file_attributes", 0)
                        if stat.S_ISLNK(info.st_mode) or attributes & FILE_ATTRIBUTE_REPARSE_POINT:
                            skipped += 1
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            walk(path)
                            continue
                        if not stat.S_ISREG(info.st_mode) or info.st_mtime > cutoff:
                            skipped += 1
                            continue
                        if not is_within_root(path, root):
                            skipped += 1
                            continue
                        files.append(path)
                        total_bytes += info.st_size
                    except OSError:
                        errors += 1
        except OSError:
            errors += 1

    walk(root)
    return ScanResult(files, total_bytes, skipped, errors)


def format_size(value: int) -> str:
    amount = float(value)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if amount < 1024:
            return f"{amount:.2f} {unit}"
        amount /= 1024
    return f"{amount:.2f} ПБ"


def show_preview(result: ScanResult) -> None:
    print("\n=== Предпросмотр BonyaCleaner ===")
    print(f"Найдено файлов: {len(result.files)}")
    print(f"Потенциально освободится: {format_size(result.total_bytes)}")
    print(f"Пропущено объектов: {result.skipped}")
    print(f"Ошибок чтения: {result.errors}")
    if result.files:
        print("\nПервые 30 файлов:")
        for path in result.files[:30]:
            print(f"  {path}")
        if len(result.files) > 30:
            print(f"  ... и ещё {len(result.files) - 30}")


def clean_files(root: Path, files: list[Path]) -> CleanResult:
    deleted = freed_bytes = failed = 0
    for path in files:
        try:
            if is_reparse_point(path) or not is_within_root(path, root):
                failed += 1
                continue
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                failed += 1
                continue
            size = info.st_size
            path.unlink()
            deleted += 1
            freed_bytes += size
        except OSError as exc:
            failed += 1
            print(f"[ПРОПУСК] {path.name}: {exc}")
    return CleanResult(deleted, freed_bytes, failed)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="BonyaCleaner — безопасный предпросмотр временных файлов."
    )
    parser.add_argument("--apply", action="store_true",
                        help="Запросить подтверждение и удалить найденные старые файлы.")
    parser.add_argument("--min-age-hours", type=int, default=DEFAULT_MIN_AGE_HOURS,
                        help="Минимальный возраст файла в часах (по умолчанию: 24).")
    args = parser.parse_args()
    if args.min_age_hours < 1:
        parser.error("--min-age-hours должен быть не меньше 1.")
    if os.name != "nt":
        print("[Bonya] Эта версия предназначена для Windows.")
        return 1

    os.system("title BonyaCleaner")
    print("[Bonya] Боня проверяет временные файлы. Мяу!")
    root = get_safe_temp_directory()
    if root is None:
        print("[Bonya] Безопасная папка LOCALAPPDATA/Temp не найдена.")
        print("[Bonya] Ничего не изменено.")
        return 1

    print(f"[Bonya] Разрешённая папка: {root}")
    result = scan_directory(root, args.min_age_hours)
    show_preview(result)
    if not args.apply:
        print("\n[Bonya] Режим предпросмотра. Файлы не удалялись.")
        print("[Bonya] Для очистки повторите запуск с параметром --apply.")
        return 0
    if not result.files:
        print("\n[Bonya] Подходящих файлов нет. Чистота!")
        return 0

    print("\nБудут удалены только перечисленные старые файлы из пользовательской Temp.")
    print("Перед продолжением убедитесь, что список вас устраивает.")
    if input('Для подтверждения введите CLEAN: ').strip() != "CLEAN":
        print("[Bonya] Отменено. Ничего не удалено.")
        return 0

    cleaned = clean_files(root, result.files)
    print("\n=== Результат ===")
    print(f"Удалено файлов: {cleaned.deleted}")
    print(f"Освобождено: {format_size(cleaned.freed_bytes)}")
    print(f"Не удалось удалить: {cleaned.failed}")
    print("[Bonya] Готово!")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n[Bonya] Операция отменена.")
        raise SystemExit(130)
