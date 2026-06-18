from datetime import date

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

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


class FilialRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, filial: Filial) -> Filial:
        self.db.add(filial)
        self.db.commit()
        self.db.refresh(filial)
        return filial

    def get_by_id(self, filial_id: int) -> Filial | None:
        return self.db.get(Filial, filial_id)


class ClienteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, cliente: Cliente) -> Cliente:
        self.db.add(cliente)
        self.db.commit()
        self.db.refresh(cliente)
        return cliente

    def get_by_id(self, cliente_id: int) -> Cliente | None:
        return self.db.get(Cliente, cliente_id)

    def get_by_cpf(self, cpf: str) -> Cliente | None:
        return self.db.query(Cliente).filter(Cliente.cpf == cpf).first()

    def has_active_rentals(self, cliente_id: int) -> bool:
        active_statuses = [
            StatusLocacao.RASCUNHO,
            StatusLocacao.CONFIRMADA,
            StatusLocacao.EM_ANDAMENTO,
        ]
        count = (
            self.db.query(func.count(Locacao.id))
            .filter(
                Locacao.cliente_id == cliente_id,
                Locacao.status.in_(active_statuses),
            )
            .scalar()
        )
        return bool(count)

    def delete(self, cliente: Cliente) -> None:
        self.db.delete(cliente)
        self.db.commit()


class VeiculoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, veiculo: Veiculo) -> Veiculo:
        self.db.add(veiculo)
        self.db.commit()
        self.db.refresh(veiculo)
        return veiculo

    def get_by_id(self, veiculo_id: int) -> Veiculo | None:
        return self.db.get(Veiculo, veiculo_id)

    def get_by_placa(self, placa: str) -> Veiculo | None:
        return self.db.query(Veiculo).filter(Veiculo.placa == placa).first()

    def list_filtered(
        self,
        status: StatusVeiculo | None = None,
        categoria: str | None = None,
        filial_id: int | None = None,
    ) -> list[Veiculo]:
        query = self.db.query(Veiculo)
        if status:
            query = query.filter(Veiculo.status == status)
        if categoria:
            query = query.filter(Veiculo.categoria.ilike(categoria))
        if filial_id:
            query = query.filter(Veiculo.filial_id == filial_id)
        return query.order_by(Veiculo.id).all()

    def update(self, veiculo: Veiculo) -> Veiculo:
        self.db.commit()
        self.db.refresh(veiculo)
        return veiculo


class LocacaoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, locacao: Locacao) -> Locacao:
        self.db.add(locacao)
        self.db.commit()
        self.db.refresh(locacao)
        return locacao

    def get_by_id(self, locacao_id: int) -> Locacao | None:
        return self.db.get(Locacao, locacao_id)

    def add_historico(self, historico: LocacaoHistorico) -> None:
        self.db.add(historico)

    def update(self, locacao: Locacao) -> Locacao:
        self.db.commit()
        self.db.refresh(locacao)
        return locacao

    def list_paginated(
        self,
        limit: int,
        offset: int,
        status: StatusLocacao | None = None,
        cliente_id: int | None = None,
        veiculo_id: int | None = None,
    ) -> tuple[list[Locacao], int]:
        query = self.db.query(Locacao)
        if status:
            query = query.filter(Locacao.status == status)
        if cliente_id:
            query = query.filter(Locacao.cliente_id == cliente_id)
        if veiculo_id:
            query = query.filter(Locacao.veiculo_id == veiculo_id)

        total = query.count()
        items = (
            query.order_by(Locacao.id.desc()).offset(offset).limit(limit).all()
        )
        return items, total

    def has_overlap(
        self,
        veiculo_id: int,
        data_inicio: date,
        data_fim: date,
        exclude_locacao_id: int | None = None,
    ) -> Locacao | None:
        blocking_statuses = [
            StatusLocacao.CONFIRMADA,
            StatusLocacao.EM_ANDAMENTO,
        ]
        query = self.db.query(Locacao).filter(
            Locacao.veiculo_id == veiculo_id,
            Locacao.status.in_(blocking_statuses),
            Locacao.data_inicio <= data_fim,
            Locacao.data_fim >= data_inicio,
        )
        if exclude_locacao_id:
            query = query.filter(Locacao.id != exclude_locacao_id)
        return query.first()


class ManutencaoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, manutencao: Manutencao) -> Manutencao:
        self.db.add(manutencao)
        self.db.commit()
        self.db.refresh(manutencao)
        return manutencao

    def get_active_for_vehicle(self, veiculo_id: int) -> Manutencao | None:
        active_statuses = [StatusManutencao.AGENDADA, StatusManutencao.EM_EXECUCAO]
        return (
            self.db.query(Manutencao)
            .filter(
                Manutencao.veiculo_id == veiculo_id,
                Manutencao.status.in_(active_statuses),
            )
            .first()
        )

    def has_overlap(
        self,
        veiculo_id: int,
        data_inicio: date,
        data_fim: date,
    ) -> bool:
        active_statuses = [StatusManutencao.AGENDADA, StatusManutencao.EM_EXECUCAO]
        count = (
            self.db.query(func.count(Manutencao.id))
            .filter(
                Manutencao.veiculo_id == veiculo_id,
                Manutencao.status.in_(active_statuses),
                Manutencao.data_inicio <= data_fim,
                or_(
                    Manutencao.data_fim_real.is_(None),
                    Manutencao.data_fim_real >= data_inicio,
                ),
                and_(
                    Manutencao.data_fim_prevista >= data_inicio,
                    Manutencao.data_inicio <= data_fim,
                ),
            )
            .scalar()
        )
        return bool(count)
