from pydantic import BaseModel, ConfigDict, Field, field_validator


class MoleculeCreate(BaseModel):
    smiles: str = Field(min_length=1, max_length=1000, description="строка SMILES молекулы")
    name: str | None = Field(default=None, max_length=255, description="название молекулы")

    @field_validator("smiles")
    @classmethod
    def check_smiles(cls, smiles: str) -> str:
        if not smiles.strip():
            raise ValueError("строка SMILES не может быть пустой")
        return smiles


class MoleculeResponse(MoleculeCreate):
    id: int = Field(description="идентификатор молекулы")
    model_config = ConfigDict(from_attributes=True)


class SearchRequest(BaseModel):
    substructure: str = Field(description="строка SMILES субструктуры")


class MoleculesList(BaseModel):
    molecules: list[MoleculeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
