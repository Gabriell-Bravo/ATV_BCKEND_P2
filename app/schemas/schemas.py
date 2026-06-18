from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.entities import StatusLocacao, StatusManutencao, StatusVeiculo


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class FilialCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    cidade: str = Field(min_length=2, max_length=80)
    endereco: str = Field(min_length=5, max_length=255)


class FilialResponse(FilialCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class ClienteCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    cpf: str = Field(min_length=11, max_length=11)
    email: EmailStr
    telefone: str = Field(min_length=8, max_length=20)

    @field_validator("cpf")
    @classmethod
    def validar_cpf(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("CPF deve conter apenas dígitos")
        return value


class ClienteResponse(ClienteCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class VeiculoCreate(BaseModel):
    placa: str = Field(min_length=7, max_length=8)
    marca: str = Field(min_length=2, max_length=60)
    modelo: str = Field(min_length=2, max_length=80)
    categoria: str = Field(min_length=2, max_length=40)
    diaria: Decimal = Field(gt=0)
    quilometragem: int = Field(ge=0, default=0)
    filial_id: int


class VeiculoResponse(VeiculoCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: StatusVeiculo
    created_at: datetime


class LocacaoCreate(BaseModel):
    cliente_id: int
    veiculo_id: int
    filial_retirada_id: int
    data_inicio: date
    data_fim: date

    @model_validator(mode="after")
    def validar_periodo(self) -> "LocacaoCreate":
        if self.data_fim < self.data_inicio:
            raise ValueError("data_fim deve ser igual ou posterior a data_inicio")
        return self


class LocacaoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    veiculo_id: int
    filial_retirada_id: int
    filial_devolucao_id: int | None
    data_inicio: date
    data_fim: date
    status: StatusLocacao
    valor_total: Decimal | None
    created_at: datetime
    updated_at: datetime


class LocacaoTransicaoRequest(BaseModel):
    observacao: str | None = None


class ManutencaoCreate(BaseModel):
    veiculo_id: int
    descricao: str = Field(min_length=5)
    data_inicio: date
    data_fim_prevista: date

    @model_validator(mode="after")
    def validar_periodo(self) -> "ManutencaoCreate":
        if self.data_fim_prevista < self.data_inicio:
            raise ValueError("data_fim_prevista deve ser igual ou posterior a data_inicio")
        return self


class ManutencaoResponse(ManutencaoCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: StatusManutencao
    data_fim_real: date | None
    created_at: datetime


class PaginatedResponse(BaseModel):
    items: list[LocacaoResponse]
    total: int
    limit: int
    offset: int
