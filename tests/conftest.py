import pytest

from src.employee import EmployeesDirectory


@pytest.fixture(autouse=True)
def reset_employee_directory():
    EmployeesDirectory._reset()
    yield
    EmployeesDirectory._reset()
