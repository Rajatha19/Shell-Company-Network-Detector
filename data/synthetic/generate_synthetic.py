from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from random import choice, randint, seed, uniform

import pandas as pd

try:
    from faker import Faker
except ModuleNotFoundError:
    Faker = None

seed(7)


class _FallbackFake:
    first = ["Rajesh", "Asha", "Vikram", "Neha", "Arjun", "Meera", "Dev", "Isha"]
    last = ["Sharma", "Rao", "Mehta", "Iyer", "Kapoor", "Nair", "Menon", "Das"]
    suffix = ["Holdings", "Ventures", "Trading", "Capital", "Exports", "Consulting"]

    def name(self) -> str:
        return f"{choice(self.first)} {choice(self.last)}"

    def company(self) -> str:
        return f"{choice(self.last)} {choice(self.suffix)}"

    def address(self) -> str:
        return f"{randint(10, 999)} Market Road, Mumbai"

    def bothify(self, pattern: str) -> str:
        out = []
        for char in pattern:
            out.append(chr(randint(65, 90)) if char == "?" else str(randint(0, 9)) if char == "#" else char)
        return "".join(out)

    def date_of_birth(self, minimum_age: int, maximum_age: int):
        return date.today() - timedelta(days=365 * randint(minimum_age, maximum_age))

    def date_between(self, start_date: str, end_date: str):
        if start_date == "-8y":
            start = date.today() - timedelta(days=365 * 8)
        elif start_date == "-2y":
            start = date.today() - timedelta(days=365 * 2)
        else:
            start = date.today() - timedelta(days=365)
        end = date.today() - timedelta(days=365) if end_date == "-1y" else date.today()
        return start + timedelta(days=randint(0, max((end - start).days, 1)))


fake = Faker("en_IN") if Faker else _FallbackFake()
if Faker:
    Faker.seed(7)

JURISDICTIONS = ["India", "Cayman Islands", "Singapore", "Mauritius", "British Virgin Islands", "UAE"]
OFFSHORE = ["Cayman Islands", "Mauritius", "British Virgin Islands"]


def generate(output_dir: str | Path | None = None) -> dict[str, Path]:
    out = Path(output_dir or Path(__file__).parent)
    out.mkdir(parents=True, exist_ok=True)
    companies = []
    persons = []
    ownership = []
    transactions = []

    for i in range(1, 21):
        persons.append({"person_id": f"person_{i}", "full_name": fake.name(), "nationality": choice(["Indian", "Singaporean", "Emirati"]), "date_of_birth": str(fake.date_of_birth(minimum_age=30, maximum_age=70)), "passport_number": fake.bothify("??#######")})
    persons[0]["full_name"] = "Rajesh Kumar Sharma"

    shared_addresses = [fake.address().replace("\n", ", ") for _ in range(2)]
    nominee = "person_1"
    base_date = date.today() - timedelta(days=300)

    for i in range(1, 51):
        shell = i <= 38
        jurisdiction = choice(OFFSHORE if shell else ["India", "Singapore", "UAE"])
        address = shared_addresses[0] if i in range(1, 7) else shared_addresses[1] if i in range(7, 12) else fake.address().replace("\n", ", ")
        director = nominee if i <= 12 else f"person_{randint(2, 20)}"
        incorp = base_date + timedelta(days=randint(0, 170)) if i <= 15 else fake.date_between(start_date="-8y", end_date="-1y")
        companies.append({"company_id": f"company_{i}", "company_name": f"{fake.company()} {'Holdings Ltd' if shell else 'Pvt Ltd'}", "registration_number": fake.bothify("REG-####-??"), "jurisdiction": jurisdiction, "incorporation_date": str(incorp), "registered_address": address, "status": "active", "is_shell": shell, "director_id": director})

    # Circular ownership structures.
    for start in (1, 4, 7):
        ids = [f"company_{start}", f"company_{start + 1}", f"company_{start + 2}"]
        for src, dst in zip(ids, ids[1:] + ids[:1]):
            ownership.append({"from_id": src, "from_type": "Company", "to_id": dst, "to_type": "Company", "percentage": 35, "valid_from": str(base_date), "valid_to": "", "relationship_type": "OWNS"})

    # Offshore chains and person ownership.
    for i in range(1, 51):
        owner = nominee if i <= 12 else f"person_{randint(2, 20)}"
        ownership.append({"from_id": owner, "from_type": "Person", "to_id": f"company_{i}", "to_type": "Company", "percentage": randint(25, 100), "valid_from": companies[i - 1]["incorporation_date"], "valid_to": "", "relationship_type": "OWNS"})
    for i in range(13, 30):
        ownership.append({"from_id": f"company_{i}", "from_type": "Company", "to_id": f"company_{i + 1}", "to_type": "Company", "percentage": randint(20, 80), "valid_from": companies[i - 1]["incorporation_date"], "valid_to": "", "relationship_type": "OWNS"})

    while len(ownership) < 100:
        src = f"company_{randint(1, 50)}"
        dst = f"company_{randint(1, 50)}"
        if src == dst:
            continue
        ownership.append({"from_id": src, "from_type": "Company", "to_id": dst, "to_type": "Company", "percentage": randint(10, 49), "valid_from": str(fake.date_between(start_date="-2y", end_date="today")), "valid_to": "", "relationship_type": "OWNS"})

    for i in range(200):
        transactions.append({"from_id": f"company_{randint(1, 50)}", "to_id": f"company_{randint(1, 50)}", "amount": round(uniform(50000, 50000000), 2), "currency": "INR", "date": str(fake.date_between(start_date="-2y", end_date="today")), "frequency": choice(["monthly", "quarterly", "one-off"]), "transaction_type": choice(["consulting", "loan", "royalty", "services"])})

    paths = {
        "companies": out / "synthetic_companies.csv",
        "persons": out / "synthetic_persons.csv",
        "ownership": out / "synthetic_ownership.csv",
        "transactions": out / "synthetic_transactions.csv",
    }
    pd.DataFrame(companies).to_csv(paths["companies"], index=False)
    pd.DataFrame(persons).to_csv(paths["persons"], index=False)
    pd.DataFrame(ownership).to_csv(paths["ownership"], index=False)
    pd.DataFrame(transactions).to_csv(paths["transactions"], index=False)
    return paths


if __name__ == "__main__":
    for name, path in generate().items():
        print(f"{name}: {path}")
