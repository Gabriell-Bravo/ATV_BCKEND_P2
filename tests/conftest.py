import os

# Variáveis obrigatórias para testes — definidas antes de importar a aplicação.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-secret-key-only-for-pytest-32chars!!")
os.environ.setdefault("ENVIRONMENT", "test")

from collections.abc import Generator
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite://",
)


@pytest.fixture
def db_engine():
    if TEST_DATABASE_URL.startswith("sqlite"):
        engine = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(db_engine) -> Generator[Session, None, None]:
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def filial(client: TestClient) -> dict:
    response = client.post(
        "/filiais",
        json={
            "nome": "Centro SP",
            "cidade": "São Paulo",
            "endereco": "Av. Paulista, 1000",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def filial_devolucao(client: TestClient) -> dict:
    response = client.post(
        "/filiais",
        json={
            "nome": "Aeroporto GRU",
            "cidade": "Guarulhos",
            "endereco": "Rod. Hélio Smidt, s/n",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def cliente(client: TestClient) -> dict:
    response = client.post(
        "/clientes",
        json={
            "nome": "Maria Silva",
            "cpf": "12345678901",
            "email": "maria@email.com",
            "telefone": "11999990000",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def veiculo(client: TestClient, filial: dict) -> dict:
    response = client.post(
        "/veiculos",
        json={
            "placa": "ABC1D23",
            "marca": "Volkswagen",
            "modelo": "Gol",
            "categoria": "economico",
            "diaria": "120.00",
            "quilometragem": 15000,
            "filial_id": filial["id"],
        },
    )
    assert response.status_code == 201
    return response.json()


def criar_locacao(
    client: TestClient,
    cliente_id: int,
    veiculo_id: int,
    filial_id: int,
    inicio: date | None = None,
    fim: date | None = None,
) -> dict:
    inicio = inicio or date.today() + timedelta(days=1)
    fim = fim or inicio + timedelta(days=3)
    response = client.post(
        "/locacoes",
        json={
            "cliente_id": cliente_id,
            "veiculo_id": veiculo_id,
            "filial_retirada_id": filial_id,
            "data_inicio": inicio.isoformat(),
            "data_fim": fim.isoformat(),
        },
    )
    assert response.status_code == 201
    return response.json()
