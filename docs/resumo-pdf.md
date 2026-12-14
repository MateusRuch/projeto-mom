# Conteúdo do PDF de entrega (máx. 2 páginas)

> Copie o conteúdo abaixo para o editor de sua preferência (Word/Google Docs/LibreOffice),
> insira os dois prints indicados e exporte como PDF.

---

# Sistema de Chamados com Filas de Mensagens (RabbitMQ)

**Disciplina:** Middleware / Sistemas Distribuídos — Trabalho MOM
**Membros:** João Heli, Mateus Rocha e Ryan Almeida

## Breve descrição da solução

Implementamos uma central de atendimento (help desk) na qual usuários abrem chamados de
suporte. O **produtor** (`producer.py`) publica os chamados em JSON na fila `fila_chamados`
do broker **RabbitMQ**. Vários **agentes consumidores** (`consumer.py`, executados
simultaneamente em terminais distintos) retiram chamados dessa fila: cada agente pega
**um chamado por vez** (`prefetch=1`), simula o atendimento (1–3 s) e só então envia o
**ACK manual**, removendo a mensagem da fila. Assim, cada chamado é processado por
**exatamente um agente**, a carga é distribuída entre eles e, se um agente for interrompido
no meio de um atendimento, o chamado **volta para a fila** e é reentregue a outro agente —
nenhum chamado se perde. Fila e mensagens são duráveis (sobrevivem a reinícios do broker).

## Abordagem escolhida

**Opção A — Filas de Mensagens** (comunicação ponto-a-ponto, *competing consumers*).

## Justificativa da escolha (máx. 10 linhas)

A regra central do estudo de caso é "um chamado, um agente": cada mensagem deve ter um
único processador — exatamente a semântica de uma fila ponto-a-ponto. A fila distribui
automaticamente os chamados entre os agentes disponíveis, equilibrando a carga
(prefetch=1), e absorve picos: com poucos agentes, os chamados simplesmente esperam
enfileirados em vez de serem rejeitados. O ACK manual garante confiabilidade — a queda
de um agente não perde trabalho, pois o broker reentrega o chamado não confirmado.
Com Publish/Subscribe o resultado seria o oposto: todos os assinantes receberiam todos
os chamados, duplicando atendimentos. Logo, o paradigma de filas é a modelagem natural
e mais simples para este caso.

## Print 1 — Broker em execução

**[INSERIR PRINT]** — UI de gerenciamento do RabbitMQ em `http://localhost:15672`
(login `guest`/`guest`), aba **Queues** mostrando a fila `fila_chamados` com o total
de mensagens processadas e os consumidores conectados.

## Print 2 — Terminal demonstrando o funcionamento

**[INSERIR PRINT]** — Terminais lado a lado: dois consumidores e o produtor.
Trecho real obtido na execução de teste (o chamado #8 foi recebido pelo AGENTE-1,
interrompido no meio do atendimento, e **reentregue ao AGENTE-2** pelo broker):

```
[AGENTE-1] Recebido  chamado #8 - Acesso remoto indisponivel (atendimento de 2.7s)
[AGENTE-1] Concluido chamado #1 | #3 | #6 ...          (AGENTE-1 morto AQUI: #8 sem ack)
[AGENTE-2] Recebido  chamado #8 - Acesso remoto indisponivel (atendimento de 2.0s)  <- reentrega
[AGENTE-2] Concluido chamado #8
```

Logs completos em `docs/logs-demo.md` do repositório.

## Questões

**1. Qual paradigma foi implementado?** *(máx. 5 linhas)*

Comunicação **ponto-a-ponto com fila de mensagens** (*competing consumers*): um produtor
publica chamados em uma fila RabbitMQ e N agentes consumidores retiram mensagens dessa
mesma fila. O broker entrega **cada mensagem a exatamente um consumidor**; a confirmação
(ACK) só ocorre ao final do processamento, o que permite a reentrega em caso de falha.

**2. Por que esse paradigma é adequado ao estudo de caso escolhido?** *(máx. 5 linhas)*

No help desk, cada chamado deve ser atendido por **um único agente** — nunca duplicado
nem perdido. A fila materializa essa regra: distribui a carga entre agentes idênticos,
absorve picos de demanda (chamados esperam enfileirados) e, com ACK manual, reentrega
o chamado de um agente que cair. É comunicação 1-para-1 entre produtor e um agente por vez.

**3. Quais seriam as principais mudanças caso fosse utilizada a outra abordagem?** *(máx. 5 linhas)*

A fila única daria lugar a uma **exchange** (ex.: fanout) com **uma fila por assinante**;
todos receberiam **todos** os eventos (cada chamado chegaria a todo agente, duplicando
atendimentos) e seria preciso rotear/filtrar eventos por tópico em cada assinante.
Em compensação, novos serviços de reação (ex.: notificações, relatórios) poderiam ser
adicionados **sem alterar o produtor**.

**4. Como o broker contribui para o desacoplamento entre os componentes da aplicação?** *(máx. 5 linhas)*

Produtor e consumidores **não se conhecem**: não compartilham endereço nem horário e
nunca se chamam diretamente — ambos falam apenas com o broker. Consumidores podem ser
adicionados, removidos ou cair sem afetar a publicação; a comunicação é assíncrona
(quem publica não espera) e o broker ainda amortiza picos e garante durabilidade e
reentrega, permitindo evoluir cada componente de forma independente.
