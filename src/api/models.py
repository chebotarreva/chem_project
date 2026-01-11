from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class MoleculeBase(BaseModel):
    smiles: str = Field(..., min_length=1, max_length=1000, description="SMILES строка молекулы")
    name: Optional[str] = Field(None, max_length=255, description="Название молекулы")

    @field_validator("smiles")
    @classmethod
    def validate_smiles(cls, v: str) -> str:
        """Валидация SMILES строки"""
        if not v or v.isspace():
            raise ValueError("SMILES не может быть пустым")
        return v


class MoleculeCreate(MoleculeBase):
    id: int = Field(..., ge=1, description="Уникальный идентификатор молекулы")


class MoleculeResponse(MoleculeCreate):
    # Критически важно для Pydantic V2
    model_config = {"from_attributes": True}  # Заменяет orm_mode=True из V1


class SearchRequest(BaseModel):
    substructure: str = Field(..., description="SMILES субструктуры для поиска")


class MoleculesList(BaseModel):
    molecules: List[MoleculeResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
