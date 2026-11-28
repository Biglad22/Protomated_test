from decimal import Decimal

import pytest

from src.employee import EmployeeRole
from src.invoice import InvoiceStatusType
from src.system import MainSystem
from src.time_entry import BillingType, TimeEntry


@pytest.fixture
def system():
    return MainSystem()


@pytest.fixture
def employee_and_matter(system):
    employee = system.add_new_employee("Ada Lawyer", EmployeeRole.PARTNER)
    matter = system.create_matter("Test Matter")
    return system, employee, matter


@pytest.mark.parametrize("minutes", [0, -5, "30", True])
def test_invalid_minutes(employee_and_matter, minutes):
    system, employee, matter = employee_and_matter
    with pytest.raises(ValueError):
        system.log_time(
            matter.matter_id, employee.id, minutes, "Work",
            BillingType.HOURLY, rate=Decimal("250"),
        )


@pytest.mark.parametrize("description", ["", "   ", "x" * 201])
def test_invalid_description(employee_and_matter, description):
    system, employee, matter = employee_and_matter
    with pytest.raises(ValueError):
        system.log_time(
            matter.matter_id, employee.id, 30, description,
            BillingType.HOURLY, rate=Decimal("250"),
        )


def test_description_200_is_accepted(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(
        matter.matter_id, employee.id, 30, "x" * 200,
        BillingType.HOURLY, rate=Decimal("250"),
    )
    assert len(entry.description) == 200


def test_hourly_requires_rate():
    with pytest.raises(ValueError):
        TimeEntry("matter", "employee", EmployeeRole.PARTNER, "Logger", 30, "Work", BillingType.HOURLY)


def test_flat_requires_flat_fee():
    with pytest.raises(ValueError):
        TimeEntry("matter", "employee", EmployeeRole.PARTNER, "Logger", 30, "Work", BillingType.FLAT)


def test_entry_cannot_be_on_two_active_invoices(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(matter.matter_id, employee.id, 30, "Work", BillingType.HOURLY, rate=Decimal("250"))
    system.issue_invoice(matter.matter_id, [entry.id])
    with pytest.raises(ValueError):
        system.issue_invoice(matter.matter_id, [entry.id])


def test_billed_entry_cannot_be_edited_or_removed(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(matter.matter_id, employee.id, 30, "Work", BillingType.HOURLY, rate=Decimal("250"))
    system.issue_invoice(matter.matter_id, [entry.id])
    with pytest.raises(ValueError):
        matter.edit_entry(entry.id, minutes=60)
    with pytest.raises(ValueError):
        matter.remove_entry(entry.id)


def test_void_frees_entries_and_reinvoices(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(matter.matter_id, employee.id, 30, "Work", BillingType.HOURLY, rate=Decimal("250"))
    invoice = system.issue_invoice(matter.matter_id, [entry.id])
    system.void_invoice(invoice.id)
    assert entry.invoice_id is None
    reinvoice = system.issue_invoice(matter.matter_id, [entry.id])
    assert reinvoice.status is InvoiceStatusType.ACTIVE


def test_paid_cannot_be_voided_and_voided_cannot_be_paid(employee_and_matter):
    system, employee, matter = employee_and_matter
    entry = system.log_time(matter.matter_id, employee.id, 30, "Work", BillingType.HOURLY, rate=Decimal("250"))
    paid_invoice = system.issue_invoice(matter.matter_id, [entry.id])
    system.mark_paid(paid_invoice.id)
    with pytest.raises(ValueError):
        system.void_invoice(paid_invoice.id)

    void_entry = system.log_time(matter.matter_id, employee.id, 30, "Void", BillingType.HOURLY, rate=Decimal("250"))
    void_invoice = system.issue_invoice(matter.matter_id, [void_entry.id])
    system.void_invoice(void_invoice.id)
    with pytest.raises(ValueError):
        system.mark_paid(void_invoice.id)


def test_generate_invoice_requires_unbilled_entry(employee_and_matter):
    system, employee, matter = employee_and_matter
    with pytest.raises(ValueError):
        system.issue_invoice(matter.matter_id)


def test_employee_tracks_active_matter(employee_and_matter):
    system, employee, matter = employee_and_matter
    system.log_time(matter.matter_id, employee.id, 30, "Work", BillingType.HOURLY, rate=Decimal("250"))
    assert matter.matter_id in employee.active_matter_ids
