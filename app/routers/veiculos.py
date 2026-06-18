from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.models.entities import StatusVeiculo
from app.schemas.schemas import VeiculoCreate, VeiculoResponse
from app.services.services import VeiculoService

router = APIRouter(prefix="/veiculos", tags=["Veículos"])


@router.post("", response_model=VeiculoResponse, status_code=status.HTTP_201_CREATED)
def criar_veiculo(data: VeiculoCreate, db: Session = Depends(get_db)) -> VeiculoResponse:
    return VeiculoService(db).criar(data)


@router.get("", response_model=list[VeiculoResponse])
def listar_veiculos(
    status: StatusVeiculo | None = Query(default=None),
    categoria: str | None = Query(default=None),
    filial_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[VeiculoResponse]:
    return VeiculoService(db).listar(status=status, categoria=categoria, filial_id=filial_id)


@router.get("/{veiculo_id}", response_model=VeiculoResponse)
def obter_veiculo(veiculo_id: int, db: Session = Depends(get_db)) -> VeiculoResponse:
    return VeiculoService(db).obter(veiculo_id)
