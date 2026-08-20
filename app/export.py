"""The two file formats the artboard defines: an RTL Excel worksheet and a SQL
backup. Both are ports of the reference implementation, kept byte-compatible in
shape so the exports look the same as the design intended."""
from __future__ import annotations

from .models import Task, format_date, label_of

HEADERS = ["מזהה", "תיאור", "סטטוס", "הערות", "תאריך פתיחה", "תאריך סגירה"]


def _xml_escape(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _rows_of(tasks: list[Task]) -> list[list[str]]:
    return [
        [
            str(t.id),
            t.description or "",
            label_of(t.status),
            t.notes or "",
            format_date(t.created_at),
            format_date(t.closed_at) if t.closed_at else "",
        ]
        for t in tasks
    ]


def _borders(color: str) -> str:
    return (
        "<Borders>"
        + "".join(
            f'<Border ss:Position="{side}" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="{color}"/>'
            for side in ("Top", "Bottom", "Left", "Right")
        )
        + "</Borders>"
    )


def excel_xml(tasks: list[Task]) -> str:
    """SpreadsheetML 2003 — opens in Excel as a right-to-left sheet with a frozen
    header and column widths sized to the longest value, so nothing is clipped."""
    body = _rows_of(tasks)

    widths = []
    for index, header in enumerate(HEADERS):
        longest = max([len(row[index]) for row in body] + [len(header)])
        widths.append(min(max(longest * 7.2 + 22, 58), 420))

    def cell(value: str, style: str) -> str:
        return f'<Cell ss:StyleID="{style}"><Data ss:Type="String">{_xml_escape(value)}</Data></Cell>'

    rows_xml = "".join(
        '<Row ss:Height="20">'
        + "".join(cell(value, "sAlt" if index % 2 else "sBody") for value in row)
        + "</Row>"
        for index, row in enumerate(body)
    )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<?mso-application progid="Excel.Sheet"?>\n'
        '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet" '
        'xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">'
        "<Styles>"
        '<Style ss:ID="sHead"><Font ss:FontName="Arial" ss:Size="11" ss:Bold="1" ss:Color="#FFFFFF"/>'
        '<Interior ss:Color="#0088B0" ss:Pattern="Solid"/>'
        '<Alignment ss:Horizontal="Right" ss:Vertical="Center"/>' + _borders("#0088B0") + "</Style>"
        '<Style ss:ID="sBody"><Font ss:FontName="Arial" ss:Size="11" ss:Color="#201E1D"/>'
        '<Alignment ss:Horizontal="Right" ss:Vertical="Top"/>' + _borders("#C9C6C6") + "</Style>"
        '<Style ss:ID="sAlt"><Font ss:FontName="Arial" ss:Size="11" ss:Color="#201E1D"/>'
        '<Interior ss:Color="#F2F1F1" ss:Pattern="Solid"/>'
        '<Alignment ss:Horizontal="Right" ss:Vertical="Top"/>' + _borders("#C9C6C6") + "</Style>"
        "</Styles>"
        '<Worksheet ss:Name="משימות"><Table>'
        + "".join(f'<Column ss:AutoFitWidth="0" ss:Width="{w:.0f}"/>' for w in widths)
        + '<Row ss:Height="24">'
        + "".join(cell(header, "sHead") for header in HEADERS)
        + "</Row>"
        + rows_xml
        + "</Table><WorksheetOptions xmlns=\"urn:schemas-microsoft-com:office:excel\">"
        "<DisplayRightToLeft/><FreezePanes/><FrozenNoSplit/><SplitHorizontal>1</SplitHorizontal>"
        "<TopRowBottomPane>1</TopRowBottomPane><ActivePane>2</ActivePane>"
        "</WorksheetOptions></Worksheet></Workbook>"
    )


def sql_dump(tasks: list[Task], access_code: str) -> str:
    def quote(value: object) -> str:
        if value is None or value == "":
            return "NULL"
        return "'" + str(value).replace("'", "''") + "'"

    lines = [
        "-- גיבוי מסד הנתונים — ניהול משימות אישיות",
        "BEGIN TRANSACTION;",
        "DELETE FROM tasks;",
        "DELETE FROM settings;",
        f"INSERT INTO settings (key, value) VALUES ('access_code', {quote(access_code)});",
    ]
    for t in tasks:
        lines.append(
            "INSERT INTO tasks (id, description, notes, status, created_at, closed_at) VALUES ("
            f"{t.id}, {quote(t.description)}, {quote(t.notes)}, {quote(t.status)}, "
            f"{quote(t.created_at)}, {quote(t.closed_at)});"
        )
    lines.append("COMMIT;")
    return "\n".join(lines)
