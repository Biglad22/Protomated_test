import enum
from datetime import datetime, UTC
from typing import List
from decimal import Decimal

from .util import generate_unique_id, to_cents


class InvoiceStatusType(str, enum.Enum):
    ACTIVE = "active"
    PAID = "paid"
    VOID = "void"


class Invoice:
    def __init__(
        self,
        id: str,
        matter_id: str,
        entries,
        discount: int = 0,
    ):
        if not isinstance(id, str) or not id.strip():
            raise ValueError("Invoice ID is required.")
        if not isinstance(matter_id, str) or not matter_id.strip():
            raise ValueError("Matter ID is required.")
        if isinstance(discount, bool) or not isinstance(discount, int):
            raise ValueError("Discount must be an integer from 0 to 100.")
        if not 0 <= discount <= 100:
            raise ValueError("Discount must be between 0 and 100.")
        if not isinstance(entries, list) or not entries:
            raise ValueError("An invoice must contain at least one entry.")

        self.id = id
        self.matter_id = matter_id
        self.entry_ids = [entry.id for entry in entries]
        if len(set(self.entry_ids)) != len(self.entry_ids):
            raise ValueError("Duplicate entry IDs are not allowed.")

        self.status = InvoiceStatusType.ACTIVE
        self.discount = discount
        self.created_at = datetime.now(tz=UTC)
        self._entries = list(entries)
        self._amounts = {entry.id: entry.amount for entry in entries}
        self.subtotal = self._calculate_total()
        self.total = self._calculate_total_with_discount()

    def _calculate_total(self):
        return sum(self._amounts.values(), Decimal("0.00"))

    def _calculate_total_with_discount(self):
        subtotal = self._calculate_total()
        return to_cents(
            subtotal * (Decimal(100) - Decimal(self.discount)) / Decimal(100)
        )

    def __str__(self) -> str:
        lines = [f"Invoice: {self.id} ({self.status.value})"]
        for entry in self._entries:
            lines.append(
                f"Date: {entry.date:%Y-%m-%d} | "
                f"Logged by: {entry.logger} | "
                f"Description: {entry.description} | "
                f"Amount: {self._amounts[entry.id]}"
            )
        lines.append(f"Subtotal: {self.subtotal}")
        lines.append(f"Discount: {self.discount}%")
        lines.append(f"Total: {self.total}")
        return "\n".join(lines)


class InvoiceDirectory:
    def __init__(self, matter_directory):
        self._invoices = {}
        self._matter_directory = matter_directory
        self._counter = {}

    def _next_id(self, year: int) -> str:
        count = self._counter.get(year, 0) + 1
        self._counter[year] = count
        return f"INV-{year}-{count:04d}"

    def generate_invoice(self, matter, entry_ids=None, discount=0):
        if entry_ids is None:
            entries = matter.unbilled_entries()
        elif not isinstance(entry_ids, list):
            raise ValueError("Entry IDs must be a list.")
        else:
            entries = [matter.get_entry(entry_id) for entry_id in entry_ids]

        if not entries:
            raise ValueError("An invoice must contain at least one entry.")

        entry_ids = [entry.id for entry in entries]
        year = datetime.now(tz=UTC).year
        invoice = Invoice(
            id=self._next_id(year),
            matter_id=matter.matter_id,
            entries=entries,
            discount=discount,
        )
        matter.attach_invoice(invoice.id, entry_ids)
        self._invoices[invoice.id] = invoice
        return invoice

    def mark_as_paid(self, invoice_id: str):
        invoice = self.get_invoice(invoice_id)
        if invoice.status is not InvoiceStatusType.ACTIVE:
            raise ValueError("Only active invoices can be marked as paid.")
        invoice.status = InvoiceStatusType.PAID
        return invoice

    def void_invoice(self, invoice_id: str):
        invoice = self.get_invoice(invoice_id)
        if invoice.status is not InvoiceStatusType.ACTIVE:
            raise ValueError("Only active invoices can be voided.")

        matter = self._matter_directory.get_matter(invoice.matter_id)
        matter.detach_invoice(invoice.id)
        invoice.status = InvoiceStatusType.VOID
        return invoice

    def get_invoice(self, invoice_id: str):
        if not isinstance(invoice_id, str) or not invoice_id.strip():
            raise ValueError("Invoice ID is required.")
        invoice = self._invoices.get(invoice_id)
        if invoice is None:
            raise ValueError("Invoice not found.")
        return invoice
