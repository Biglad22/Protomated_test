from decimal import Decimal
from datetime import datetime, timezone

import pytest

from src.employee import EmployeeRole
from src.system import MainSystem
from src.time_entry import BillingType
import src.invoice as invoice_module


@pytest.fixture
def numbering_system():
    from src.employee import EmployeesDirectory
    EmployeesDirectory._reset()
    system = MainSystem()
    employee = system.add_new_employee("Ada Lawyer", EmployeeRole.PARTNER)
    matter = system.create_matter("Numbering Matter")
    return system, employee, matter


class FixedDatetime(datetime):
    current = None

    @classmethod
    def now(cls, tz=None):
        if cls.current is None:
            return super().now(tz)
        if tz is None:
            return cls.current.replace(tzinfo=None)
        return cls.current.astimezone(tz)


def test_numbering_increases_across_year_and_voids(numbering_system):
    system, employee, matter = numbering_system
    entry1 = system.log_time(matter.matter_id, employee.id, 30, "One", BillingType.HOURLY, rate=Decimal("250"))
    invoice1 = system.issue_invoice(matter.matter_id, [entry1.id])
    entry2 = system.log_time(matter.matter_id, employee.id, 30, "Two", BillingType.HOURLY, rate=Decimal("250"))
    invoice2 = system.issue_invoice(matter.matter_id, [entry2.id])
    assert invoice1.id.endswith("-0001")
    assert invoice2.id.endswith("-0002")

    system.void_invoice(invoice1.id)
    entry3 = system.log_time(matter.matter_id, employee.id, 30, "Three", BillingType.HOURLY, rate=Decimal("250"))
    invoice3 = system.issue_invoice(matter.matter_id, [entry3.id])
    assert invoice3.id.endswith("-0003")


def test_invoice_year_from_utc(monkeypatch, numbering_system):
    system, employee, matter = numbering_system
    monkeypatch.setattr(invoice_module, "datetime", FixedDatetime)

    FixedDatetime.current = datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)
    entry1 = system.log_time(matter.matter_id, employee.id, 30, "One", BillingType.HOURLY, rate=Decimal("250"))
    invoice1 = system.issue_invoice(matter.matter_id, [entry1.id])
    assert invoice1.id == "INV-2026-0001"

    FixedDatetime.current = datetime(2027, 1, 1, 0, 0, tzinfo=timezone.utc)
    entry2 = system.log_time(matter.matter_id, employee.id, 30, "Two", BillingType.HOURLY, rate=Decimal("250"))
    invoice2 = system.issue_invoice(matter.matter_id, [entry2.id])
    assert invoice2.id == "INV-2027-0001"
