from decimal import Decimal

import pytest

from src.employee import EmployeeRole
from src.system import MainSystem
from src.time_entry import BillingType


@pytest.fixture
def system():
    return MainSystem()


@pytest.fixture
def employee_and_matter(system):
    employee = system.add_new_employee("Ada Lawyer", EmployeeRole.PARTNER)
    matter = system.create_matter("Test Matter")
    return system, employee, matter


@pytest.mark.parametrize(
    ("minutes", "expected_tenths"),
    [(1, Decimal("0.1")), (5, Decimal("0.1")), (6, Decimal("0.1")),
     (7, Decimal("0.2")), (60, Decimal("1.0")), (61, Decimal("1.1"))],
)
def test_billable_tenths(employee_and_matter, minutes, expected_tenths):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, minutes, "Work",
        BillingType.HOURLY, rate=Decimal("100"),
    )
    assert entry.amount == expected_tenths * Decimal("100")


def test_seven_minutes_at_250(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, 7, "Call",
        BillingType.HOURLY, rate=Decimal("250"),
    )
    assert entry.amount == Decimal("50.00")


def test_half_cent_rounds_up(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, 1, "Half cent",
        BillingType.HOURLY, rate=Decimal("333.35"),
    )
    assert entry.amount == Decimal("33.34")


def test_flat_amount_ignores_minutes(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, 500, "Flat work",
        BillingType.FLAT, flat_fee=Decimal("125.555"),
    )
    assert entry.amount == Decimal("125.56")


@pytest.mark.parametrize("discount", [0, 50, 100])
def test_invoice_discounts(employee_and_matter, discount):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, 60, "Work",
        BillingType.HOURLY, rate=Decimal("250"),
    )
    invoice = system.issue_invoice(matter.matter_id, [entry.id], discount)
    expected = {0: Decimal("250.00"), 50: Decimal("125.00"), 100: Decimal("0.00")}[discount]
    assert invoice.subtotal == Decimal("250.00")
    assert invoice.total == expected


@pytest.mark.parametrize("discount", [101, -1, 12.5, True, "10"])
def test_invalid_discount(employee_and_matter, discount):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, 60, "Work",
        BillingType.HOURLY, rate=Decimal("250"),
    )
    with pytest.raises(ValueError):
        system.issue_invoice(matter.matter_id, [entry.id], discount)


def test_invoice_subtotal_and_two_entries(employee_and_matter):
    system, employee, matter = employee_and_matter
    hourly = system.log_time(
        matter.matter_id, employee.id, 7, "Hourly",
        BillingType.HOURLY, rate=Decimal("250"),
    )
    flat = system.log_time(
        matter.matter_id, employee.id, 999, "Flat",
        BillingType.FLAT, flat_fee=Decimal("100"),
    )
    invoice = system.issue_invoice(matter.matter_id, [hourly.id, flat.id])
    assert invoice.subtotal == Decimal("150.00")
