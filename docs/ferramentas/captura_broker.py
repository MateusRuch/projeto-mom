"""
Captura a UI de gerenciamento do RabbitMQ (pagina de filas) via Edge headless + CDP.

Uso:
    python captura_broker.py logs\\broker.png [porta_debug]

O Edge headless deve ter sido iniciado com --remote-debugging-port=<porta_debug>.
Requer: pip install websocket-client
"""

import base64
import json
import sys
import time
import urllib.request

from websocket import create_connection


def main():
    destino = sys.argv[1] if len(sys.argv) > 1 else "logs/broker.png"
    porta = sys.argv[2] if len(sys.argv) > 2 else "9223"

    targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{porta}/json"))
    page = next(t for t in targets if t.get("type") == "page")
    ws = create_connection(page["webSocketDebuggerUrl"], timeout=60)

    seq = 0

    def cdp(metodo, params=None):
        nonlocal seq
        seq += 1
        ws.send(json.dumps({"id": seq, "method": metodo, "params": params or {}}))
        while True:
            msg = json.loads(ws.recv())
            if msg.get("id") == seq:
                if "error" in msg:
                    raise RuntimeError(f"CDP erro: {msg['error']}")
                return msg.get("result", {})

    def js(expressao):
        """Executa JS e lanca erro se a expressao falhar na pagina."""
        r = cdp("Runtime.evaluate", {"expression": expressao, "returnByValue": True})
        if r.get("exceptionDetails"):
            raise RuntimeError(f"JS erro: {r['exceptionDetails']}")
        return r.get("result", {}).get("value")

    cdp("Page.enable")
    cdp("Page.navigate", {"url": "http://localhost:15672/"})

    # espera o formulario de login existir (renderizado por JavaScript)
    tem_form = None
    for _ in range(20):
        time.sleep(1)
        try:
            tem_form = js("!!document.querySelector('form')")
            if tem_form:
                break
        except RuntimeError as e:
            print("aguardando pagina...", e)
    if not tem_form:
        raise RuntimeError("formulario de login nao apareceu")

    # a UI e uma SPA: o login e feito no proprio cliente (sem POST ao servidor),
    # chamando as funcoes globais de prefs.js
    js("set_basic_auth('guest', 'guest'); check_login();")
    print("login enviado (set_basic_auth + check_login)")

    # espera o formulario sumir (dashboard carregado)
    for _ in range(10):
        time.sleep(1)
        if not js("!!document.querySelector('form')"):
            break
    print("logado, carregando filas...")

    # navega para a pagina de filas dentro da SPA
    js("location.hash = '#/queues';")
    time.sleep(5)

    captura = cdp("Page.captureScreenshot", {"format": "png"})
    with open(destino, "wb") as f:
        f.write(base64.b64decode(captura["data"]))
    print(f"ok: {destino}")


if __name__ == "__main__":
    main()
