from rdkit import Chem


def substructure_search(molecules: list[str], substructure: str) -> list[str]:
    query = Chem.MolFromSmiles(substructure) if substructure.strip() else None
    if query is None:
        raise ValueError(f"некорректный SMILES субструктуры: {substructure}")

    results = []
    for smiles in molecules:
        molecule = Chem.MolFromSmiles(smiles)
        if molecule is None:
            print(f"пропускаем некорректный SMILES: {smiles}")
            continue
        if molecule.HasSubstructMatch(query):
            results.append(smiles)

    return results


def validate_smiles(smiles: str) -> bool:
    return bool(smiles.strip()) and Chem.MolFromSmiles(smiles) is not None
