import uuid
from decimal import Decimal, ROUND_HALF_UP


def generate_unique_id() -> str:
    return uuid.uuid4().hex


def to_cents(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
