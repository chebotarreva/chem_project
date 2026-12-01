import os

import requests

API_URL = os.getenv("MOLECULES_API_URL", "http://localhost/api/molecules/")

MOLECULES = [
    {"name": "метанол", "smiles": "CO"},
    {"name": "формальдегид", "smiles": "C=O"},
    {"name": "ацетон", "smiles": "CC(=O)C"},
    {"name": "анилин", "smiles": "c1ccc(cc1)N"},
    {"name": "фенол", "smiles": "c1ccccc1O"},
    {"name": "толуол", "smiles": "Cc1ccccc1"},
    {"name": "нитробензол", "smiles": "c1ccc(cc1)[N+](=O)[O-]"},
    {"name": "бензойная кислота", "smiles": "c1ccc(cc1)C(=O)O"},
    {"name": "салициловая кислота", "smiles": "c1ccc(c(c1)C(=O)O)O"},
    {"name": "кофеин", "smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"},
    {"name": "никотин", "smiles": "CN1CCC[C@H]1c2cccnc2"},
    {"name": "глюкоза", "smiles": "C(C1C(C(C(C(O1)O)O)O)O)O"},
    {"name": "сахароза", "smiles": "C(C1C(C(C(C(O1)OC2(C(C(C(O2)CO)O)O)CO)O)O)O)O"},
    {"name": "аскорбиновая кислота", "smiles": "C(C(C1C(=C(C(=O)O1)O)O)O)O"},
    {"name": "лимонная кислота", "smiles": "C(C(=O)O)C(CC(=O)O)(C(=O)O)O"},
    {"name": "морфин", "smiles": "CN1CCC23C4C1CC5=C2C(=C(C=C5)O)OC3C(C=C4)O"},
    {"name": "пенициллин G", "smiles": "CC1(C(N2C(S1)C(C2=O)NC(=O)CC3=CC=CC=C3)C(=O)O)C"},
    {"name": "тетрациклин", "smiles": "CN(C)C1C(=O)C(C(C(C(C1(C(=O)C(=C(C2=C(C=CC=C2O)O)O)O)O)O)(C)O)O)N(C)C"},
    {"name": "DDT", "smiles": "ClC(Cl)(Cl)C(C1=CC=C(C=C1)Cl)C2=CC=C(C=C2)Cl"},
    {"name": "бензодиазепин", "smiles": "c1ccc2c(c1)C(=NCCN2)c3ccccc3"},
]


def add_molecules():
    added = 0
    errors = 0

    for mol in MOLECULES:
        try:
            response = requests.post(API_URL, json=mol, timeout=10)
            if response.status_code == 201:
                data = response.json()
                print(f"✓ {mol['name']} (ID: {data['id']})")
                added += 1
            else:
                print(f"✗ {mol['name']}: ошибка {response.status_code} - {response.text[:100]}")
                errors += 1

        except (requests.RequestException, ValueError, KeyError) as error:
            print(f"✗ {mol['name']}: {str(error)[:100]}")
            errors += 1

    print(f"\nитог: добавлено {added}, ошибок {errors}")
    return errors == 0


if __name__ == "__main__":
    print("добавляем молекулы в базу данных...\n")
    raise SystemExit(0 if add_molecules() else 1)