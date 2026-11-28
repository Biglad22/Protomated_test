import enum
from decimal import Decimal

from src.employee import EmployeeRole
from src.system import MainSystem
from src.time_entry import BillingType


class PortalActions(str, enum.Enum):
    ADD_NEW_EMPLOYEE = "ne"
    CREATE_MATTER = "cm"
    ADD_NEW_TIME_LOG = "nl"
    QUIT = "q"


def main():
    system = MainSystem()
    print(f"{'=' * 50} Welcome to Harbor & Finch Law portal {'=' * 50}")

    action_map = {
        PortalActions.ADD_NEW_EMPLOYEE.value: "Add a new employee",
        PortalActions.CREATE_MATTER.value: "Create a matter",
        PortalActions.ADD_NEW_TIME_LOG.value: "Add a new time log",
        PortalActions.QUIT.value: "Quit",
    }

    while True:
        print("\nSelect a task:")
        for code, description in action_map.items():
            print(f"  '{code}' = {description}")

        try:
            action = input("Make your pick: ").strip().lower()

            if action == PortalActions.QUIT.value:
                print("Goodbye!")
                break
            if action not in action_map:
                print("Unknown action.")
                continue

            if action == PortalActions.ADD_NEW_EMPLOYEE.value:
                name = input("Employee name: ").strip()
                role_name = input("Employee role (partner, associate, paralegal): ").strip().lower()
                employee = system.add_new_employee(name, EmployeeRole(role_name))
                print(f"Employee saved. Employee ID: {employee.id}")

            elif action == PortalActions.CREATE_MATTER.value:
                name = input("Matter name: ").strip()
                description = input("Matter description: ").strip()
                matter = system.create_matter(name, description)
                print(f"Matter saved. Matter ID: {matter.matter_id}")

            elif action == PortalActions.ADD_NEW_TIME_LOG.value:
                matter_id = input("Matter ID: ").strip()
                employee_id = input("Employee ID: ").strip()
                minutes = int(input("Minutes worked: ").strip())
                description = input("Description (max 200 chars): ").strip()
                billing_type_input = input("Billing type (flat/hourly): ").strip().lower()
                billing_type = BillingType(billing_type_input)

                if billing_type is BillingType.FLAT:
                    flat_fee = Decimal(input("Flat fee: ").strip())
                    entry = system.log_time(
                        matter_id=matter_id,
                        employee_id=employee_id,
                        minutes=minutes,
                        description=description,
                        billing_type=billing_type,
                        flat_fee=flat_fee,
                    )
                else:
                    rate_input = input("Override rate (leave blank for employee default): ").strip()
                    rate = Decimal(rate_input) if rate_input else None
                    entry = system.log_time(
                        matter_id=matter_id,
                        employee_id=employee_id,
                        minutes=minutes,
                        description=description,
                        billing_type=billing_type,
                        rate=rate,
                    )
                print(f"Time log saved. Time entry ID: {entry.id}")

        except (ValueError, KeyError) as error:
            print(f"Error: {error}")
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break


if __name__ == "__main__":
    main()


