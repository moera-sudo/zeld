# SPDX-License-Identifier: AGPL-3.0-or-later
# Excel workbooks from the standard library: a titled sheet, a styled header, filters and totals.
import io
import re
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from xml.sax.saxutils import escape, quoteattr

XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class Format(StrEnum):
    """How the values of a column look. Numbers stay numbers, so they can be summed and edited."""

    TEXT = "text"
    WRAP = "wrap"
    MUTED = "muted"
    CODE = "code"
    INTEGER = "integer"
    MONEY = "money"
    ZEC = "zec"
    DATETIME = "datetime"
    DATE = "date"


class Tone(StrEnum):
    SUCCESS = "success"
    WARNING = "warning"
    DANGER = "danger"
    NEUTRAL = "neutral"


@dataclass(frozen=True)
class Badge:
    """A text cell painted by its meaning, e.g. a payout status."""

    text: str
    tone: Tone


@dataclass(frozen=True)
class Column:
    header: str
    width: float
    format: Format = Format.TEXT
    # The totals row sums this column, SUBTOTAL so a filter changes the sum
    total: bool = False


Value = str | int | Decimal | float | datetime | date | Badge | None


@dataclass
class Sheet:
    name: str
    title: str
    columns: Sequence[Column]
    rows: Sequence[Sequence[Value]]
    # Short lines under the title: filters, period, export time
    notes: Sequence[str] = field(default_factory=tuple)
    total_label: str = "Total"
    # Columns that stay in place when scrolling right, e.g. the employee name
    frozen_columns: int = 0


# **Important: colors of the Zeld interface, so the file looks like the product
INK = "FF1A1A1A"
MUTED_INK = "FF8A867E"
HEADER_FILL = "FF1E1E1E"
TOTAL_FILL = "FFF7F4EC"
BORDER = "FFE6E1D6"
TONES = {
    Tone.SUCCESS: ("FF3D8B57", "FFE9F4EC"),
    Tone.WARNING: ("FFB7791F", "FFFDF3DC"),
    Tone.DANGER: ("FFD9534F", "FFFBECEA"),
    Tone.NEUTRAL: ("FF5B6B7F", "FFECE7DC"),
}

# Custom number formats start at 164 in SpreadsheetML
NUMBER_FORMATS = {
    164: "#,##0.00",
    165: "0.00000000",
    166: "yyyy-mm-dd hh:mm",
    167: "yyyy-mm-dd",
}

FONTS = [
    f'<font><sz val="11"/><color rgb="{INK}"/><name val="Calibri"/></font>',
    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>',
    f'<font><b/><sz val="16"/><color rgb="{INK}"/><name val="Calibri"/></font>',
    f'<font><sz val="10"/><color rgb="{MUTED_INK}"/><name val="Calibri"/></font>',
    f'<font><b/><sz val="11"/><color rgb="{INK}"/><name val="Calibri"/></font>',
    f'<font><sz val="10"/><color rgb="{MUTED_INK}"/><name val="Consolas"/></font>',
    *(
        f'<font><b/><sz val="11"/><color rgb="{ink}"/><name val="Calibri"/></font>'
        for ink, _ in TONES.values()
    ),
]
FILLS = [
    '<fill><patternFill patternType="none"/></fill>',
    '<fill><patternFill patternType="gray125"/></fill>',
    f'<fill><patternFill patternType="solid"><fgColor rgb="{HEADER_FILL}"/></patternFill></fill>',
    f'<fill><patternFill patternType="solid"><fgColor rgb="{TOTAL_FILL}"/></patternFill></fill>',
    *(
        f'<fill><patternFill patternType="solid"><fgColor rgb="{fill}"/></patternFill></fill>'
        for _, fill in TONES.values()
    ),
]
BORDERS = [
    "<border><left/><right/><top/><bottom/><diagonal/></border>",
    f'<border><left/><right/><top/><bottom style="thin"><color rgb="{BORDER}"/></bottom>'
    "<diagonal/></border>",
    f'<border><left/><right/><top style="medium"><color rgb="{HEADER_FILL}"/></top><bottom/>'
    "<diagonal/></border>",
]

FONT_TONE = {tone: 6 + index for index, tone in enumerate(TONES)}
FILL_TONE = {tone: 4 + index for index, tone in enumerate(TONES)}

# name: (number format, font, fill, border, horizontal alignment, wrap)
STYLES: dict[str, tuple[int, int, int, int, str, bool]] = {
    "default": (0, 0, 0, 0, "general", False),
    "title": (0, 2, 0, 0, "left", False),
    "note": (0, 3, 0, 0, "left", False),
    "header": (0, 1, 2, 0, "left", True),
    "header_number": (0, 1, 2, 0, "right", True),
    Format.TEXT: (0, 0, 0, 1, "left", False),
    Format.WRAP: (0, 0, 0, 1, "left", True),
    Format.MUTED: (0, 3, 0, 1, "left", False),
    Format.CODE: (0, 5, 0, 1, "left", False),
    Format.INTEGER: (1, 0, 0, 1, "right", False),
    Format.MONEY: (164, 0, 0, 1, "right", False),
    Format.ZEC: (165, 0, 0, 1, "right", False),
    Format.DATETIME: (166, 0, 0, 1, "left", False),
    Format.DATE: (167, 0, 0, 1, "left", False),
    "total_label": (0, 4, 3, 2, "left", False),
    "total_blank": (0, 4, 3, 2, "left", False),
    "total_" + Format.MONEY: (164, 4, 3, 2, "right", False),
    "total_" + Format.ZEC: (165, 4, 3, 2, "right", False),
    "total_" + Format.INTEGER: (1, 4, 3, 2, "right", False),
    **{f"tone_{tone}": (0, FONT_TONE[tone], FILL_TONE[tone], 1, "center", False) for tone in Tone},
}
STYLE_INDEX = {name: index for index, name in enumerate(STYLES)}
NUMERIC_FORMATS = {Format.INTEGER, Format.MONEY, Format.ZEC}

# Characters XML 1.0 does not allow, they would break the file
ILLEGAL_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f￾￿]")
EXCEL_EPOCH = datetime(1899, 12, 30)
TITLE_ROW_HEIGHT = 26
HEADER_ROW_HEIGHT = 30


def build_workbook(sheets: Sequence[Sheet]) -> bytes:
    """Return the bytes of an .xlsx file. Same sheets give the same bytes."""
    names = [_sheet_name(sheet.name) for sheet in sheets]
    files = {
        "[Content_Types].xml": _content_types(len(sheets)),
        "_rels/.rels": _root_rels(),
        "xl/workbook.xml": _workbook(sheets, names),
        "xl/_rels/workbook.xml.rels": _workbook_rels(len(sheets)),
        "xl/styles.xml": _styles(),
    }
    for index, sheet in enumerate(sheets, start=1):
        files[f"xl/worksheets/sheet{index}.xml"] = _worksheet(sheet)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, content)
    return buffer.getvalue()


def column_letter(index: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    letters = ""
    index += 1
    while index:
        index, rest = divmod(index - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def _layout(sheet: Sheet) -> tuple[int, int, int]:
    """Row numbers of the header, the first data row and the last data row."""
    header_row = 2 + len(sheet.notes) + 1
    first = header_row + 1
    return header_row, first, first + len(sheet.rows) - 1


def _worksheet(sheet: Sheet) -> str:
    header_row, first, last = _layout(sheet)
    width = len(sheet.columns)
    rows = [_row(1, [_text_cell("A1", sheet.title, "title")], height=TITLE_ROW_HEIGHT)]
    for offset, note in enumerate(sheet.notes):
        number = 2 + offset
        rows.append(_row(number, [_text_cell(f"A{number}", note, "note")]))
    header_cells = [
        _text_cell(
            f"{column_letter(index)}{header_row}",
            column.header,
            "header_number" if column.format in NUMERIC_FORMATS else "header",
        )
        for index, column in enumerate(sheet.columns)
    ]
    rows.append(_row(header_row, header_cells, height=HEADER_ROW_HEIGHT))
    for offset, values in enumerate(sheet.rows):
        number = first + offset
        cells = [
            _cell(f"{column_letter(index)}{number}", value, column.format)
            for index, (column, value) in enumerate(zip(sheet.columns, values, strict=True))
        ]
        rows.append(_row(number, cells))
    if sheet.rows and any(column.total for column in sheet.columns):
        rows.append(_totals_row(sheet, last + 1, first, last))

    last_column = column_letter(width - 1)
    filter_ref = f"A{header_row}:{last_column}{max(last, header_row)}"
    frozen = sheet.frozen_columns
    pane_cell = f"{column_letter(frozen)}{header_row + 1}"
    split = f' xSplit="{frozen}"' if frozen else ""
    columns = "".join(
        f'<col min="{index}" max="{index}" width="{column.width}" customWidth="1"/>'
        for index, column in enumerate(sheet.columns, start=1)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
        f'<dimension ref="A1:{last_column}{max(last + 1, header_row)}"/>'
        '<sheetViews><sheetView workbookViewId="0" zoomScale="110">'
        f'<pane{split} ySplit="{header_row}" topLeftCell="{pane_cell}" '
        f'activePane="{"bottomRight" if frozen else "bottomLeft"}" state="frozen"/>'
        f'<selection pane="{"bottomRight" if frozen else "bottomLeft"}" '
        f'activeCell="{pane_cell}" sqref="{pane_cell}"/>'
        "</sheetView></sheetViews>"
        '<sheetFormatPr defaultRowHeight="20" customHeight="1"/>'
        f"<cols>{columns}</cols>"
        f"<sheetData>{''.join(rows)}</sheetData>"
        f'<autoFilter ref="{filter_ref}"/>'
        '<pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/>'
        '<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/>'
        "</worksheet>"
    )


def _totals_row(sheet: Sheet, number: int, first: int, last: int) -> str:
    cells = []
    for index, column in enumerate(sheet.columns):
        ref = f"{column_letter(index)}{number}"
        if column.total:
            letter = column_letter(index)
            cached = sum(
                (_number(row[index]) for row in sheet.rows if _number(row[index]) is not None),
                Decimal(0),
            )
            cells.append(
                f'<c r="{ref}" s="{STYLE_INDEX["total_" + column.format]}">'
                f"<f>SUBTOTAL(109,{letter}{first}:{letter}{last})</f>"
                f"<v>{_number_text(cached)}</v></c>"
            )
        elif index == 0:
            cells.append(_text_cell(ref, sheet.total_label, "total_label"))
        else:
            cells.append(f'<c r="{ref}" s="{STYLE_INDEX["total_blank"]}"/>')
    return _row(number, cells, height=HEADER_ROW_HEIGHT)


def _row(number: int, cells: list[str], *, height: int | None = None) -> str:
    size = f' ht="{height}" customHeight="1"' if height else ""
    return f'<row r="{number}"{size}>{"".join(cells)}</row>'


def _cell(ref: str, value: Value, column_format: Format) -> str:
    if value is None or value == "":
        return f'<c r="{ref}" s="{STYLE_INDEX[column_format]}"/>'
    if isinstance(value, Badge):
        return _text_cell(ref, value.text, f"tone_{value.tone}")
    if isinstance(value, datetime):
        style = STYLE_INDEX[Format.DATETIME]
        return f'<c r="{ref}" s="{style}"><v>{_serial(value)}</v></c>'
    if isinstance(value, date):
        style = STYLE_INDEX[Format.DATE]
        serial = _serial(datetime.combine(value, datetime.min.time()))
        return f'<c r="{ref}" s="{style}"><v>{serial}</v></c>'
    number = _number(value)
    if number is not None and column_format in NUMERIC_FORMATS:
        return f'<c r="{ref}" s="{STYLE_INDEX[column_format]}"><v>{_number_text(number)}</v></c>'
    return _text_cell(ref, str(value), column_format)


def _text_cell(ref: str, text: str, style: str) -> str:
    # **Important: an inline string is never run as a formula, so names like "=HYPERLINK()" are safe
    clean = escape(ILLEGAL_XML.sub("", text))
    return (
        f'<c r="{ref}" s="{STYLE_INDEX[style]}" t="inlineStr">'
        f'<is><t xml:space="preserve">{clean}</t></is></c>'
    )


def _number(value: Value) -> Decimal | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | Decimal):
        return Decimal(value)
    if isinstance(value, float):
        return Decimal(repr(value))
    return None


def _number_text(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


def _serial(value: datetime) -> str:
    """Days since the Excel epoch. The time is shown as it is given, without a timezone."""
    delta = value.replace(tzinfo=None) - EXCEL_EPOCH
    return format(Decimal(delta.days) + Decimal(delta.seconds) / Decimal(86400), ".10f")


def _sheet_name(name: str) -> str:
    return re.sub(r"[\[\]:*?/\\]", " ", name)[:31] or "Sheet"


def _content_types(count: int) -> str:
    sheets = "".join(
        f'<Override PartName="/xl/worksheets/sheet{index}.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        for index in range(1, count + 1)
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/'
        'vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        f"{sheets}</Types>"
    )


def _root_rels() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'
    )


def _workbook(sheets: Sequence[Sheet], names: list[str]) -> str:
    entries = "".join(
        f'<sheet name={quoteattr(name)} sheetId="{index}" r:id="rId{index}"/>'
        for index, name in enumerate(names, start=1)
    )
    filters = []
    for index, (sheet, name) in enumerate(zip(sheets, names, strict=True)):
        header_row, _, last = _layout(sheet)
        last_column = column_letter(len(sheet.columns) - 1)
        quoted = name.replace("'", "''")
        ref = f"'{quoted}'!$A${header_row}:${last_column}${max(last, header_row)}"
        filters.append(
            f'<definedName name="_xlnm._FilterDatabase" localSheetId="{index}" hidden="1">'
            f"{escape(ref)}</definedName>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f"<sheets>{entries}</sheets>"
        f"<definedNames>{''.join(filters)}</definedNames>"
        '<calcPr calcId="191029" fullCalcOnLoad="1"/>'
        "</workbook>"
    )


def _workbook_rels(count: int) -> str:
    sheets = "".join(
        f'<Relationship Id="rId{index}" Type="http://schemas.openxmlformats.org/officeDocument/'
        f'2006/relationships/worksheet" Target="worksheets/sheet{index}.xml"/>'
        for index in range(1, count + 1)
    )
    styles = (
        f'<Relationship Id="rId{count + 1}" Type="http://schemas.openxmlformats.org/'
        'officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{sheets}{styles}</Relationships>"
    )


def _styles() -> str:
    formats = "".join(
        f"<numFmt numFmtId={quoteattr(str(key))} formatCode={quoteattr(code)}/>"
        for key, code in NUMBER_FORMATS.items()
    )
    cells = "".join(
        f'<xf numFmtId="{number}" fontId="{font}" fillId="{fill}" borderId="{border}" xfId="0"'
        f'{' applyNumberFormat="1"' if number else ""} applyFont="1" applyFill="1" '
        f'applyBorder="1" applyAlignment="1"><alignment horizontal="{align}" vertical="center"'
        f"{' wrapText="1"' if wrap else ''}/></xf>"
        for number, font, fill, border, align, wrap in STYLES.values()
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<numFmts count="{len(NUMBER_FORMATS)}">{formats}</numFmts>'
        f'<fonts count="{len(FONTS)}">{"".join(FONTS)}</fonts>'
        f'<fills count="{len(FILLS)}">{"".join(FILLS)}</fills>'
        f'<borders count="{len(BORDERS)}">{"".join(BORDERS)}</borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
        "</cellStyleXfs>"
        f'<cellXfs count="{len(STYLES)}">{cells}</cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        "</styleSheet>"
    )
