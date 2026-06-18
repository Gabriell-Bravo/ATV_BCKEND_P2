from datetime import date, timedelta

from fastapi.testclient import TestClient

from tests.conftest import criar_locacao


def test_criar_locacao_calcula_valor_total(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    inicio = date.today() + timedelta(days=1)
    fim = inicio + timedelta(days=2)
    response = client.post(
        "/locacoes",
        json={
            "cliente_id": cliente["id"],
            "veiculo_id": veiculo["id"],
            "filial_retirada_id": filial["id"],
            "data_inicio": inicio.isoformat(),
            "data_fim": fim.isoformat(),
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "rascunho"
    assert float(data["valor_total"]) == 360.0


def test_locacao_periodo_invalido_retorna_erro(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    response = client.post(
        "/locacoes",
        json={
            "cliente_id": cliente["id"],
            "veiculo_id": veiculo["id"],
            "filial_retirada_id": filial["id"],
            "data_inicio": "2026-06-10",
            "data_fim": "2026-06-05",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_confirmar_locacao_com_sucesso(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"])
    response = client.post(f"/locacoes/{locacao['id']}/confirmar")
    assert response.status_code == 200
    assert response.json()["status"] == "confirmada"


def test_conflito_de_periodo_na_confirmacao(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    inicio = date.today() + timedelta(days=5)
    fim = inicio + timedelta(days=3)
    loc1 = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"], inicio, fim)
    client.post(f"/locacoes/{loc1['id']}/confirmar")

    loc2 = criar_locacao(
        client,
        cliente["id"],
        veiculo["id"],
        filial["id"],
        inicio + timedelta(days=1),
        fim + timedelta(days=1),
    )
    response = client.post(f"/locacoes/{loc2['id']}/confirmar")
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "RENTAL_CONFLICT"
    assert body["message"]
    assert "conflicting_rental_id" in body["details"]
    assert "period" in body["details"]


def test_iniciar_locacao_antes_da_data_falha(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    inicio = date.today() + timedelta(days=5)
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"], inicio)
    client.post(f"/locacoes/{locacao['id']}/confirmar")
    response = client.post(f"/locacoes/{locacao['id']}/iniciar")
    assert response.status_code == 400
    assert response.json()["error"] == "RENTAL_NOT_STARTED_YET"


def test_fluxo_completo_locacao(
    client: TestClient,
    cliente: dict,
    veiculo: dict,
    filial: dict,
    filial_devolucao: dict,
) -> None:
    inicio = date.today()
    fim = inicio + timedelta(days=2)
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"], inicio, fim)
    client.post(f"/locacoes/{locacao['id']}/confirmar")
    client.post(f"/locacoes/{locacao['id']}/iniciar")
    response = client.post(
        f"/locacoes/{locacao['id']}/concluir",
        params={"filial_devolucao_id": filial_devolucao["id"]},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "concluida"


def test_concluir_sem_filial_devolucao_falha(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    inicio = date.today()
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"], inicio)
    client.post(f"/locacoes/{locacao['id']}/confirmar")
    client.post(f"/locacoes/{locacao['id']}/iniciar")
    response = client.post(f"/locacoes/{locacao['id']}/concluir")
    assert response.status_code == 422


def test_cancelar_locacao_em_rascunho(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"])
    response = client.post(f"/locacoes/{locacao['id']}/cancelar")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelada"


def test_transicao_invalida_de_estado_terminal(
    client: TestClient,
    cliente: dict,
    veiculo: dict,
    filial: dict,
    filial_devolucao: dict,
) -> None:
    inicio = date.today()
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"], inicio)
    client.post(f"/locacoes/{locacao['id']}/confirmar")
    client.post(f"/locacoes/{locacao['id']}/iniciar")
    client.post(
        f"/locacoes/{locacao['id']}/concluir",
        params={"filial_devolucao_id": filial_devolucao["id"]},
    )
    response = client.post(f"/locacoes/{locacao['id']}/cancelar")
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "INVALID_STATUS_TRANSITION"
    assert "transicoes_permitidas" in body["details"]


def test_cpf_duplicado(client: TestClient, cliente: dict) -> None:
    response = client.post(
        "/clientes",
        json={
            "nome": "Outro Cliente",
            "cpf": cliente["cpf"],
            "email": "outro@email.com",
            "telefone": "11988887777",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"] == "CPF_ALREADY_EXISTS"


def test_veiculo_em_manutencao_nao_pode_ser_locado(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    inicio = date.today() + timedelta(days=10)
    fim = inicio + timedelta(days=5)
    client.post(
        "/manutencoes",
        json={
            "veiculo_id": veiculo["id"],
            "descricao": "Revisão geral do motor",
            "data_inicio": inicio.isoformat(),
            "data_fim_prevista": fim.isoformat(),
        },
    )
    response = client.post(
        "/locacoes",
        json={
            "cliente_id": cliente["id"],
            "veiculo_id": veiculo["id"],
            "filial_retirada_id": filial["id"],
            "data_inicio": inicio.isoformat(),
            "data_fim": (inicio + timedelta(days=2)).isoformat(),
        },
    )
    assert response.status_code == 400
    assert response.json()["error"] == "VEHICLE_IN_MAINTENANCE"


def test_manutencao_em_veiculo_alugado_falha(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    inicio = date.today()
    locacao = criar_locacao(client, cliente["id"], veiculo["id"], filial["id"], inicio)
    client.post(f"/locacoes/{locacao['id']}/confirmar")
    client.post(f"/locacoes/{locacao['id']}/iniciar")

    response = client.post(
        "/manutencoes",
        json={
            "veiculo_id": veiculo["id"],
            "descricao": "Troca de óleo durante locação",
            "data_inicio": inicio.isoformat(),
            "data_fim_prevista": (inicio + timedelta(days=2)).isoformat(),
        },
    )
    assert response.status_code == 400
    assert response.json()["error"] == "VEHICLE_CURRENTLY_RENTED"


def test_excluir_cliente_com_locacao_ativa_falha(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    criar_locacao(client, cliente["id"], veiculo["id"], filial["id"])
    response = client.delete(f"/clientes/{cliente['id']}")
    assert response.status_code == 400
    assert response.json()["error"] == "CLIENTE_HAS_ACTIVE_RENTALS"


def test_listar_locacoes_com_paginacao(
    client: TestClient, cliente: dict, veiculo: dict, filial: dict
) -> None:
    criar_locacao(client, cliente["id"], veiculo["id"], filial["id"])
    response = client.get("/locacoes", params={"limit": 5, "offset": 0})
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


def test_filtrar_veiculos_por_status(
    client: TestClient, veiculo: dict
) -> None:
    response = client.get("/veiculos", params={"status": "disponivel"})
    assert response.status_code == 200
    items = response.json()
    assert any(v["id"] == veiculo["id"] for v in items)
