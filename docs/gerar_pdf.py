"""
Gera o PDF de entrega (maximo 2 paginas) do trabalho de MOM.

Uso (na raiz do projeto):
    .venv\\Scripts\\python docs\\gerar_pdf.py

Saida: entrega/resumo.pdf
Imagens usadas: logs/broker.png e logs/terminal_interrupcao.png
(depentes das capturas: docker compose + docs/ferramentas/captura_*.py|ps1)
"""

from pathlib import Path

from fpdf import FPDF

RAIZ = Path(__file__).resolve().parent.parent
IMG_BROKER = RAIZ / "logs" / "broker.png"
IMG_TERMINAL = RAIZ / "logs" / "terminal_interrupcao.png"
SAIDA = RAIZ / "entrega" / "resumo.pdf"

FONTE = r"C:\Windows\Fonts\segoeui.ttf"
FONTE_B = r"C:\Windows\Fonts\segoeuib.ttf"

TITULO = "Sistema de Chamados com Filas de Mensagens (RabbitMQ)"
SUBTITULO = "Trabalho: Middleware Orientado a Mensagens (MOM)"
MEMBROS = "Membros: João Heli, Mateus Rocha e Ryan Almeida"

DESCRICAO = (
    "Implementamos uma central de atendimento (help desk) na qual usuários abrem chamados "
    "de suporte. O produtor (producer.py) publica os chamados em JSON na fila fila_chamados "
    "do broker RabbitMQ. Vários agentes consumidores (consumer.py, executados simultaneamente "
    "em terminais distintos) retiram chamados dessa fila: cada agente pega um chamado por vez "
    "(prefetch=1), simula o atendimento (1–3 s) e só então envia o ACK manual, removendo a "
    "mensagem da fila. Assim, cada chamado é processado por exatamente um agente, a carga é "
    "distribuída entre eles e, se um agente for interrompido no meio de um atendimento, o "
    "chamado volta para a fila e é reentregue a outro agente — nenhum chamado se perde. "
    "Fila e mensagens são duráveis (sobrevivem a reinícios do broker)."
)

ABORDAGEM = "Opção A — Filas de Mensagens (comunicação ponto-a-ponto, consumidores concorrentes)."

JUSTIFICATIVA = (
    "A regra central do estudo de caso é “um chamado, um agente”: cada mensagem deve ter um "
    "único processador — exatamente a semântica de uma fila ponto-a-ponto. A fila distribui "
    "automaticamente os chamados entre os agentes disponíveis, equilibrando a carga "
    "(prefetch=1), e absorve picos: com poucos agentes, os chamados simplesmente esperam "
    "enfileirados em vez de serem rejeitados. O ACK manual garante confiabilidade — a queda "
    "de um agente não perde trabalho, pois o broker reentrega o chamado não confirmado. "
    "Com Publish/Subscribe o resultado seria o oposto: todos os assinantes receberiam todos "
    "os chamados, duplicando atendimentos. Logo, o paradigma de filas é a modelagem natural "
    "e mais simples para este caso."
)

LEGENDA_BROKER = (
    "Broker RabbitMQ em execução (UI de gerenciamento). A fila fila_chamados, durável (D), "
    "acumula 10 chamados prontos aguardando consumidores."
)

LEGENDA_TERMINAL = (
    "Terminais da demonstração: produtor, AGENTE-1 e AGENTE-2. Note o chamado #3 "
    "(“Senha bloqueada”): recebido pelo AGENTE-1, interrompido sem conclusão, e reentregue "
    "pelo broker ao AGENTE-2, que o concluiu. A alternância ímpar/par entre as janelas "
    "evidencia que cada chamado é processado por apenas um consumidor."
)

QUESTOES = [
    ("Qual paradigma foi implementado?",
     "Comunicação ponto-a-ponto com fila de mensagens (competing consumers): um produtor "
     "publica chamados em uma fila RabbitMQ e N agentes consumidores retiram mensagens dessa "
     "mesma fila. O broker entrega cada mensagem a exatamente um consumidor; a confirmação "
     "(ACK) só ocorre ao final do processamento, o que permite a reentrega em caso de falha."),
    ("Por que esse paradigma é adequado ao estudo de caso escolhido?",
     "No help desk, cada chamado deve ser atendido por um único agente — nunca duplicado nem "
     "perdido. A fila materializa essa regra: distribui a carga entre agentes idênticos, "
     "absorve picos de demanda (chamados esperam enfileirados) e, com ACK manual, reentrega o "
     "chamado de um agente que cair. É comunicação 1-para-1 entre produtor e um agente por vez."),
    ("Quais seriam as principais mudanças caso fosse utilizada a outra abordagem?",
     "A fila única daria lugar a uma exchange (ex.: fanout) com uma fila por assinante; todos "
     "receberiam todos os eventos (cada chamado chegaria a todo agente, duplicando atendimentos) "
     "e seria preciso rotear/filtrar eventos por tópico em cada assinante. Em compensação, novos "
     "serviços de reação (ex.: notificações) poderiam ser adicionados sem alterar o produtor."),
    ("Como o broker contribui para o desacoplamento entre os componentes da aplicação?",
     "Produtor e consumidores não se conhecem: não compartilham endereço nem horário e nunca se "
     "chamam diretamente — ambos falam apenas com o broker. Consumidores podem ser adicionados, "
     "removidos ou cair sem afetar a publicação; a comunicação é assíncrona e o broker ainda "
     "amortiza picos e garante durabilidade e reentrega."),
]

BORDA = (60, 60, 60)
CINZA = (110, 110, 110)


def main():
    pdf = FPDF(format="A4")
    pdf.set_margins(15, 12, 15)
    pdf.set_auto_page_break(True, margin=12)
    pdf.add_font("Segoe", "", FONTE)
    pdf.add_font("Segoe", "B", FONTE_B)

    # ---------- pagina 1 ----------
    pdf.add_page()
    pdf.set_font("Segoe", "B", 15)
    pdf.set_text_color(*BORDA)
    pdf.multi_cell(0, 7, TITULO, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Segoe", "", 9.5)
    pdf.set_text_color(*CINZA)
    pdf.multi_cell(0, 5, SUBTITULO, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 5, MEMBROS, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    secao(pdf, "Breve descrição da solução")
    corpo(pdf, DESCRICAO)
    secao(pdf, "Abordagem escolhida")
    corpo(pdf, ABORDAGEM)
    secao(pdf, "Justificativa da escolha")
    corpo(pdf, JUSTIFICATIVA)
    secao(pdf, "Broker em execução")
    corpo(pdf, LEGENDA_BROKER)
    imagem_centralizada(pdf, IMG_BROKER, 148)

    # ---------- pagina 2 ----------
    pdf.add_page()
    secao(pdf, "Terminal demonstrando o funcionamento")
    corpo(pdf, LEGENDA_TERMINAL)
    imagem_centralizada(pdf, IMG_TERMINAL, 158)
    pdf.ln(2)

    for pergunta, resposta in QUESTOES:
        secao(pdf, pergunta)
        corpo(pdf, resposta)

    SAIDA.parent.mkdir(exist_ok=True)
    pdf.output(SAIDA)
    print(f"gerado: {SAIDA} ({pdf.page} pagina(s))")


def secao(pdf, texto):
    pdf.ln(1.5)
    pdf.set_font("Segoe", "B", 10.5)
    pdf.set_text_color(*BORDA)
    pdf.multi_cell(0, 5.5, texto, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(200, 200, 200)
    pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    pdf.ln(1.5)


def corpo(pdf, texto):
    pdf.set_font("Segoe", "", 9.5)
    pdf.set_text_color(25, 25, 25)
    pdf.multi_cell(0, 4.6, texto, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)


def imagem_centralizada(pdf, caminho, largura_mm):
    if not Path(caminho).exists():
        pdf.set_fill_color(235, 235, 235)
        pdf.multi_cell(0, 40, f"[ print indisponível: {Path(caminho).name} ]", border=1, fill=True, align="C", new_x="LMARGIN", new_y="NEXT")
        return
    x = (pdf.w - largura_mm) / 2
    pdf.image(str(caminho), x=x, w=largura_mm)
    pdf.ln(2)


if __name__ == "__main__":
    main()
