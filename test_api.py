from src.api.main import app
from src.api.models import MoleculeCreate


if __name__ == "__main__":
    print(f"приложение импортировано: {app.title}")
    molecule = MoleculeCreate(smiles="c1ccccc1", name="бензол")
    print(f"модель создана: {molecule}")
