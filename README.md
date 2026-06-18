# API Locadora de Veículos

## Domínio

Sistema de aluguel de carros com filiais, clientes, veículos, locações (máquina de estados) e manutenções. Possui 5 entidades com relacionamentos não triviais, estados de ciclo de vida, regras que dependem do estado de outras entidades e cálculo derivado do valor total da locação.

## Diagrama ER (ASCII)

```
┌──────────┐       ┌──────────┐       ┌──────────┐
│  Filial  │───1:N─│  Veiculo │───1:N─│ Locacao  │
└──────────┘       └──────────┘       └────┬─────┘
      │                   │                 │
      │                   │ 1:N             │ N:1
      │                   ▼                 ▼
      │            ┌────────────┐    ┌──────────┐
      └──────1:N───│ Manutencao │    │ Cliente  │
                   └────────────┘    └──────────┘

Locacao ──1:N── LocacaoHistorico (auditoria de status)
```

## Modelagem de Entidades

### Filial

| Atributo   | Tipo     | Obrigatório | Constraints        |
|------------|----------|-------------|--------------------|
| id         | int      | sim         | PK                 |
| nome       | string   | sim         | 2–120 caracteres   |
| cidade     | string   | sim         | 2–80 caracteres    |
| endereco   | string   | sim         | 5–255 caracteres   |
| created_at | datetime | sim         | auto               |

**Relacionamentos:** 1 Filial → N Veículos; 1 Filial → N Locações (retirada/devolução).

### Cliente

| Atributo   | Tipo     | Obrigatório | Constraints        |
|------------|----------|-------------|--------------------|
| id         | int      | sim         | PK                 |
| nome       | string   | sim         | 2–120 caracteres   |
| cpf        | string   | sim         | 11 dígitos, único  |
| email      | string   | sim         | formato e-mail     |
| telefone   | string   | sim         | 8–20 caracteres    |
| created_at | datetime | sim         | auto               |

**Relacionamentos:** 1 Cliente → N Locações.

### Veículo

| Atributo      | Tipo     | Obrigatório | Constraints           |
|---------------|----------|-------------|-----------------------|
| id            | int      | sim         | PK                    |
| placa         | string   | sim         | única, 7–8 caracteres |
| marca         | string   | sim         |                       |
| modelo        | string   | sim         |                       |
| categoria     | string   | sim         | ex.: economico, suv   |
| diaria        | decimal  | sim         | > 0                   |
| quilometragem | int      | sim         | >= 0                  |
| filial_id     | int      | sim         | FK filiais            |
| status        | enum     | sim         | ver máquina de estados|
| created_at    | datetime | sim         | auto                  |

**Estados:**

```
disponivel ──► alugado ──► disponivel
     │              │
     ▼              ▼
em_manutencao ◄────┘
     │
     ▼
disponivel

inativo (terminal)
```

**Relacionamentos:** N Veículos → 1 Filial; 1 Veículo → N Locações; 1 Veículo → N Manutenções.

### Locação

| Atributo            | Tipo     | Obrigatório | Constraints              |
|---------------------|----------|-------------|--------------------------|
| id                  | int      | sim         | PK                       |
| cliente_id          | int      | sim         | FK clientes              |
| veiculo_id          | int      | sim         | FK veiculos              |
| filial_retirada_id  | int      | sim         | FK filiais               |
| filial_devolucao_id | int      | não         | FK filiais (na conclusão)|
| data_inicio         | date     | sim         |                          |
| data_fim            | date     | sim         | >= data_inicio           |
| status              | enum     | sim         | ver máquina de estados   |
| valor_total         | decimal  | não         | calculado na criação     |
| created_at          | datetime | sim         | auto                     |
| updated_at          | datetime | sim         | auto                     |

**Estados:**

```
rascunho ──► confirmada ──► em_andamento ──► concluida (terminal)
   │              │
   └──────► cancelada (terminal)
```

**Relacionamentos:** N Locações → 1 Cliente; N Locações → 1 Veículo; 1 Locação → N LocacaoHistorico.

### Manutenção

| Atributo          | Tipo     | Obrigatório | Constraints     |
|-------------------|----------|-------------|-----------------|
| id                | int      | sim         | PK              |
| veiculo_id        | int      | sim         | FK veiculos     |
| descricao         | text     | sim         | min 5 chars     |
| data_inicio       | date     | sim         |                 |
| data_fim_prevista | date     | sim         | >= data_inicio  |
| data_fim_real     | date     | não         | ao concluir     |
| status            | enum     | sim         | agendada, em_execucao, concluida, cancelada |
| created_at        | datetime | sim         | auto            |

## Regras de Negócio Implementadas

### RN-001 — Período de locação válido

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-001 |
| Nome          | Período de locação válido |
| Gatilho       | Ao criar locação |
| Pré-condição  | `data_inicio` e `data_fim` informados |
| Ação          | Rejeitar se `data_fim < data_inicio` |
| Violação      | HTTP 422 — `VALIDATION_ERROR` |

### RN-002 — Cálculo do valor total

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-002 |
| Nome          | Cálculo automático do valor total |
| Gatilho       | Ao criar locação em rascunho |
| Pré-condição  | Veículo existe com `diaria` > 0 |
| Ação          | `valor_total = diaria × (data_fim - data_inicio + 1)` |
| Violação      | HTTP 400 — `INVALID_RENTAL_PERIOD` |

### RN-003 — Conflito de período na confirmação

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-003 |
| Nome          | Sem sobreposição de locações confirmadas |
| Gatilho       | Ao confirmar locação |
| Pré-condição  | Outra locação `confirmada` ou `em_andamento` com período sobreposto |
| Ação          | Rejeitar confirmação |
| Violação      | HTTP 400 — `RENTAL_CONFLICT` |

### RN-004 — Início da locação apenas na data prevista

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-004 |
| Nome          | Início respeita data de início |
| Gatilho       | Ao iniciar locação |
| Pré-condição  | `data_inicio > hoje` |
| Ação          | Rejeitar início antecipado |
| Violação      | HTTP 400 — `RENTAL_NOT_STARTED_YET` |

### RN-005 — Veículo em manutenção indisponível

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-005 |
| Nome          | Veículo em manutenção não pode ser locado |
| Gatilho       | Ao criar locação |
| Pré-condição  | Veículo em manutenção ou manutenção ativa no período |
| Ação          | Rejeitar criação |
| Violação      | HTTP 400 — `VEHICLE_IN_MAINTENANCE` ou `MAINTENANCE_CONFLICT` |

### RN-006 — Devolução exige filial

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-006 |
| Nome          | Conclusão exige filial de devolução |
| Gatilho       | Ao concluir locação |
| Pré-condição  | `filial_devolucao_id` não informado |
| Ação          | Rejeitar conclusão |
| Violação      | HTTP 400 — `RETURN_BRANCH_REQUIRED` |

### RN-007 — Transições de estado válidas

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-007 |
| Nome          | Máquina de estados da locação |
| Gatilho       | Qualquer transição de status |
| Pré-condição  | Transição não permitida no mapa |
| Ação          | Rejeitar operação |
| Violação      | HTTP 400 — `INVALID_STATUS_TRANSITION` |

### RN-008 — CPF único

| Campo         | Valor |
|---------------|-------|
| Identificador | RN-008 |
| Nome          | CPF único por cliente |
| Gatilho       | Ao cadastrar cliente |
| Pré-condição  | CPF já cadastrado |
| Ação          | Rejeitar cadastro |
| Violação      | HTTP 400 — `CPF_ALREADY_EXISTS` |

## Como rodar localmente

```bash
cp .env.example .env
docker compose up --build
```

API: `http://localhost:8000` — documentação: `http://localhost:8000/docs`

## Decisões de design

**Relacionamentos:** veículo pertence a uma filial base, mas a locação registra filial de retirada e devolução separadamente. Locação é a entidade central com ciclo de vida próprio.

**Pydantic vs serviço:** formato e integridade básica (CPF, datas) no Pydantic; regras que consultam banco (conflito de período, manutenção, transições) no serviço.

**Migration 002:** índice `ix_locacoes_veiculo_periodo` para otimizar a verificação da RN-003.

**Race condition:** validação antes do commit reduz conflitos; em produção usaria `SELECT FOR UPDATE` ou constraint de exclusão no PostgreSQL.

**Estados terminais:** `concluida` e `cancelada` na locação não permitem novas transições — o contrato já foi encerrado.

## Cenários de borda

**Estado terminal:** cancelar locação `concluida` retorna `INVALID_STATUS_TRANSITION`. Evita alterar contrato encerrado.

**Recurso limitado:** duas confirmações no mesmo período para o mesmo veículo retorna `RENTAL_CONFLICT`. Um carro não pode ter dois contratos ativos.

**Pai com filhos ativos:** excluir cliente com locação ativa retorna `CLIENTE_HAS_ACTIVE_RENTALS`. Preserva integridade referencial.

**Sobreposição de datas:** locação em período de manutenção retorna `VEHICLE_IN_MAINTENANCE`. Manutenção em veículo alugado retorna `VEHICLE_CURRENTLY_RENTED`.

**Cálculo inválido:** `data_fim < data_inicio` é rejeitado no Pydantic antes do cálculo do valor total.

## Mensagens de erro

```json
{
  "error": "RENTAL_CONFLICT",
  "message": "Já existe uma locação confirmada para este veículo no período solicitado.",
  "details": {
    "conflicting_rental_id": 42,
    "period": { "start": "2026-06-10", "end": "2026-06-15" }
  }
}
```
