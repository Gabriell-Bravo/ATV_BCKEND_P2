import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class StatusVeiculo(str, enum.Enum):
    DISPONIVEL = "disponivel"
    ALUGADO = "alugado"
    EM_MANUTENCAO = "em_manutencao"
    INATIVO = "inativo"


class StatusLocacao(str, enum.Enum):
    RASCUNHO = "rascunho"
    CONFIRMADA = "confirmada"
    EM_ANDAMENTO = "em_andamento"
    CONCLUIDA = "concluida"
    CANCELADA = "cancelada"


class StatusManutencao(str, enum.Enum):
    AGENDADA = "agendada"
    EM_EXECUCAO = "em_execucao"
    CONCLUIDA = "concluida"
    CANCELADA = "cancelada"


class Filial(Base):
    __tablename__ = "filiais"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    cidade: Mapped[str] = mapped_column(String(80), nullable=False)
    endereco: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    veiculos: Mapped[list["Veiculo"]] = relationship(back_populates="filial")
    locacoes_retirada: Mapped[list["Locacao"]] = relationship(
        back_populates="filial_retirada",
        foreign_keys="Locacao.filial_retirada_id",
    )


class Cliente(Base):
    __tablename__ = "clientes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    cpf: Mapped[str] = mapped_column(String(11), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    telefone: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    locacoes: Mapped[list["Locacao"]] = relationship(back_populates="cliente")


class Veiculo(Base):
    __tablename__ = "veiculos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    placa: Mapped[str] = mapped_column(String(8), unique=True, nullable=False, index=True)
    marca: Mapped[str] = mapped_column(String(60), nullable=False)
    modelo: Mapped[str] = mapped_column(String(80), nullable=False)
    categoria: Mapped[str] = mapped_column(String(40), nullable=False)
    diaria: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    quilometragem: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    filial_id: Mapped[int] = mapped_column(ForeignKey("filiais.id"), nullable=False)
    status: Mapped[StatusVeiculo] = mapped_column(
        Enum(StatusVeiculo, name="status_veiculo"),
        nullable=False,
        default=StatusVeiculo.DISPONIVEL,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    filial: Mapped["Filial"] = relationship(back_populates="veiculos")
    locacoes: Mapped[list["Locacao"]] = relationship(back_populates="veiculo")
    manutencoes: Mapped[list["Manutencao"]] = relationship(back_populates="veiculo")


class Locacao(Base):
    __tablename__ = "locacoes"
    __table_args__ = (
        Index("ix_locacoes_veiculo_periodo", "veiculo_id", "data_inicio", "data_fim"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), nullable=False)
    veiculo_id: Mapped[int] = mapped_column(ForeignKey("veiculos.id"), nullable=False)
    filial_retirada_id: Mapped[int] = mapped_column(
        ForeignKey("filiais.id"), nullable=False
    )
    filial_devolucao_id: Mapped[int | None] = mapped_column(
        ForeignKey("filiais.id"), nullable=True
    )
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[StatusLocacao] = mapped_column(
        Enum(StatusLocacao, name="status_locacao"),
        nullable=False,
        default=StatusLocacao.RASCUNHO,
    )
    valor_total: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    cliente: Mapped["Cliente"] = relationship(back_populates="locacoes")
    veiculo: Mapped["Veiculo"] = relationship(back_populates="locacoes")
    filial_retirada: Mapped["Filial"] = relationship(
        back_populates="locacoes_retirada",
        foreign_keys=[filial_retirada_id],
    )
    historico: Mapped[list["LocacaoHistorico"]] = relationship(back_populates="locacao")


class Manutencao(Base):
    __tablename__ = "manutencoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    veiculo_id: Mapped[int] = mapped_column(ForeignKey("veiculos.id"), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim_prevista: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim_real: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[StatusManutencao] = mapped_column(
        Enum(StatusManutencao, name="status_manutencao"),
        nullable=False,
        default=StatusManutencao.AGENDADA,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    veiculo: Mapped["Veiculo"] = relationship(back_populates="manutencoes")


class LocacaoHistorico(Base):
    __tablename__ = "locacao_historico"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    locacao_id: Mapped[int] = mapped_column(ForeignKey("locacoes.id"), nullable=False)
    status_anterior: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status_novo: Mapped[str] = mapped_column(String(30), nullable=False)
    observacao: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    locacao: Mapped["Locacao"] = relationship(back_populates="historico")
