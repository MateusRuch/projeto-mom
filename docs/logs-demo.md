# Logs da demonstração (execução real)

Cenário: **15 chamados** publicados (`python producer.py 15 0.3`) com **AGENTE-1** e
**AGENTE-2** consumindo em paralelo. O **AGENTE-1 foi interrompido à força no meio do
atendimento do chamado #8** (equivale ao Ctrl+C da apresentação).

## 1. Produtor (15 chamados)

```
[PRODUTOR] Chamado #1 enfileirado - Impressora nao responde
[PRODUTOR] Chamado #2 enfileirado - Erro na emissao de nota fiscal
[PRODUTOR] Chamado #3 enfileirado - Senha bloqueada
[PRODUTOR] Chamado #4 enfileirado - E-mail nao envia
...
[PRODUTOR] Chamado #15 enfileirado - Erro na emissao de nota fiscal
[PRODUTOR] 15 chamados enfileirados com sucesso.
```

## 2. Estado da fila no momento da interrupção (broker)

```
name            messages_ready  messages_unacknowledged  consumers
fila_chamados        7                    2                    2
```

`messages_unacknowledged = 2`: os dois agentes tinham 1 chamado em atendimento,
ainda **não confirmado** (ACK manual).

## 3. AGENTE-1 (interrompido durante o chamado #8)

```
[AGENTE-1] Aguardando chamados... (Ctrl+C para encerrar)
[AGENTE-1] Recebido  chamado #1 - Impressora nao responde (atendimento de 2.7s)
[AGENTE-1] Concluido chamado #1
[AGENTE-1] Recebido  chamado #3 - Senha bloqueada (atendimento de 2.8s)
[AGENTE-1] Concluido chamado #3
[AGENTE-1] Recebido  chamado #6 - Erro no login do portal (atendimento de 1.6s)
[AGENTE-1] Concluido chamado #6
[AGENTE-1] Recebido  chamado #8 - Acesso remoto indisponivel (atendimento de 2.7s)
<--- processo morto AQUI: chamado #8 NUNCA foi concluido/confirmado --->
```

## 4. AGENTE-2 (assume a fila inteira e REPROCESSA o chamado #8)

```
[AGENTE-2] Aguardando chamados... (Ctrl+C para encerrar)
[AGENTE-2] Recebido  chamado #2 - Erro na emissao de nota fiscal (atendimento de 2.9s)
[AGENTE-2] Concluido chamado #2
[AGENTE-2] Recebido  chamado #4 - E-mail nao envia (atendimento de 1.5s)
[AGENTE-2] Concluido chamado #4
[AGENTE-2] Recebido  chamado #5 - Sistema fora do ar (atendimento de 2.5s)
[AGENTE-2] Concluido chamado #5
[AGENTE-2] Recebido  chamado #7 - Erro na emissao de nota fiscal (atendimento de 1.5s)
[AGENTE-2] Concluido chamado #7
[AGENTE-2] Recebido  chamado #8 - Acesso remoto indisponivel (atendimento de 2.0s)  <-- REENTREGA
[AGENTE-2] Concluido chamado #8
[AGENTE-2] Recebido  chamado #9 - Erro no login do portal (atendimento de 2.9s)
[AGENTE-2] Concluido chamado #9
[AGENTE-2] Recebido  chamado #10 - Backup nao executou (atendimento de 2.2s)
[AGENTE-2] Concluido chamado #10
[AGENTE-2] Recebido  chamado #11 - E-mail nao envia (atendimento de 1.9s)
[AGENTE-2] Concluido chamado #11
[AGENTE-2] Recebido  chamado #12 - E-mail nao envia (atendimento de 2.2s)
[AGENTE-2] Concluido chamado #12
[AGENTE-2] Recebido  chamado #13 - E-mail nao envia (atendimento de 2.0s)
[AGENTE-2] Concluido chamado #13
[AGENTE-2] Recebido  chamado #14 - Erro na emissao de nota fiscal (atendimento de 2.3s)
[AGENTE-2] Concluido chamado #14
[AGENTE-2] Recebido  chamado #15 - Erro na emissao de nota fiscal (atendimento de 1.6s)
[AGENTE-2] Concluido chamado #15
```

## 5. Estado final da fila (após o AGENTE-2 esvaziar tudo)

```
name            messages_ready  messages_unacknowledged  consumers
fila_chamados        0                    0                    1
```

## Interpretação

- **Distribuição**: chamados #1, #3, #6, #8 no AGENTE-1; #2, #4, #5, #7... no AGENTE-2 —
  **cada mensagem processada por apenas um consumidor**.
- **Interrupção**: o chamado #8 aparece em **ambos** os logs: recebido pelo AGENTE-1
  (nunca concluído) e **reentregue** pelo broker ao AGENTE-2, que o concluiu.
  **Nenhum chamado foi perdido** — comportamento garantido pelo ACK manual.
- **Confiabilidade**: fila e mensagens são duráveis (`durable=True`, `delivery_mode=2`),
  sobrevivendo a reinícios do broker.
