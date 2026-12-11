"""Validation and column mapping for Excel / CSV sales order tracker imports."""

import csv
import io
import re
from datetime import date, datetime

from orders.forms import SalesOrderForm
from .xlsx_utils import excel_serial_to_date, read_xlsx_rows

ALLOWED_EXTENSIONS = ('.xlsx', '.csv')
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

HEADER_ALIASES = {
    'sales_order_no': {
        'salesorderno', 'sono', 'so', 'salesorder', 'salesordernumber', 'sonumber',
    },
    'customer_name': {'customername', 'customer', 'clientname', 'partyname'},
    'customer_po_ref': {'customerporef', 'customerpo', 'poref', 'pono', 'po', 'customerporeference'},
    'part_no': {'partno', 'partnumber', 'plno', 'itemcode', 'part'},
    'description': {'description', 'itemdescription', 'partdescription', 'desc'},
    'order_qty': {'orderqty', 'qty', 'quantity'},
    'order_date': {'orderdate', 'sodate'},
    'customer_req_dispatch_date': {
        'customerrequireddispatchdate', 'customerreqdispatchdate', 'customerdate',
        'requireddispatchdate', 'reqdispatchdate', 'duedate', 'deliverydate',
    },
    'actual_dispatch_date': {'actualdispatchdate', 'actualdispatch'},
    'bom_target_date': {'bomtarget', 'bomtargetdate'},
    'bom_actual_date': {'bomactual', 'bomactualdate'},
    'clarification_target_date': {'clarificationtarget', 'clarificationtargetdate'},
    'clarification_actual_date': {'clarificationactual', 'clarificationactualdate'},
    'production_target_date': {'productiontarget', 'productiontargetdate'},
    'production_actual_date': {'productionactual', 'productionactualdate'},
    'testing_target_date': {
        'testingtarget', 'testingtargetdate', 'testinginspectiontarget', 'testinginspectiontargetdate',
    },
    'testing_actual_date': {
        'testingactual', 'testingactualdate', 'testinginspectionactual', 'testinginspectionactualdate',
    },
    'documentation_target_date': {'documentationtarget', 'documentationtargetdate'},
    'documentation_actual_date': {'documentationactual', 'documentationactualdate'},
    'dispatch_target_date': {'dispatchtarget', 'dispatchtargetdate'},
    'dispatch_actual_date': {'dispatchactual', 'dispatchactualdate'},
    'remarks': {'remarks', 'notes', 'comment', 'comments'},
}

DATE_FORMATS = (
    '%Y-%m-%d',
    '%d-%m-%Y',
    '%d/%m/%Y',
    '%d.%m.%Y',
    '%d-%b-%Y',
    '%d %b %Y',
    '%Y/%m/%d',
    '%m/%d/%Y',
)


def _norm_header(header: object) -> str:
    return re.sub(r'[^a-z0-9]', '', str(header or '').strip().lower())


def parse_flexible_date(val: object) -> str | None:
    """Parse date cell values into YYYY-MM-DD strings for Django Form validation."""
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date().isoformat()
    if isinstance(val, date):
        return val.isoformat()

    raw = str(val).strip()
    if not raw or raw.lower() in ('nan', 'none', 'null', '-', 'na', 'n/a'):
        return None

    # Handle numeric Excel serial dates passed as strings
    if re.fullmatch(r'\d+(\.\d+)?', raw):
        num = float(raw)
        if 20000 <= num <= 90000:
            converted = excel_serial_to_date(num)
            if converted:
                return converted.isoformat()

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue

    raise ValueError(f'Unrecognized date format "{raw}". Use YYYY-MM-DD or DD-MM-YYYY.')


def parse_tracker_file(uploaded_file) -> tuple[list[SalesOrderForm], list[str]]:
    """Validate an uploaded .xlsx or .csv tracker and return bound forms + row errors."""
    filename = (uploaded_file.name or '').lower()
    if not filename.endswith(ALLOWED_EXTENSIONS):
        return [], ['Invalid file format. Please upload an .xlsx or .csv file.']
    if uploaded_file.size > MAX_UPLOAD_BYTES:
        return [], ['File size exceeds the 10 MB upload limit.']

    raw_bytes = uploaded_file.read()
    if not raw_bytes:
        return [], ['Uploaded file is empty.']

    try:
        if filename.endswith('.xlsx'):
            rows = read_xlsx_rows(raw_bytes)
        else:
            decoded = raw_bytes.decode('utf-8-sig', errors='replace')
            rows = [r for r in csv.reader(io.StringIO(decoded)) if any(c.strip() for c in r)]
    except Exception as exc:
        return [], [f'Unable to read tracker file: {exc}']

    if len(rows) < 2:
        return [], ['The tracker file must include a header row and at least one data row.']

    headers = rows[0]
    col_map: dict[int, str] = {}
    for idx, h in enumerate(headers):
        norm = _norm_header(h)
        for field_name, aliases in HEADER_ALIASES.items():
            if norm in aliases:
                col_map[idx] = field_name
                break

    required_cols = {'sales_order_no', 'customer_name', 'part_no', 'description'}
    missing_cols = required_cols - set(col_map.values())
    if missing_cols:
        pretty = ', '.join(sorted(missing_cols))
        return [], [f'Missing required column headers: {pretty}.']

    valid_forms: list[SalesOrderForm] = []
    errors: list[str] = []

    date_field_names = {
        'order_date', 'customer_req_dispatch_date', 'actual_dispatch_date',
        'bom_target_date', 'bom_actual_date',
        'clarification_target_date', 'clarification_actual_date',
        'production_target_date', 'production_actual_date',
        'testing_target_date', 'testing_actual_date',
        'documentation_target_date', 'documentation_actual_date',
        'dispatch_target_date', 'dispatch_actual_date',
    }

    for row_num, row in enumerate(rows[1:], start=2):
        payload: dict[str, object] = {'order_qty': 1}
        row_date_error = None

        for col_idx, field_name in col_map.items():
            cell_val = row[col_idx] if col_idx < len(row) else ''
            if field_name in date_field_names:
                try:
                    parsed = parse_flexible_date(cell_val)
                    if parsed:
                        payload[field_name] = parsed
                except ValueError as exc:
                    row_date_error = f'Row {row_num}: {exc}'
                    break
            elif field_name == 'order_qty':
                raw_qty = str(cell_val or '').strip()
                if raw_qty:
                    try:
                        parsed_qty = float(raw_qty)
                        if not parsed_qty.is_integer():
                            row_date_error = f'Row {row_num}: Order Qty "{raw_qty}" must be a whole number.'
                            break
                        payload['order_qty'] = int(parsed_qty)
                    except ValueError:
                        row_date_error = f'Row {row_num}: Invalid Order Qty "{raw_qty}".'
                        break
            else:
                payload[field_name] = str(cell_val or '').strip()

        if row_date_error:
            errors.append(row_date_error)
            continue

        form = SalesOrderForm(payload)
        if form.is_valid():
            valid_forms.append(form)
        else:
            err_parts = [f'{f}: {", ".join(errs)}' for f, errs in form.errors.items()]
            errors.append(f'Row {row_num}: {"; ".join(err_parts)}')

    return valid_forms, errors
