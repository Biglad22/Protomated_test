from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional

from .employee import EmployeeRole
from .time_entry import TimeEntry
from .util import generate_unique_id


class Matter:
    def __init__(
        self,
        name: str,
        description: str = "",
        matter_id: Optional[str] = None,
    ):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Matter name is required.")
        if not isinstance(description, str):
            raise ValueError("Matter description must be text.")

        self.matter_id = matter_id or generate_unique_id()
        self.name = name.strip()
        self.description = description.strip()
        self._entries: Dict[str, TimeEntry] = {}
        self.invoice_ids: set[str] = set()

    def add_entry(
        self,
        employee_id: str,
        role: EmployeeRole,
        logger: str,
        minutes: int,
        description: str,
        billing_type="hourly",
        rate: Optional[Decimal] = None,
        flat_fee: Optional[Decimal] = None,
        date: Optional[datetime] = None,
        invoice_id: Optional[str] = None,
    ) -> TimeEntry:
        entry = TimeEntry(
            matter_id=self.matter_id,
            employee_id=employee_id,
            role=role,
            logger=logger,
            minutes=minutes,
            description=description,
            billing_type=billing_type,
            rate=rate,
            flat_fee=flat_fee,
            date=date,
            invoice_id=invoice_id,
        )
        self._entries[entry.id] = entry
        return entry

    def get_entry(self, entry_id: str) -> TimeEntry:
        if not isinstance(entry_id, str) or not entry_id.strip():
            raise ValueError("Time entry ID is required.")
        entry = self._entries.get(entry_id)
        if entry is None:
            raise ValueError("Time entry not found.")
        return entry

    def entries(self) -> List[TimeEntry]:
        return list(self._entries.values())

    def unbilled_entries(self) -> List[TimeEntry]:
        return [entry for entry in self._entries.values() if entry.invoice_id is None]

    def is_billed(self, entry_id: str) -> bool:
        return self.get_entry(entry_id).invoice_id is not None

    def attach_invoice(self, invoice_id: str, entry_ids: list[str]) -> None:
        if not isinstance(invoice_id, str) or not invoice_id.strip():
            raise ValueError("Invoice ID is required.")
        if not isinstance(entry_ids, list) or not entry_ids:
            raise ValueError("Entry IDs must be a non-empty list.")

        entries = []
        for entry_id in entry_ids:
            entry = self._entries.get(entry_id)
            if entry is None:
                raise ValueError("Every entry must belong to this matter.")
            if entry.invoice_id is not None:
                raise ValueError("Every entry must be unbilled.")
            entries.append(entry)

        for entry in entries:
            entry.invoice_id = invoice_id
        self.invoice_ids.add(invoice_id)

    def detach_invoice(self, invoice_id: str) -> None:
        if not isinstance(invoice_id, str) or not invoice_id.strip():
            raise ValueError("Invoice ID is required.")

        for entry in self._entries.values():
            if entry.invoice_id == invoice_id:
                entry.invoice_id = None
        self.invoice_ids.discard(invoice_id)

    def edit_entry(
        self,
        entry_id: str,
        minutes: Optional[int] = None,
        description: Optional[str] = None,
    ) -> TimeEntry:
        entry = self.get_entry(entry_id)
        if entry.invoice_id is not None:
            raise ValueError("A billed entry cannot be edited.")

        if minutes is not None:
            if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes <= 0:
                raise ValueError("Minutes must be a positive integer.")
            entry.minutes = minutes

        if description is not None:
            if not isinstance(description, str):
                raise ValueError("Description is required.")
            description = description.strip()
            if not 1 <= len(description) <= 200:
                raise ValueError("Description must contain between 1 and 200 characters.")
            entry.description = description

        return entry

    def remove_entry(self, entry_id: str) -> None:
        entry = self.get_entry(entry_id)
        if entry.invoice_id is not None:
            raise ValueError("A billed entry cannot be removed.")
        del self._entries[entry_id]


class MatterDirectory:
    def __init__(self):
        self._directory: Dict[str, Matter] = {}

    def create_matter(self, name: str, description: str = "") -> Matter:
        matter = Matter(name=name, description=description)
        self._directory[matter.matter_id] = matter
        return matter

    def get_matter(self, matter_id: str) -> Matter:
        if not isinstance(matter_id, str) or not matter_id.strip():
            raise ValueError("Matter ID is required.")
        matter = self._directory.get(matter_id)
        if matter is None:
            raise ValueError("Matter not found.")
        return matter

    def add_entry(self, matter_id: str, **entry_data) -> TimeEntry:
        return self.get_matter(matter_id).add_entry(**entry_data)
