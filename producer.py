"""
Produtor de chamados (help desk).

Envia chamados para a fila 'fila_chamados' no RabbitMQ.
Cada chamado deve ser processado por exatamente UM agente (consumidor).

Uso:
    python producer.py [quantidade] [intervalo_em_segundos]

Exemplos:
    python producer.py            # 10 chamados, rapido
    python producer.py 10 1       # 10 chamados, 1 por segundo (melhor p/ demo)
"""

import json
import random
import sys
import time

import pika

FILA = "fila_chamados"

TITULOS = [
    "Sistema fora do ar",
    "Senha bloqueada",
    "Erro na emissao de nota fiscal",
    "Impressora nao responde",
    "Acesso remoto indisponivel",
    "E-mail nao envia",
    "Sistema lento",
    "Backup nao executou",
    "Erro no login do portal",
    "Internet instavel",
]


def conectar():
    conexao = pika.BlockingConnection(pika.ConnectionParameters(host="localhost"))
    canal = conexao.channel()
    # durable=True: a fila sobrevive a reinicios do broker
    canal.queue_declare(queue=FILA, durable=True)
    return conexao, canal


def enfileirar(canal, numero, titulo):
    corpo = json.dumps(
        {
            "chamado": numero,
            "titulo": titulo,
            "aberto_em": time.strftime("%H:%M:%S"),
        },
        ensure_ascii=False,
    )
    canal.basic_publish(
        exchange="",
        routing_key=FILA,
        body=corpo,
        properties=pika.BasicProperties(
            delivery_mode=2,  # mensagem persistente (sobrevive a reinicios do broker)
            content_type="application/json",
        ),
    )
    print(f"[PRODUTOR] Chamado #{numero} enfileirado - {titulo}", flush=True)


def main():
    total = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    intervalo = float(sys.argv[2]) if len(sys.argv) > 2 else 0.1

    conexao, canal = conectar()
    for numero in range(1, total + 1):
        enfileirar(canal, numero, random.choice(TITULOS))
        time.sleep(intervalo)

    conexao.close()
    print(f"[PRODUTOR] {total} chamados enfileirados com sucesso.", flush=True)


if __name__ == "__main__":
    main()
