"""
Consumidor / Agente de suporte (help desk).

Recebe chamados da fila 'fila_chamados' e simula o atendimento.
Varios agentes podem rodar ao mesmo tempo: o RabbitMQ entrega cada
chamado para APENAS UM deles (consumidores concorrentes).

ACK manual: o chamado so sai da fila quando o atendimento termina.
Se o agente for interrompido no meio de um atendimento, o chamado
volta para a fila e outro agente o atende (nenhum chamado se perde).

Uso:
    python consumer.py AGENTE-1     # o nome do agente aparece nos logs
"""

import json
import random
import sys
import time

import pika

FILA = "fila_chamados"
AGENTE = "AGENTE-1"


def atender(canal, metodo, propriedades, corpo):
    """Processa um chamado e confirma (ack) somente no final."""
    mensagem = json.loads(corpo)
    numero, titulo = mensagem["chamado"], mensagem["titulo"]

    duracao = random.uniform(1.0, 3.0)  # tempo simulado de atendimento
    print(
        f"[{AGENTE}] Recebido  chamado #{numero} - {titulo} (atendimento de {duracao:.1f}s)",
        flush=True,
    )
    time.sleep(duracao)

    print(f"[{AGENTE}] Concluido chamado #{numero}", flush=True)
    canal.basic_ack(delivery_tag=metodo.delivery_tag)  # remove da fila


def main():
    global AGENTE
    if len(sys.argv) > 1:
        AGENTE = sys.argv[1]

    conexao = pika.BlockingConnection(pika.ConnectionParameters(host="localhost"))
    canal = conexao.channel()
    canal.queue_declare(queue=FILA, durable=True)

    # prefetch=1: cada agente pega um chamado por vez (carga equilibrada)
    canal.basic_qos(prefetch_count=1)
    canal.basic_consume(queue=FILA, on_message_callback=atender)  # auto_ack=False

    print(f"[{AGENTE}] Aguardando chamados... (Ctrl+C para encerrar)", flush=True)
    try:
        canal.start_consuming()
    except KeyboardInterrupt:
        print(f"\n[{AGENTE}] Encerrado. Chamados nao confirmados voltam para a fila.", flush=True)


if __name__ == "__main__":
    main()
