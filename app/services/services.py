from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError, NotFoundError
from app.models.entities import (
    Cliente,
    Filial,
    Locacao,
    LocacaoHistorico,
    Manutencao,
    StatusLocacao,
    StatusManutencao,
    StatusVeiculo,
    Veiculo,
)
from app.repositories.repositories import (
    ClienteRepository,
    FilialRepository,
    LocacaoRepository,
    ManutencaoRepository,
    VeiculoRepository,
)
from app.schemas.schemas import (
    ClienteCreate,
    FilialCreate,
    LocacaoCreate,
    ManutencaoCreate,
    VeiculoCreate,
)

LOCACAO_TRANSITIONS: dict[StatusLocacao, set[StatusLocacao]] = {
    StatusLocacao.RASCUNHO: {StatusLocacao.CONFIRMADA, StatusLocacao.CANCELADA},
    StatusLocacao.CONFIRMADA: {StatusLocacao.EM_ANDAMENTO, StatusLocacao.CANCELADA},
    StatusLocacao.EM_ANDAMENTO: {StatusLocacao.CONCLUIDA},
    StatusLocacao.CONCLUIDA: set(),
    StatusLocacao.CANCELADA: set(),
}


def calcular_valor_total(diaria: Decimal, data_inicio: date, data_fim: date) -> Decimal:
    dias = (data_fim - data_inicio).days + 1
    if dias <= 0:
        raise BusinessError(
            "INVALID_RENTAL_PERIOD",
            "Período de locação inválido para cálculo do valor total.",
            details={"dias": dias},
        )
    return diaria * dias


class FilialService:
    def __init__(self, db: Session) -> None:
        self.repo = FilialRepository(db)

    def criar(self, data: FilialCreate) -> Filial:
        filial = Filial(**data.model_dump())
        return self.repo.create(filial)

    def obter(self, filial_id: int) -> Filial:
        filial = self.repo.get_by_id(filial_id)
        if not filial:
            raise NotFoundError("FILIAL_NOT_FOUND", "Filial não encontrada.")
        return filial


class ClienteService:
    def __init__(self, db: Session) -> None:
        self.repo = ClienteRepository(db)

    def criar(self, data: ClienteCreate) -> Cliente:
        if self.repo.get_by_cpf(data.cpf):
            raise BusinessError(
                "CPF_ALREADY_EXISTS",
                "Já existe um cliente cadastrado com este CPF.",
                details={"cpf": data.cpf},
            )
        cliente = Cliente(**data.model_dump())
        return self.repo.create(cliente)

    def obter(self, cliente_id: int) -> Cliente:
        cliente = self.repo.get_by_id(cliente_id)
        if not cliente:
            raise NotFoundError("CLIENTE_NOT_FOUND", "Cliente não encontrado.")
        return cliente

    def excluir(self, cliente_id: int) -> None:
        cliente = self.obter(cliente_id)
        if self.repo.has_active_rentals(cliente.id):
            raise BusinessError(
                "CLIENTE_HAS_ACTIVE_RENTALS",
                "Não é possível excluir cliente com locações ativas.",
                details={"cliente_id": cliente_id},
            )
        self.repo.delete(cliente)


class VeiculoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = VeiculoRepository(db)
        self.filial_repo = FilialRepository(db)

    def criar(self, data: VeiculoCreate) -> Veiculo:
        if not self.filial_repo.get_by_id(data.filial_id):
            raise NotFoundError("FILIAL_NOT_FOUND", "Filial não encontrada.")
        if self.repo.get_by_placa(data.placa):
            raise BusinessError(
                "PLACA_ALREADY_EXISTS",
                "Já existe um veículo cadastrado com esta placa.",
                details={"placa": data.placa},
            )
        veiculo = Veiculo(**data.model_dump(), status=StatusVeiculo.DISPONIVEL)
        return self.repo.create(veiculo)

    def obter(self, veiculo_id: int) -> Veiculo:
        veiculo = self.repo.get_by_id(veiculo_id)
        if not veiculo:
            raise NotFoundError("VEHICLE_NOT_FOUND", "Veículo não encontrado.")
        return veiculo

    def listar(
        self,
        status: StatusVeiculo | None = None,
        categoria: str | None = None,
        filial_id: int | None = None,
    ) -> list[Veiculo]:
        return self.repo.list_filtered(status=status, categoria=categoria, filial_id=filial_id)


class LocacaoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = LocacaoRepository(db)
        self.cliente_repo = ClienteRepository(db)
        self.veiculo_repo = VeiculoRepository(db)
        self.filial_repo = FilialRepository(db)
        self.manutencao_repo = ManutencaoRepository(db)

    def _registrar_historico(
        self,
        locacao: Locacao,
        status_anterior: StatusLocacao | None,
        status_novo: StatusLocacao,
        observacao: str | None = None,
    ) -> None:
        self.repo.add_historico(
            LocacaoHistorico(
                locacao_id=locacao.id,
                status_anterior=status_anterior.value if status_anterior else None,
                status_novo=status_novo.value,
                observacao=observacao,
            )
        )

    def criar(self, data: LocacaoCreate) -> Locacao:
        if not self.cliente_repo.get_by_id(data.cliente_id):
            raise NotFoundError("CLIENTE_NOT_FOUND", "Cliente não encontrado.")
        veiculo = self.veiculo_repo.get_by_id(data.veiculo_id)
        if not veiculo:
            raise NotFoundError("VEHICLE_NOT_FOUND", "Veículo não encontrado.")
        if not self.filial_repo.get_by_id(data.filial_retirada_id):
            raise NotFoundError("FILIAL_NOT_FOUND", "Filial de retirada não encontrada.")

        if veiculo.status == StatusVeiculo.INATIVO:
            raise BusinessError(
                "VEHICLE_INACTIVE",
                "Veículo inativo não pode ser locado.",
                details={"veiculo_id": veiculo.id, "status": veiculo.status.value},
            )

        if veiculo.status == StatusVeiculo.EM_MANUTENCAO:
            raise BusinessError(
                "VEHICLE_IN_MAINTENANCE",
                "Veículo em manutenção não pode ser locado.",
                details={"veiculo_id": veiculo.id},
            )

        if self.manutencao_repo.has_overlap(
            veiculo.id, data.data_inicio, data.data_fim
        ):
            raise BusinessError(
                "MAINTENANCE_CONFLICT",
                "Existe manutenção agendada que conflita com o período solicitado.",
                details={
                    "veiculo_id": veiculo.id,
                    "periodo": {
                        "inicio": data.data_inicio.isoformat(),
                        "fim": data.data_fim.isoformat(),
                    },
                },
            )

        valor_total = calcular_valor_total(veiculo.diaria, data.data_inicio, data.data_fim)

        locacao = Locacao(
            **data.model_dump(),
            status=StatusLocacao.RASCUNHO,
            valor_total=valor_total,
        )
        locacao = self.repo.create(locacao)
        self._registrar_historico(locacao, None, StatusLocacao.RASCUNHO)
        self.db.commit()
        return locacao

    def obter(self, locacao_id: int) -> Locacao:
        locacao = self.repo.get_by_id(locacao_id)
        if not locacao:
            raise NotFoundError("RENTAL_NOT_FOUND", "Locação não encontrada.")
        return locacao

    def listar(
        self,
        limit: int,
        offset: int,
        status: StatusLocacao | None = None,
        cliente_id: int | None = None,
        veiculo_id: int | None = None,
    ) -> tuple[list[Locacao], int]:
        return self.repo.list_paginated(
            limit=limit,
            offset=offset,
            status=status,
            cliente_id=cliente_id,
            veiculo_id=veiculo_id,
        )

    def transicionar(
        self,
        locacao_id: int,
        novo_status: StatusLocacao,
        observacao: str | None = None,
        filial_devolucao_id: int | None = None,
    ) -> Locacao:
        locacao = self.obter(locacao_id)
        status_atual = locacao.status

        if novo_status not in LOCACAO_TRANSITIONS.get(status_atual, set()):
            raise BusinessError(
                "INVALID_STATUS_TRANSITION",
                f"Transição de '{status_atual.value}' para '{novo_status.value}' não é permitida.",
                details={
                    "status_atual": status_atual.value,
                    "status_solicitado": novo_status.value,
                    "transicoes_permitidas": [
                        s.value for s in LOCACAO_TRANSITIONS.get(status_atual, set())
                    ],
                },
            )

        if novo_status == StatusLocacao.CONFIRMADA:
            self._validar_confirmacao(locacao)
        elif novo_status == StatusLocacao.EM_ANDAMENTO:
            self._validar_inicio(locacao)
        elif novo_status == StatusLocacao.CONCLUIDA:
            self._validar_conclusao(locacao, filial_devolucao_id)
        elif novo_status == StatusLocacao.CANCELADA:
            self._validar_cancelamento(locacao)

        veiculo = self.veiculo_repo.get_by_id(locacao.veiculo_id)
        if not veiculo:
            raise NotFoundError("VEHICLE_NOT_FOUND", "Veículo não encontrado.")

        if novo_status == StatusLocacao.CONFIRMADA:
            veiculo.status = StatusVeiculo.ALUGADO
        elif novo_status in {StatusLocacao.CONCLUIDA, StatusLocacao.CANCELADA}:
            if status_atual != StatusLocacao.RASCUNHO:
                veiculo.status = StatusVeiculo.DISPONIVEL

        locacao.status = novo_status
        self._registrar_historico(locacao, status_atual, novo_status, observacao)
        self.veiculo_repo.update(veiculo)
        return self.repo.update(locacao)

    def _validar_confirmacao(self, locacao: Locacao) -> None:
        conflito = self.repo.has_overlap(
            locacao.veiculo_id,
            locacao.data_inicio,
            locacao.data_fim,
            exclude_locacao_id=locacao.id,
        )
        if conflito:
            raise BusinessError(
                "RENTAL_CONFLICT",
                "Já existe uma locação confirmada para este veículo no período solicitado.",
                details={
                    "conflicting_rental_id": conflito.id,
                    "period": {
                        "start": locacao.data_inicio.isoformat(),
                        "end": locacao.data_fim.isoformat(),
                    },
                },
            )

        veiculo = self.veiculo_repo.get_by_id(locacao.veiculo_id)
        if veiculo and veiculo.status not in {
            StatusVeiculo.DISPONIVEL,
            StatusVeiculo.ALUGADO,
        }:
            raise BusinessError(
                "VEHICLE_UNAVAILABLE",
                "Veículo indisponível para confirmação da locação.",
                details={"veiculo_id": locacao.veiculo_id, "status": veiculo.status.value},
            )

    def _validar_inicio(self, locacao: Locacao) -> None:
        hoje = date.today()
        if locacao.data_inicio > hoje:
            raise BusinessError(
                "RENTAL_NOT_STARTED_YET",
                "A locação só pode ser iniciada na data de início ou após.",
                details={
                    "data_inicio": locacao.data_inicio.isoformat(),
                    "data_atual": hoje.isoformat(),
                },
            )

    def _validar_conclusao(
        self, locacao: Locacao, filial_devolucao_id: int | None
    ) -> None:
        if not filial_devolucao_id:
            raise BusinessError(
                "RETURN_BRANCH_REQUIRED",
                "Filial de devolução é obrigatória para concluir a locação.",
            )
        if not self.filial_repo.get_by_id(filial_devolucao_id):
            raise NotFoundError("FILIAL_NOT_FOUND", "Filial de devolução não encontrada.")
        locacao.filial_devolucao_id = filial_devolucao_id

    def _validar_cancelamento(self, locacao: Locacao) -> None:
        if locacao.status == StatusLocacao.EM_ANDAMENTO:
            raise BusinessError(
                "CANNOT_CANCEL_ACTIVE_RENTAL",
                "Locação em andamento não pode ser cancelada. Conclua a devolução.",
                details={"locacao_id": locacao.id, "status": locacao.status.value},
            )


class ManutencaoService:
    def __init__(self, db: Session) -> None:
        self.repo = ManutencaoRepository(db)
        self.veiculo_repo = VeiculoRepository(db)
        self.locacao_repo = LocacaoRepository(db)

    def criar(self, data: ManutencaoCreate) -> Manutencao:
        veiculo = self.veiculo_repo.get_by_id(data.veiculo_id)
        if not veiculo:
            raise NotFoundError("VEHICLE_NOT_FOUND", "Veículo não encontrado.")

        if veiculo.status == StatusVeiculo.ALUGADO:
            raise BusinessError(
                "VEHICLE_CURRENTLY_RENTED",
                "Veículo alugado não pode entrar em manutenção.",
                details={"veiculo_id": veiculo.id},
            )

        conflito = self.locacao_repo.has_overlap(
            veiculo.id, data.data_inicio, data.data_fim_prevista
        )
        if conflito:
            raise BusinessError(
                "RENTAL_CONFLICT",
                "Existe locação confirmada que conflita com o período de manutenção.",
                details={"conflicting_rental_id": conflito.id},
            )

        manutencao = Manutencao(**data.model_dump())
        manutencao = self.repo.create(manutencao)

        veiculo.status = StatusVeiculo.EM_MANUTENCAO
        self.veiculo_repo.update(veiculo)
        return manutencao

    def concluir(self, manutencao_id: int) -> Manutencao:
        manutencao = self.repo.db.get(Manutencao, manutencao_id)
        if not manutencao:
            raise NotFoundError("MAINTENANCE_NOT_FOUND", "Manutenção não encontrada.")

        if manutencao.status in {StatusManutencao.CONCLUIDA, StatusManutencao.CANCELADA}:
            raise BusinessError(
                "MAINTENANCE_TERMINAL_STATE",
                "Manutenção em estado terminal não pode ser alterada.",
                details={"status": manutencao.status.value},
            )

        manutencao.status = StatusManutencao.CONCLUIDA
        manutencao.data_fim_real = date.today()

        veiculo = self.veiculo_repo.get_by_id(manutencao.veiculo_id)
        if veiculo:
            ativa = self.repo.get_active_for_vehicle(veiculo.id)
            if not ativa or ativa.id == manutencao.id:
                veiculo.status = StatusVeiculo.DISPONIVEL
                self.veiculo_repo.update(veiculo)

        self.repo.db.commit()
        self.repo.db.refresh(manutencao)
        return manutencao
