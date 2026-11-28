import enum
from decimal import Decimal
from typing import Dict

from .util import generate_unique_id


class EmployeeRole(str, enum.Enum):
    PARTNER = "partner"
    ASSOCIATE = "associate"
    PARALEGAL = "paralegal"


class HourlyRate(enum.Enum):
    PARTNER = Decimal("400")
    ASSOCIATE = Decimal("250")
    PARALEGAL = Decimal("120")


class Employee:
    def __init__(self, id: str, name: str, role: EmployeeRole):
        if not isinstance(id, str) or not id.strip():
            raise ValueError("Employee ID is required.")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Employee name is required.")
        if not isinstance(role, EmployeeRole):
            raise ValueError("Employee role is required.")
        self.id = id
        self.name = name
        self.role = role
        self.active_matter_ids: set[str] = set()

    @property
    def hourly_rate(self) -> Decimal:
        rates = {
            EmployeeRole.PARTNER: HourlyRate.PARTNER.value,
            EmployeeRole.ASSOCIATE: HourlyRate.ASSOCIATE.value,
            EmployeeRole.PARALEGAL: HourlyRate.PARALEGAL.value,
        }
        return rates[self.role]

    def add_active_matter(self, matter_id: str) -> None:
        if not isinstance(matter_id, str) or not matter_id.strip():
            raise ValueError("Matter ID is required.")
        self.active_matter_ids.add(matter_id)

    def remove_active_matter(self, matter_id: str) -> None:
        if not isinstance(matter_id, str) or not matter_id.strip():
            raise ValueError("Matter ID is required.")
        self.active_matter_ids.discard(matter_id)


class EmployeesDirectory:
    _instance: "EmployeesDirectory | None" = None

    def __new__(cls) -> "EmployeesDirectory":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._directory = {}
        return cls._instance

    @classmethod
    def _reset(cls) -> None:
        cls._instance = None

    def add_employee(self, name: str, role: EmployeeRole) -> Employee:
        employee = Employee(generate_unique_id(), name, role)
        self._directory[employee.id] = employee
        return employee

    def remove_employee(self, employee_id: str) -> None:
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise ValueError("Employee ID is required.")
        if employee_id not in self._directory:
            raise ValueError("Employee not found in directory.")
        del self._directory[employee_id]

    def get_employee(self, id: str) -> Employee:
        if not isinstance(id, str) or not id.strip():
            raise ValueError("Employee ID is required.")
        employee = self._directory.get(id)
        if employee is None:
            raise ValueError("Employee not found in directory.")
        return employee

    def get_employee_id(self, search: str) -> Dict[str, Employee]:
        if not isinstance(search, str):
            raise ValueError("Employee search must be text.")
        refined_query = search.lower()
        return {
            id: employee
            for id, employee in self._directory.items()
            if refined_query in employee.name.lower()
        }
