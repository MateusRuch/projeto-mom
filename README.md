# MOM — Sistema de Chamados com Filas de Mensagens (RabbitMQ)

Trabalho de Middleware Orientado a Mensagens (MOM).
**Opção A — Filas de Mensagens** (comunicação ponto-a-ponto), broker **RabbitMQ**.

## 1. Estudo de caso

**Central de atendimento (help desk).** Usuários abrem chamados de suporte.
Os chamados entram em uma **fila única** e uma equipe de agentes os atende:

- cada chamado deve ser atendido por **exatamente um agente** (nunca duplicado, nunca perdido);
- a carga deve ser **distribuída** entre os agentes disponíveis;
- se um agente cair **no meio** de um atendimento, o chamado deve **voltar para a fila**
  e ser atendido por outro agente.

Isso é exatamente o modelo **produtor → fila → consumidores concorrentes** (*competing consumers*).

## 2. Arquitetura

```
                       ┌─────────────────────────────┐
                       │   RabbitMQ (broker/Docker)  │
                       │  fila: fila_chamados        │
                       └─────────────────────────────┘
  producer.py ── publica ──►│             │── entrega 1 a 1 ──► consumer.py AGENTE-1
  (abre chamados)           │  cada msg   │                     (atende e confirma)
                            │  p/ APENAS  │── entrega 1 a 1 ──► consumer.py AGENTE-2
                            │  1 consumidor                     (atende e confirma)
```

- **Produtor** (`producer.py`): publica chamados (JSON) na fila `fila_chamados`.
- **Consumidor** (`consumer.py`): agente que retira 1 chamado por vez (`prefetch=1`),
  simula o atendimento (1–3 s) e só então envia **ACK manual** (remove da fila).
- **ACK manual**: chamado não confirmado (agente caiu) é **reentregue** a outro agente.

## 3. Justificativa do paradigma

Escolhemos **filas** porque a regra central do estudo de caso é *"um chamado, um agente"*:
comunicação **ponto-a-ponto**, em que cada mensagem tem **um único** consumidor.
A fila equilibra a carga entre N agentes idênticos, absorve picos de abertura de chamados
(mensagens ficam enfileiradas até alguém disponível) e, com ACK manual, **garante** que a
queda de um agente não perde trabalho. Com *Publish/Subscribe*, todos os assinantes
receberiam **todos** os chamados — cada atendimento seria duplicado, o oposto do necessário.
Mais detalhes em `docs/resumo-pdf.md`.

## 4. Como executar

Pré-requisitos: **Docker Desktop** e **Python 3.10+**.

**Modo rápido (recomendado na apresentação):** duplo clique em **`demo.cmd`** — ele sobe o
Docker/broker se necessário, prepara o ambiente Python e abre automaticamente as janelas
dos dois agentes e do produtor. Para encerrar o broker ao final: **`parar.cmd`**.
Os agentes devem ser fechados sempre com **Ctrl+C** (não pelo X da janela).

Execução manual:

```powershell
# 1) Subir o broker (UI em http://localhost:15672 — login guest/guest)
docker compose up -d

# 2) Dependências (apenas na primeira vez)
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt

# 3) Consumidores (um terminal para cada agente)
.venv\Scripts\python consumer.py AGENTE-1
.venv\Scripts\python consumer.py AGENTE-2

# 4) Produtor (terceiro terminal) — 10 chamados, 1 por segundo
.venv\Scripts\python producer.py 10 1
```

## 5. Roteiro da demonstração (~10 min)

1. **Broker**: `demo.cmd` (ou `docker compose up -d`) e abrir `http://localhost:15672` — mostrar a fila
   `fila_chamados` vazia e 0 consumidores.
2. **Consumidores**: iniciar 2 terminais (AGENTE-1 e AGENTE-2) — a UI passa a mostrar
   2 consumidores conectados.
3. **Produtor**: `producer.py 15 0.5` — os logs mostram a **distribuição alternada**:
   cada chamado aparece em **apenas um** dos terminais.
4. **Interrupção** (requisito da prova): dar **Ctrl+C no AGENTE-1 no meio de um atendimento**.
   O chamado em processamento **volta para a fila** e o **AGENTE-2 o recebe** — nenhum
   chamado é perdido. Na UI, o número de consumidores cai de 2 para 1 e a mensagem
   sai de *Unacked* para *Ready* e é reprocessada.
5. **Recuperação**: reiniciar o AGENTE-1 — volta a consumir normalmente.

Logs completos de uma execução real (incluindo a interrupção): [`docs/logs-demo.md`](docs/logs-demo.md).

## 6. Estrutura do projeto

```
├── docker-compose.yml   # RabbitMQ c/ UI de gerenciamento (5672 AMQP / 15672 UI)
├── demo.cmd             # modo rápido: sobe o ambiente e abre as janelas da demo
├── parar.cmd            # encerra o broker
├── requirements.txt     # pika
├── producer.py          # produtor de chamados
├── consumer.py          # agente de suporte (mesmo script, N instâncias)
├── docs/
│   ├── logs-demo.md     # logs reais de uma execução completa
│   └── resumo-pdf.md    # conteúdo do PDF de entrega (2 páginas)
└── README.md
```
