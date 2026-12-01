import pytest

from src.main import substructure_search, validate_smiles


@pytest.mark.parametrize("smiles", ["CCO", "c1ccccc1"])
def test_valid_smiles(smiles):
    assert validate_smiles(smiles)


@pytest.mark.parametrize("smiles", ["XYZ", "", "  "])
def test_invalid_smiles(smiles):
    assert not validate_smiles(smiles)


def test_substructure_search():
    molecules = ["CCO", "c1ccccc1", "Cc1ccccc1", "CC(=O)O", "XYZ"]
    assert substructure_search(molecules, "c1ccccc1") == ["c1ccccc1", "Cc1ccccc1"]


def test_empty_substructure():
    with pytest.raises(ValueError, match="некорректный SMILES"):
        substructure_search(["CCO"], "")
