from datetime import datetime, UTC
from decimal import Decimal
from typing import Optional
import enum

from .employee import EmployeeRole
from .util import generate_unique_id


class BillingType(str, enum.Enum):
    HOURLY = "hourly"
    FLAT = "flat"


class TimeEntry:
    def __init__(
        self,
        matter_id: str,
        employee_id: str,
        role: EmployeeRole,
        logger: str,
        minutes: int,
        description: str,
        billing_type: BillingType = BillingType.HOURLY,
        rate: Optional[Decimal] = None,
        flat_fee: Optional[Decimal] = None,
        date: Optional[datetime] = None,
        invoice_id: Optional[str] = None,
    ):
        if not isinstance(matter_id, str) or not matter_id.strip():
            raise ValueError("Matter ID is required.")
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise ValueError("Employee ID is required.")
        if not isinstance(role, EmployeeRole):
            raise ValueError("Employee role is required.")
        if not isinstance(logger, str) or not logger.strip():
            raise ValueError("Logger is required.")
        if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes <= 0:
            raise ValueError("Minutes must be a positive integer.")
        if not isinstance(description, str):
            raise ValueError("Description is required.")

        description = description.strip()
        if not 1 <= len(description) <= 200:
            raise ValueError("Description must contain between 1 and 200 characters.")

        if rate is not None:
            rate = Decimal(str(rate))
        if invoice_id is not None:
            if not isinstance(invoice_id, str) or not invoice_id.strip():
                raise ValueError("Invoice ID must be a non-empty string.")
        if billing_type is not None and not isinstance(billing_type, BillingType):
            raise ValueError("Billing type must be either 'hourly' or 'flat'.")
        if flat_fee is not None:
            flat_fee = Decimal(str(flat_fee))

        # Validate that either hourly rate or flat fee is provided, but not both
        if billing_type == BillingType.HOURLY:
            if rate is None:
                raise ValueError("Hourly rate must be provided for hourly billing.")
            if rate < 0:
                raise ValueError("Hourly rate must be greater than or equal to zero.")
        if billing_type == BillingType.FLAT:
            if flat_fee is None:
                raise ValueError("Flat fee must be provided for flat billing.")
            if flat_fee < 0:
                raise ValueError("Flat fee must be greater than or equal to zero.")

        self.id = generate_unique_id()
        self.matter_id = matter_id
        self.employee_id = employee_id
        self.role = role
        self.logger = logger
        self.minutes = minutes
        self.description = description
        self.date = date if date is not None else datetime.now(tz=UTC)
        self.rate = rate
        self.invoice_id = invoice_id
        self.billing_type = billing_type
        self.flat_fee = flat_fee

    @property
    def amount(self) -> Decimal:
        from .util import to_cents

        if self.billing_type is BillingType.FLAT:
            if self.flat_fee is None:
                raise ValueError("Flat fee is missing.")
            return to_cents(self.flat_fee)

        if self.rate is None:
            raise ValueError("Hourly rate is missing.")
        tenths = (self.minutes + 5) // 6
        return to_cents(self.rate * Decimal(tenths) / Decimal(10))
