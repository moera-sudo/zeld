# SPDX-License-Identifier: AGPL-3.0-or-later
# Reads the workbooks Zeld writes, so tests check cells, formulas and styles without a library.
import io
import re
import zipfile
from dataclasses import dataclass
from xml.etree import ElementTree

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


@dataclass(frozen=True)
class Cell:
    value: str
    # inlineStr for text, empty for numbers
    kind: str
    formula: str | None
    style: int


def read_cells(data: bytes, sheet: int = 1) -> dict[str, Cell]:
    archive = zipfile.ZipFile(io.BytesIO(data))
    # Only parses files the app under test just wrote
    root = ElementTree.fromstring(archive.read(f"xl/worksheets/sheet{sheet}.xml"))  # noqa: S314
    cells = {}
    for cell in root.iterfind(".//m:c", NS):
        text = cell.find("m:is/m:t", NS)
        number = cell.find("m:v", NS)
        formula = cell.find("m:f", NS)
        value = text.text if text is not None else number.text if number is not None else ""
        cells[cell.get("r", "")] = Cell(
            value=value or "",
            kind=cell.get("t", ""),
            formula=formula.text if formula is not None else None,
            style=int(cell.get("s", "0")),
        )
    return cells


def read_table(data: bytes, first_header: str) -> list[dict[str, Cell]]:
    """Rows under the header row whose first cell starts with first_header, totals excluded."""
    cells = read_cells(data)
    rows: dict[int, dict[str, Cell]] = {}
    for ref, cell in cells.items():
        match = re.fullmatch(r"([A-Z]+)(\d+)", ref)
        assert match
        rows.setdefault(int(match[2]), {})[match[1]] = cell
    header_row = next(
        n
        for n, row in sorted(rows.items())
        if row.get("A", Cell("", "", None, 0)).value.startswith(first_header)
    )
    headers = {letter: cell.value for letter, cell in rows[header_row].items()}
    table = []
    for number in sorted(n for n in rows if n > header_row):
        row = rows[number]
        if any(cell.formula for cell in row.values()):
            break
        table.append({headers[letter]: cell for letter, cell in row.items()})
    return table
