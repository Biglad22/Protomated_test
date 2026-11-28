from datetime import datetime
from decimal import Decimal
from typing import Optional

from .employee import EmployeesDirectory
from .invoice import InvoiceDirectory
from .matter import Matter, MatterDirectory
from .time_entry import BillingType


class MainSystem:
    def __init__(self):
        self._employee_dir = EmployeesDirectory()
        self._matter_dir = MatterDirectory()
        self._invoice_dir = InvoiceDirectory(self._matter_dir)

    def add_new_employee(self, name: str, role):
        return self._employee_dir.add_employee(name, role)

    def create_matter(self, name: str, description: str = "") -> Matter:
        return self._matter_dir.create_matter(name, description)

    def log_time(
        self,
        matter_id: str,
        employee_id: str,
        minutes: int,
        description: str,
        billing_type: BillingType = BillingType.HOURLY,
        rate: Optional[Decimal] = None,
        flat_fee: Optional[Decimal] = None,
        date: Optional[datetime] = None,
    ):
        employee = self._employee_dir.get_employee(employee_id)

        if billing_type is BillingType.HOURLY:
            final_rate = rate if rate is not None else employee.hourly_rate
            final_flat_fee = None
        else:
            final_rate = None
            final_flat_fee = flat_fee

        entry = self._matter_dir.add_entry(
            matter_id=matter_id,
            employee_id=employee.id,
            role=employee.role,
            logger=employee.name,
            minutes=minutes,
            description=description,
            billing_type=billing_type,
            rate=final_rate,
            flat_fee=final_flat_fee,
            date=date,
        )
        employee.add_active_matter(matter_id)
        return entry

    def issue_invoice(self, matter_id: str, entry_ids=None, discount: int = 0):
        matter = self._matter_dir.get_matter(matter_id)
        return self._invoice_dir.generate_invoice(
            matter=matter,
            entry_ids=entry_ids,
            discount=discount,
        )

    def mark_paid(self, invoice_id: str):
        return self._invoice_dir.mark_as_paid(invoice_id)

    def void_invoice(self, invoice_id: str):
        return self._invoice_dir.void_invoice(invoice_id)
