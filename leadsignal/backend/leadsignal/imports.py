import csv
import io

from pydantic import ValidationError

from .models import LeadInput

MAX_BYTES = 1_000_000
MAX_ROWS = 1000


def parse_csv(content: bytes) -> list[LeadInput]:
    if len(content) > MAX_BYTES:
        raise ValueError("CSV must be 1 MB or smaller.")
    try:
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
        fields = [name.strip() for name in reader.fieldnames or []]
        if "company_name" not in fields or len(fields) != len(set(fields)):
            raise ValueError("CSV must include a company_name header and unique column names.")
        unknown = set(fields) - LeadInput.model_fields.keys()
        if unknown:
            raise ValueError(f"Unknown columns: {', '.join(sorted(unknown))}.")
        reader.fieldnames = fields
        leads = []
        for row in reader:
            if len(leads) >= MAX_ROWS:
                raise ValueError(f"CSV must have at most {MAX_ROWS} leads.")
            if None in row or None in row.values():
                raise ValueError(f"Line {reader.line_num}: column count does not match the header.")
            values = {key: value.strip() for key, value in row.items() if value.strip()}
            if not values:
                continue
            try:
                leads.append(LeadInput.model_validate(values))
            except ValidationError as error:
                item = error.errors()[0]
                raise ValueError(f"Line {reader.line_num}, {item['loc'][0]}: {item['msg']}.") from error
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError("Upload a valid UTF-8 CSV file.") from error
    if not leads:
        raise ValueError("CSV contains no leads.")
    return leads
