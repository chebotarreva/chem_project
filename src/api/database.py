from sqlalchemy.orm import Session

from src.api.models import MoleculeCreate, MoleculeResponse
from src.db.models import Molecule
from src.main import substructure_search


class DatabaseManager:
    def __init__(self, db: Session):
        self.db = db

    def create_molecule(self, molecule: MoleculeCreate) -> Molecule:
        row = Molecule(smiles=molecule.smiles, name=molecule.name)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def get_molecule_by_id(self, molecule_id: int) -> Molecule | None:
        return self.db.get(Molecule, molecule_id)

    def _molecules(self, search: str | None = None):
        query = self.db.query(Molecule)
        if search:
            pattern = f"%{search}%"
            query = query.filter(Molecule.name.ilike(pattern) | Molecule.smiles.ilike(pattern))
        return query

    def get_all_molecules(
        self, skip: int = 0, limit: int | None = 10, search: str | None = None
    ) -> list[Molecule]:
        return self._molecules(search).order_by(Molecule.id).offset(skip).limit(limit).all()

    def count_molecules(self, search: str | None = None) -> int:
        return self._molecules(search).count()

    def update_molecule(self, molecule_id: int, molecule: MoleculeCreate) -> Molecule | None:
        row = self.get_molecule_by_id(molecule_id)
        if row is None:
            return None

        row.smiles = molecule.smiles
        if molecule.name is not None:
            row.name = molecule.name
        self.db.commit()
        self.db.refresh(row)
        return row

    def delete_molecule(self, molecule_id: int) -> bool:
        row = self.get_molecule_by_id(molecule_id)
        if row is None:
            return False

        self.db.delete(row)
        self.db.commit()
        return True


def find_molecules(molecules: list[Molecule], substructure: str) -> list[dict]:
    smiles = [molecule.smiles for molecule in molecules]
    matches = set(substructure_search(smiles, substructure))
    return [
        MoleculeResponse.model_validate(molecule).model_dump()
        for molecule in molecules
        if molecule.smiles in matches
    ]
