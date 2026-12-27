from datetime import date, datetime
from typing import Optional


DATE_FORMATS = (
    "%d-%b-%y",
    "%d-%m-%Y",
    "%d/%m/%y",
    "%Y-%m-%d",
)


def parse_source_date(value: Optional[str]) -> Optional[date]:
    """
    Parse a source date without modifying the original value.

    Returns:
        date: If a supported and valid date is found.
        None: If the value is blank or invalid.
    """
    if value is None or not value.strip():
        return None

    value = value.strip()

    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue

    return None


def classify_payment_date(
    transaction_date: Optional[str],
    payment_date: Optional[str],
) -> str:
    transaction = parse_source_date(transaction_date)
    payment = parse_source_date(payment_date)

    if not payment_date or not payment_date.strip():
        return "MISSING_PAYMENT_DATE"

    if payment is None:
        return "INVALID_PAYMENT_DATE"

    if transaction is None:
        return "INVALID_TRANSACTION_DATE"

    if payment < transaction:
        return "PAYMENT_BEFORE_TRANSACTION"

    if payment == transaction:
        return "SAME_DAY_PAYMENT"

    return "PAYMENT_AFTER_TRANSACTION"
