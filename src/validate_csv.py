from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import List, Tuple

EXPECTED_HEADERS = ["name", "age", "gender", "city", "question", "answer"]
VALID_GENDERS = {"М", "Ж"}


def is_empty_row(row: dict[str, str | None]) -> bool:
    return all((value is None) or (str(value).strip() == "") for value in row.values())


def validate_csv_file(csv_path: Path) -> Tuple[bool, List[str]]:
    errors: List[str] = []

    if not csv_path.exists():
        return False, [f"Файл не найден: {csv_path}"]

    try:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames is None:
                return False, ["CSV-файл пустой или не содержит заголовков."]

            normalized_headers = [h.strip() for h in reader.fieldnames]
            if normalized_headers != EXPECTED_HEADERS:
                errors.append(
                    "Неверные заголовки CSV. Ожидались: "
                    + ", ".join(EXPECTED_HEADERS)
                    + ". Получены: "
                    + ", ".join(normalized_headers)
                )
                return False, errors

            for row_number, row in enumerate(reader, start=2):
                if is_empty_row(row):
                    continue

                cleaned = {key: (value or "").strip() for key, value in row.items()}

                for field in EXPECTED_HEADERS:
                    if cleaned[field] == "":
                        errors.append(f"Строка {row_number}: поле {field} не должно быть пустым.")

                age_raw = cleaned["age"]
                try:
                    age_value = int(age_raw)
                    if age_value <= 0:
                        errors.append(f"Строка {row_number}: age должен быть > 0.")
                except ValueError:
                    errors.append(f"Строка {row_number}: age должен быть целым числом.")

                gender = cleaned["gender"]
                if gender not in VALID_GENDERS:
                    errors.append(
                        f"Строка {row_number}: gender должен быть только \"М\" или \"Ж\"."
                    )

    except UnicodeDecodeError:
        return False, ["Не удалось прочитать CSV в UTF-8. Проверьте кодировку файла."]
    except csv.Error as exc:
        return False, [f"Ошибка CSV-формата: {exc}"]

    return len(errors) == 0, errors


def main() -> int:
    if len(sys.argv) < 2:
        print("Использование: python src/validate_csv.py data/sample_data.csv")
        return 1

    csv_path = Path(sys.argv[1]).resolve()
    is_valid, errors = validate_csv_file(csv_path)

    if not is_valid:
        print("CSV не прошел проверку:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"CSV корректен: {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
