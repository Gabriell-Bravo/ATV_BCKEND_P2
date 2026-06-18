from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.schemas.schemas import ManutencaoCreate, ManutencaoResponse
from app.services.services import ManutencaoService

router = APIRouter(prefix="/manutencoes", tags=["Manutenções"])


@router.post("", response_model=ManutencaoResponse, status_code=status.HTTP_201_CREATED)
def criar_manutencao(
    data: ManutencaoCreate, db: Session = Depends(get_db)
) -> ManutencaoResponse:
    return ManutencaoService(db).criar(data)


@router.post("/{manutencao_id}/concluir", response_model=ManutencaoResponse)
def concluir_manutencao(
    manutencao_id: int, db: Session = Depends(get_db)
) -> ManutencaoResponse:
    return ManutencaoService(db).concluir(manutencao_id)
