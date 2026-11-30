
"""Автономный модуль импорта XLSX для AgroTrendix.

ФТ-20: загрузка XLSX-файла с ценовыми данными.
ФТ-21: проверка структуры и типов данных.
UC-01: «Импорт данных о ценах».
SD-01: основной поток, A1 (не XLSX), A2 (неверная структура/типы).

Реализация использует только стандартную библиотеку Python 3.12.
Поддерживаемая структура входного листа — широкая месячная таблица Росстата,
как в предоставленном пользователем файле data.xls после пересохранения в XLSX:
строка региона, строка продукции, затем столбцы с отдельными месяцами и
накопительными периодами. Накопительные столбцы не импортируются.
"""

from __future__ import annotations

import argparse
import json
import math
import posixpath
import re
import sys
import uuid
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree


REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

MONTHS = {
    "январь": 1,
    "февраль": 2,
    "март": 3,
    "апрель": 4,
    "май": 5,
    "июнь": 6,
    "июль": 7,
    "август": 8,
    "сентябрь": 9,
    "октябрь": 10,
    "ноябрь": 11,
    "декабрь": 12,
}


class ImportErrorBase(Exception):
    """Базовая ошибка импорта."""


class InvalidFormatError(ImportErrorBase):
    """Альтернативный поток A1: файл не является XLSX."""


class InvalidDataError(ImportErrorBase):
    """Альтернативный поток A2: структура или типы данных неверны."""


@dataclass(frozen=True)
class Cell:
    value: object | None
    kind: str


@dataclass(frozen=True)
class PriceRecord:
    """Одна месячная запись о цене из исходной широкой таблицы."""

    source_row: int
    region_name: str
    product_name: str
    period: str
    price_rub: float
    price_unit: str


@dataclass
class ImportResult:
    batch_id: str
    filename: str
    imported_at: str
    status: str
    rows_processed: int
    records_count: int
    skipped_empty_or_zero_values: int
    error_count: int
    errors: list[str]
    records: list[dict[str, object]]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class XlsxImportService:
    """Читает поддерживаемую XLSX-таблицу и формирует пакет записей."""

    def import_file(self, file_path: str | Path) -> ImportResult:
        path = Path(file_path)
        batch_id = uuid.uuid4().hex[:12]
        imported_at = datetime.now().isoformat(timespec="seconds")

        try:
            rows, sheet_name = self._read_first_sheet(path)
            result = self._process_rows(
                rows=rows,
                filename=path.name,
                sheet_name=sheet_name,
                batch_id=batch_id,
                imported_at=imported_at,
            )
        except ImportErrorBase as error:
            result = ImportResult(
                batch_id=batch_id,
                filename=path.name,
                imported_at=imported_at,
                status="rejected",
                rows_processed=0,
                records_count=0,
                skipped_empty_or_zero_values=0,
                error_count=1,
                errors=[str(error)],
                records=[],
            )
        except OSError as error:
            result = ImportResult(
                batch_id=batch_id,
                filename=path.name,
                imported_at=imported_at,
                status="rejected",
                rows_processed=0,
                records_count=0,
                skipped_empty_or_zero_values=0,
                error_count=1,
                errors=[f"Не удалось прочитать файл: {error}"],
                records=[],
            )

        self._write_result_files(result)
        return result

    def _read_first_sheet(self, path: Path) -> tuple[dict[int, dict[int, Cell]], str]:
        if path.suffix.lower() != ".xlsx":
            raise InvalidFormatError(
                "A1: Недопустимый формат файла. Допускаются только файлы XLSX. "
                "Файл XLS нужно открыть в Excel и пересохранить как XLSX."
            )
        if not path.exists() or not path.is_file():
            raise InvalidFormatError(f"A1: Файл не найден: {path}")
        if not zipfile.is_zipfile(path):
            raise InvalidFormatError(
                "A1: Файл с расширением XLSX не является корректной книгой Excel."
            )

        try:
            with zipfile.ZipFile(path, "r") as archive:
                names = set(archive.namelist())
                required = {
                    "[Content_Types].xml",
                    "xl/workbook.xml",
                    "xl/_rels/workbook.xml.rels",
                }
                missing = sorted(required - names)
                if missing:
                    raise InvalidDataError(
                        "A2: В XLSX отсутствуют обязательные компоненты: "
                        + ", ".join(missing)
                    )

                workbook_root = self._xml(archive, "xl/workbook.xml")
                rels_root = self._xml(archive, "xl/_rels/workbook.xml.rels")
                shared_strings = self._shared_strings(archive, names)
                sheet_path, sheet_name = self._first_sheet(workbook_root, rels_root)
                if sheet_path not in names:
                    raise InvalidDataError("A2: Не найден XML-файл первого листа книги.")
                sheet_root = self._xml(archive, sheet_path)
                rows = self._sheet_rows(sheet_root, shared_strings)
                return rows, sheet_name
        except zipfile.BadZipFile as error:
            raise InvalidFormatError("A1: XLSX-файл повреждён.") from error

    @staticmethod
    def _local_name(tag: str) -> str:
        return tag.rsplit("}", 1)[-1]

    def _xml(self, archive: zipfile.ZipFile, member: str) -> ElementTree.Element:
        try:
            raw = archive.read(member)
        except KeyError as error:
            raise InvalidDataError(f"A2: Отсутствует компонент книги {member}.") from error
        upper = raw.upper()
        if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
            raise InvalidDataError(f"A2: Недопустимая XML-конструкция в {member}.")
        try:
            return ElementTree.fromstring(raw)
        except ElementTree.ParseError as error:
            raise InvalidDataError(f"A2: Не удалось прочитать структуру {member}.") from error

    def _shared_strings(self, archive: zipfile.ZipFile, names: set[str]) -> list[str]:
        member = "xl/sharedStrings.xml"
        if member not in names:
            return []
        root = self._xml(archive, member)
        result: list[str] = []
        for item in root.iter():
            if self._local_name(item.tag) == "si":
                text = "".join(
                    node.text or ""
                    for node in item.iter()
                    if self._local_name(node.tag) == "t"
                )
                result.append(text)
        return result

    def _first_sheet(
        self,
        workbook_root: ElementTree.Element,
        rels_root: ElementTree.Element,
    ) -> tuple[str, str]:
        sheet = next(
            (node for node in workbook_root.iter() if self._local_name(node.tag) == "sheet"),
            None,
        )
        if sheet is None:
            raise InvalidDataError("A2: В книге отсутствуют листы.")
        sheet_name = sheet.attrib.get("name", "Лист1")
        rel_id = sheet.attrib.get(f"{{{REL_NS}}}id")
        if not rel_id:
            raise InvalidDataError("A2: У первого листа отсутствует связь с XML-файлом.")

        target = None
        for rel in rels_root.iter():
            if (
                self._local_name(rel.tag) == "Relationship"
                and rel.attrib.get("Id") == rel_id
            ):
                target = rel.attrib.get("Target")
                break
        if not target:
            raise InvalidDataError("A2: Не удалось определить XML-файл первого листа.")

        if target.startswith("/"):
            member = posixpath.normpath(target.lstrip("/"))
        elif target.startswith("xl/"):
            member = posixpath.normpath(target)
        else:
            member = posixpath.normpath(posixpath.join("xl", target))
        if not member.startswith("xl/") or ".." in PurePosixPath(member).parts:
            raise InvalidDataError("A2: Некорректная ссылка на первый лист.")
        return member, sheet_name

    def _sheet_rows(
        self,
        sheet_root: ElementTree.Element,
        shared_strings: list[str],
    ) -> dict[int, dict[int, Cell]]:
        sheet_data = next(
            (node for node in sheet_root.iter() if self._local_name(node.tag) == "sheetData"),
            None,
        )
        if sheet_data is None:
            raise InvalidDataError("A2: На первом листе отсутствует таблица данных.")

        rows: dict[int, dict[int, Cell]] = {}
        for row_element in sheet_data:
            if self._local_name(row_element.tag) != "row":
                continue
            try:
                row_number = int(row_element.attrib.get("r", "0"))
            except ValueError as error:
                raise InvalidDataError("A2: Некорректный номер строки.") from error
            if row_number < 1:
                raise InvalidDataError("A2: Некорректный номер строки.")

            cells: dict[int, Cell] = {}
            for cell_element in row_element:
                if self._local_name(cell_element.tag) != "c":
                    continue
                reference = cell_element.attrib.get("r", "")
                column = self._column_index(reference)
                if column in cells:
                    raise InvalidDataError(
                        f"A2: Повторяется ячейка {reference} в строке {row_number}."
                    )
                cells[column] = self._decode_cell(cell_element, shared_strings)
            rows[row_number] = cells
        if not rows:
            raise InvalidDataError("A2: Первый лист пуст.")
        return rows

    @staticmethod
    def _column_index(cell_reference: str) -> int:
        letters = "".join(char for char in cell_reference if char.isalpha()).upper()
        if not letters:
            raise InvalidDataError(f"A2: Некорректный адрес ячейки {cell_reference!r}.")
        value = 0
        for char in letters:
            value = value * 26 + ord(char) - ord("A") + 1
        return value - 1

    def _decode_cell(
        self,
        cell_element: ElementTree.Element,
        shared_strings: list[str],
    ) -> Cell:
        cell_type = cell_element.attrib.get("t", "n")
        value_node = next(
            (node for node in cell_element if self._local_name(node.tag) == "v"),
            None,
        )

        if cell_type == "inlineStr":
            inline = next(
                (node for node in cell_element if self._local_name(node.tag) == "is"),
                None,
            )
            text = "" if inline is None else "".join(
                node.text or ""
                for node in inline.iter()
                if self._local_name(node.tag) == "t"
            )
            return Cell(text, "text")

        if value_node is None or value_node.text is None:
            return Cell(None, "blank")
        raw = value_node.text

        if cell_type == "s":
            try:
                return Cell(shared_strings[int(raw)], "text")
            except (ValueError, IndexError) as error:
                raise InvalidDataError("A2: Некорректная ссылка на общую строку XLSX.") from error
        if cell_type in ("str", "d"):
            return Cell(raw, "text")
        if cell_type == "b":
            return Cell(raw == "1", "boolean")
        if cell_type == "e":
            return Cell(raw, "error")
        try:
            number = float(raw)
        except ValueError:
            return Cell(raw, "text")
        if number.is_integer():
            return Cell(int(number), "number")
        return Cell(number, "number")

    def _process_rows(
        self,
        rows: dict[int, dict[int, Cell]],
        filename: str,
        sheet_name: str,
        batch_id: str,
        imported_at: str,
    ) -> ImportResult:
        month_header_row, month_columns = self._find_month_header(rows)
        month_years = self._resolve_years(rows, month_header_row, month_columns)
        records: list[PriceRecord] = []
        errors: list[str] = []
        skipped = 0
        data_rows = 0

        for row_number in sorted(number for number in rows if number > month_header_row):
            cells = rows[row_number]
            region_cell = cells.get(0, Cell(None, "blank"))
            product_cell = cells.get(1, Cell(None, "blank"))
            region = self._required_text(region_cell, row_number, "Регион", errors)
            product = self._required_text(product_cell, row_number, "Наименование продукции", errors)

            if region is None and product is None and not any(
                cells.get(column, Cell(None, "blank")).value not in (None, "")
                for column, _, _ in month_columns
            ):
                continue
            if region is None or product is None:
                continue

            data_rows += 1
            for column, month_number, month_name in month_columns:
                cell = cells.get(column, Cell(None, "blank"))
                if cell.value in (None, ""):
                    skipped += 1
                    continue
                if cell.kind != "number":
                    errors.append(
                        f"A2: Строка {row_number}, {month_name}: "
                        "значение цены должно быть числом."
                    )
                    continue

                price = float(cell.value)
                if not math.isfinite(price):
                    errors.append(
                        f"Строка {row_number}, {month_name}: цена должна быть конечным числом."
                    )
                    continue
                if price < 0:
                    errors.append(
                        f"Строка {row_number}, {month_name}: отрицательная цена недопустима."
                    )
                    continue
                if price == 0:
                    skipped += 1
                    continue

                year = month_years[column]
                records.append(
                    PriceRecord(
                        source_row=row_number,
                        region_name=region,
                        product_name=product,
                        period=f"{year:04d}-{month_number:02d}",
                        price_rub=price,
                        price_unit=self._unit_for_product(product),
                    )
                )

        if data_rows == 0:
            errors.append(
                "A2: После строки месяцев не найдены строки с регионом и наименованием продукции."
            )
        if not records and not errors:
            errors.append("A2: В таблице нет положительных числовых значений цен для импорта.")

        if errors:
            return ImportResult(
                batch_id=batch_id,
                filename=filename,
                imported_at=imported_at,
                status="rejected",
                rows_processed=data_rows,
                records_count=0,
                skipped_empty_or_zero_values=skipped,
                error_count=len(errors),
                errors=errors,
                records=[],
            )

        return ImportResult(
            batch_id=batch_id,
            filename=filename,
            imported_at=imported_at,
            status="success",
            rows_processed=data_rows,
            records_count=len(records),
            skipped_empty_or_zero_values=skipped,
            error_count=0,
            errors=[],
            records=[asdict(record) for record in records],
        )

    def _find_month_header(
        self,
        rows: dict[int, dict[int, Cell]],
    ) -> tuple[int, list[tuple[int, int, str]]]:
        candidates: list[tuple[int, list[tuple[int, int, str]]]] = []
        for row_number, cells in rows.items():
            months: list[tuple[int, int, str]] = []
            for column, cell in cells.items():
                if cell.kind != "text" or not isinstance(cell.value, str):
                    continue
                month_name = cell.value.strip().casefold()
                if month_name in MONTHS:
                    months.append((column, MONTHS[month_name], month_name))
            if len(months) >= 4:
                candidates.append((row_number, months))
        if not candidates:
            raise InvalidDataError(
                "A2: Не найдена строка заголовков с названиями месяцев "
                "(январь, февраль, март и т. д.)."
            )
        candidates.sort(key=lambda item: (-len(item[1]), item[0]))
        return candidates[0]

    def _resolve_years(
        self,
        rows: dict[int, dict[int, Cell]],
        header_row: int,
        month_columns: list[tuple[int, int, str]],
    ) -> dict[int, int]:
        year_cells: list[tuple[int, int, int]] = []
        title_years: list[int] = []
        for row_number, cells in rows.items():
            if row_number >= header_row:
                continue
            for column, cell in cells.items():
                year = self._as_year(cell.value)
                if year is not None:
                    year_cells.append((column, row_number, year))
                elif isinstance(cell.value, str):
                    title_years.extend(
                        int(match) for match in re.findall(r"\b(?:19|20)\d{2}\b", cell.value)
                    )

        resolved: dict[int, int] = {}
        for column, _, _ in month_columns:
            candidates = [item for item in year_cells if item[0] <= column]
            if candidates:
                nearest = max(candidates, key=lambda item: (item[0], item[1]))
                resolved[column] = nearest[2]
            elif title_years:
                resolved[column] = title_years[-1]
            else:
                raise InvalidDataError(
                    "A2: Не удалось определить год для месячных значений цен."
                )
        return resolved

    @staticmethod
    def _as_year(value: object | None) -> int | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)) and float(value).is_integer():
            year = int(value)
            return year if 1900 <= year <= 2100 else None
        if isinstance(value, str) and re.fullmatch(r"\s*(?:19|20)\d{2}\s*", value):
            return int(value.strip())
        return None

    @staticmethod
    def _required_text(
        cell: Cell,
        row_number: int,
        field_name: str,
        errors: list[str],
    ) -> str | None:
        if cell.value in (None, ""):
            errors.append(f"Строка {row_number}: отсутствует обязательное поле «{field_name}».")
            return None
        if cell.kind != "text" or not isinstance(cell.value, str):
            errors.append(f"Строка {row_number}: поле «{field_name}» должно быть текстом.")
            return None
        value = cell.value.strip()
        if not value:
            errors.append(f"Строка {row_number}: поле «{field_name}» не должно быть пустым.")
            return None
        return value

    @staticmethod
    def _unit_for_product(product_name: str) -> str:
        name = product_name.casefold()
        if "яйц" in name:
            return "руб./тыс. шт."
        if "шкурк" in name:
            return "руб./шт."
        return "руб./т"

    def _write_result_files(self, result: ImportResult) -> None:
        output_dir = Path(__file__).resolve().parent / "data"
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            (output_dir / "last_import.json").write_text(
                json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            with (output_dir / "import_audit.jsonl").open("a", encoding="utf-8") as file:
                audit_entry = result.to_dict().copy()
                audit_entry["records"] = []
                file.write(json.dumps(audit_entry, ensure_ascii=False) + "\n")
        except OSError as error:
            result.status = "rejected"
            result.error_count += 1
            result.errors.append(f"Не удалось записать результат или журнал импорта: {error}")
            result.records_count = 0
            result.records = []


def print_result(result: ImportResult) -> None:
    print("=" * 68)
    print("AgroTrendix — модуль импорта XLSX (ФТ-20 / ФТ-21)")
    print(f"Файл: {result.filename}")
    print(f"Статус: {'УСПЕШНО' if result.status == 'success' else 'ОТКЛОНЕНО'}")
    print(f"Строк продукции обработано: {result.rows_processed}")
    print(f"Записей о месячных ценах сформировано: {result.records_count}")
    print(f"Пустых/нулевых значений пропущено: {result.skipped_empty_or_zero_values}")
    print(f"Ошибок: {result.error_count}")
    if result.errors:
        print("Причины отказа:")
        for error in result.errors:
            print(f"  - {error}")
    elif result.records:
        print("Примеры импортированных записей:")
        for record in result.records[:5]:
            print(
                f"  {record['period']} | {record['region_name']} | "
                f"{record['product_name']}: {record['price_rub']} {record['price_unit']}"
            )
        if len(result.records) > 5:
            print(f"  ... ещё записей: {len(result.records) - 5}")
    print("Полный результат: modules/xlsx-import/data/last_import.json")
    print("Журнал попыток: modules/xlsx-import/data/import_audit.jsonl")
    print("=" * 68)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Импорт и проверка месячной XLSX-таблицы цен Росстата/ЕМИСС."
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Путь к XLSX-файлу. Если не указан, программа запросит его в консоли.",
    )
    args = parser.parse_args()

    file_value = args.file
    if not file_value:
        file_value = input("Введите путь к XLSX-файлу: ").strip().strip('"')
    if not file_value:
        print("Файл не выбран. Завершение работы.")
        return 1

    service = XlsxImportService()
    result = service.import_file(file_value)
    print_result(result)
    return 0 if result.status == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
