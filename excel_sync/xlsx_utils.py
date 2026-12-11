"""Pure-Python OpenXML (.xlsx) reader and writer (no external dependencies)."""

import io
import re
import zipfile
from datetime import date, datetime, timedelta
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

EXCEL_EPOCH = date(1899, 12, 30)
BUILTIN_DATE_NUMFMT_IDS = set(range(14, 23)) | {45, 46, 47}
COL_REF_RE = re.compile(r'^([A-Z]+)(\d+)$')


def _col_letters_to_index(letters: str) -> int:
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord('A') + 1)
    return idx - 1


def _index_to_col_letters(idx: int) -> str:
    letters = []
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        letters.append(chr(65 + rem))
    return ''.join(reversed(letters))


def excel_serial_to_date(serial: float) -> date | None:
    """Convert an Excel serial number into a Python date."""
    try:
        days = int(float(serial))
        if days <= 0 or days > 100000:
            return None
        return EXCEL_EPOCH + timedelta(days=days)
    except (ValueError, TypeError, OverflowError):
        return None


def _is_date_format_code(fmt_code: str) -> bool:
    cleaned = re.sub(r'\[[^\]]*\]|"[^"]*"', '', fmt_code).lower()
    return any(tok in cleaned for tok in ('y', 'd')) and ('$' not in cleaned and '%' not in cleaned)


def _extract_date_style_indices(zf: zipfile.ZipFile) -> set[int]:
    date_styles = set()
    if 'xl/styles.xml' not in zf.namelist():
        return date_styles

    root = ET.fromstring(zf.read('xl/styles.xml'))
    ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}

    custom_date_numfmts = set()
    for nf in root.findall('.//s:numFmts/s:numFmt', ns):
        nf_id = nf.attrib.get('numFmtId')
        fmt_code = nf.attrib.get('formatCode', '')
        if nf_id and nf_id.isdigit() and _is_date_format_code(fmt_code):
            custom_date_numfmts.add(int(nf_id))

    cell_xfs = root.find('.//s:cellXfs', ns)
    if cell_xfs is not None:
        for idx, xf in enumerate(cell_xfs.findall('s:xf', ns)):
            nf_id = xf.attrib.get('numFmtId', '')
            if nf_id.isdigit():
                nf_int = int(nf_id)
                if nf_int in BUILTIN_DATE_NUMFMT_IDS or nf_int in custom_date_numfmts:
                    date_styles.add(idx)
    return date_styles


def _extract_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if 'xl/sharedStrings.xml' not in zf.namelist():
        return []
    root = ET.fromstring(zf.read('xl/sharedStrings.xml'))
    ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    strings = []
    for si in root.findall('s:si', ns):
        parts = [t.text or '' for t in si.findall('.//s:t', ns)]
        strings.append(''.join(parts))
    return strings


def _find_first_sheet_path(zf: zipfile.ZipFile) -> str:
    names = set(zf.namelist())
    if 'xl/workbook.xml' in names and 'xl/_rels/workbook.xml.rels' in names:
        wb_root = ET.fromstring(zf.read('xl/workbook.xml'))
        rels_root = ET.fromstring(zf.read('xl/_rels/workbook.xml.rels'))
        ns_wb = {
            's': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
            'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
        }
        first_sheet = wb_root.find('.//s:sheets/s:sheet', ns_wb)
        if first_sheet is not None:
            rid = first_sheet.attrib.get(
                '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
            )
            for rel in rels_root:
                if rel.attrib.get('Id') == rid:
                    target = rel.attrib.get('Target', '').lstrip('/')
                    if not target.startswith('xl/'):
                        target = f'xl/{target}'
                    if target in names:
                        return target

    for candidate in sorted(names):
        if candidate.startswith('xl/worksheets/sheet') and candidate.endswith('.xml'):
            return candidate
    raise ValueError('No worksheet found inside the .xlsx archive.')


def read_xlsx_rows(file_bytes: bytes) -> list[list]:
    """Read the first sheet of an .xlsx file into a list of row lists."""
    with zipfile.ZipFile(io.BytesIO(file_bytes), 'r') as zf:
        shared_strings = _extract_shared_strings(zf)
        date_styles = _extract_date_style_indices(zf)
        sheet_path = _find_first_sheet_path(zf)
        sheet_root = ET.fromstring(zf.read(sheet_path))

    ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    rows_out = []

    for row_el in sheet_root.findall('.//s:sheetData/s:row', ns):
        row_cells: dict[int, object] = {}
        max_col = -1

        for cell_el in row_el.findall('s:c', ns):
            ref = cell_el.attrib.get('r', '')
            match = COL_REF_RE.match(ref)
            col_idx = _col_letters_to_index(match.group(1)) if match else (max_col + 1)
            max_col = max(max_col, col_idx)

            cell_type = cell_el.attrib.get('t', '')
            style_attr = cell_el.attrib.get('s', '')
            style_idx = int(style_attr) if style_attr.isdigit() else None

            if cell_type == 'inlineStr':
                parts = [t.text or '' for t in cell_el.findall('.//s:t', ns)]
                val = ''.join(parts)
            else:
                v_el = cell_el.find('s:v', ns)
                raw = v_el.text if v_el is not None else ''
                if raw is None or raw == '':
                    val = ''
                elif cell_type == 's':
                    idx = int(raw)
                    val = shared_strings[idx] if 0 <= idx < len(shared_strings) else ''
                elif cell_type == 'b':
                    val = raw == '1'
                elif cell_type in ('str', 'e'):
                    val = raw
                else:
                    if style_idx is not None and style_idx in date_styles:
                        parsed_dt = excel_serial_to_date(raw)
                        val = parsed_dt if parsed_dt is not None else raw
                    else:
                        val = raw

            row_cells[col_idx] = val

        if max_col >= 0:
            row_list = [row_cells.get(i, '') for i in range(max_col + 1)]
            if any(str(c).strip() != '' for c in row_list if c is not None):
                rows_out.append(row_list)

    return rows_out


def _xml_cell(col_idx: int, row_num: int, value, style_id: int = 0) -> str:
    ref = f'{_index_to_col_letters(col_idx)}{row_num}'
    if value is None or value == '':
        return f'<c r="{ref}" s="{style_id}"/>'
    if isinstance(value, (datetime, date)):
        text = value.strftime('%Y-%m-%d')
        return f'<c r="{ref}" t="inlineStr" s="{style_id}"><is><t>{escape(text)}</t></is></c>'
    if isinstance(value, bool):
        return f'<c r="{ref}" t="b" s="{style_id}"><v>{1 if value else 0}</v></c>'
    if isinstance(value, (int, float)):
        return f'<c r="{ref}" s="{style_id}"><v>{value}</v></c>'
    text = escape(str(value))
    return f'<c r="{ref}" t="inlineStr" s="{style_id}"><is><t xml:space="preserve">{text}</t></is></c>'


def _build_worksheet_xml(headers: list[str], rows: list[list], freeze_header: bool = True) -> str:
    col_widths = [len(str(h)) + 4 for h in headers]
    for row in rows[:200]:
        for idx, val in enumerate(row):
            if idx < len(col_widths) and val is not None:
                col_widths[idx] = min(48, max(col_widths[idx], len(str(val)) + 3))

    cols_xml = ''.join(
        f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>'
        for i, w in enumerate(col_widths)
    )

    sheet_rows = []
    header_cells = ''.join(_xml_cell(i, 1, h, style_id=1) for i, h in enumerate(headers))
    sheet_rows.append(f'<row r="1" ht="24" customHeight="1">{header_cells}</row>')

    for r_idx, row in enumerate(rows, start=2):
        style_id = 2 if r_idx % 2 == 0 else 0
        cells = ''.join(_xml_cell(c_idx, r_idx, val, style_id=style_id) for c_idx, val in enumerate(row))
        sheet_rows.append(f'<row r="{r_idx}">{cells}</row>')

    pane_xml = (
        '<sheetViews><sheetView workbookViewId="0">'
        '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
        '</sheetView></sheetViews>'
        if freeze_header
        else '<sheetViews><sheetView workbookViewId="0"/></sheetViews>'
    )

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'{pane_xml}'
        f'<cols>{cols_xml}</cols>'
        f'<sheetData>{"".join(sheet_rows)}</sheetData>'
        '</worksheet>'
    )


def build_xlsx_workbook(sheets: list[tuple[str, list[str], list[list]]]) -> bytes:
    """Create a styled multi-sheet .xlsx workbook in memory."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        override_parts = [
            f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(len(sheets))
        ]
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            f'{"".join(override_parts)}'
            '</Types>'
        )
        zf.writestr('[Content_Types].xml', content_types)

        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/>'
            '</Relationships>'
        )
        zf.writestr('_rels/.rels', root_rels)

        sheet_entries = []
        wb_rels_entries = []
        for idx, (sheet_name, headers, rows) in enumerate(sheets, start=1):
            safe_name = escape(sheet_name[:31])
            sheet_entries.append(f'<sheet name="{safe_name}" sheetId="{idx}" r:id="rId{idx}"/>')
            wb_rels_entries.append(
                f'<Relationship Id="rId{idx}" '
                'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                f'Target="worksheets/sheet{idx}.xml"/>'
            )
            zf.writestr(f'xl/worksheets/sheet{idx}.xml', _build_worksheet_xml(headers, rows))

        styles_rel_id = len(sheets) + 1
        wb_rels_entries.append(
            f'<Relationship Id="rId{styles_rel_id}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
            'Target="styles.xml"/>'
        )

        workbook_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets>{"".join(sheet_entries)}</sheets>'
            '</workbook>'
        )
        zf.writestr('xl/workbook.xml', workbook_xml)

        wb_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(wb_rels_entries)}'
            '</Relationships>'
        )
        zf.writestr('xl/_rels/workbook.xml.rels', wb_rels)

        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2">'
            '<font><sz val="10"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '</fonts>'
            '<fills count="4">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF0F3D6E"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFF8FAFC"/></patternFill></fill>'
            '</fills>'
            '<borders count="2">'
            '<border><left/><right/><top/><bottom/><diagonal/></border>'
            '<border>'
            '<left style="thin"><color rgb="FFE2E8F0"/></left>'
            '<right style="thin"><color rgb="FFE2E8F0"/></right>'
            '<top style="thin"><color rgb="FFE2E8F0"/></top>'
            '<bottom style="thin"><color rgb="FFE2E8F0"/></bottom>'
            '<diagonal/>'
            '</border>'
            '</borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="3">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1">'
            '<alignment vertical="center"/>'
            '</xf>'
            '<xf numFmtId="0" fontId="0" fillId="3" borderId="1" xfId="0" applyFill="1" applyBorder="1"/>'
            '</cellXfs>'
            '</styleSheet>'
        )
        zf.writestr('xl/styles.xml', styles_xml)

    return buf.getvalue()
