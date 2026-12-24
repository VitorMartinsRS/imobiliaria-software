from pathlib import Path
from typing import Dict, Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


def formatar_reais(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gerar_pdf_cliente(dados: Dict, caminho_saida: Optional[Path] = None) -> Path:
    if caminho_saida is None:
        caminho_saida = Path("saida") / f"apartamento_{dados.get('numero_apto') or 'sem_numero'}_cliente.pdf"
    caminho_saida = Path(caminho_saida)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)

    documento = SimpleDocTemplate(
        str(caminho_saida),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"Proposta - Apartamento {dados.get('numero_apto') or ''}",
    )

    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle(
        "TituloApartamento",
        parent=estilos["Title"],
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=8,
    )

    titulo_apartamento = str(dados.get("titulo") or "").strip()
    conteudo = []
    if titulo_apartamento:
        conteudo.extend([
            Paragraph(titulo_apartamento, titulo),
            Spacer(1, 4 * mm),
        ])
    conteudo.append(Paragraph("Entrada de dados", estilos["Heading2"]))

    entradas = [
        ["Item", "Valor"],
        ["Valor do apartamento", formatar_reais(dados["valor_apartamento"])],
        ["Financiamento", formatar_reais(dados["financiamento"])],
        ["Subsídio", formatar_reais(dados["subsidio"])],
        ["Morar Bem", formatar_reais(dados["morar_bem"])],
        ["Saldo", formatar_reais(dados["saldo"])],
        ["Sinal", formatar_reais(dados["sinal"])],
        [f"2 intercaladas fixas", formatar_reais(dados["valor_intercalada"])],
        ["Total do sinal", formatar_reais(dados["sinal"])],
        [f"Chave - {dados['qtd_chaves']} parcela(s)", formatar_reais(dados["valor_chave"])],
        [f"Parcelamento - {dados['qtd_parcelas']} parcela(s)", formatar_reais(dados["valor_a_parcelar"])],
    ]

    tabela_entradas = Table(entradas, colWidths=[105 * mm, 65 * mm], repeatRows=1)
    tabela_entradas.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#6B7280")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F4F6")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    conteudo.extend([tabela_entradas, Spacer(1, 6 * mm), Paragraph("Saída de dados", estilos["Heading2"])])

    saidas = [
        ["Resumo", "Valor"],
        ["Total das intercaladas", formatar_reais(dados["total_intercaladas"])],
        ["Total das chaves", formatar_reais(dados["total_chaves"])],
        ["Valor da parcela", formatar_reais(dados["valor_parcela"])],
        ["Total das parcelas", formatar_reais(dados["total_parcelas"])],
        ["Pré-chaves", formatar_reais(dados["pre_chaves"])],
        ["Total calculado da entrada", formatar_reais(dados["total_entrada"])],
        ["Saída de dados", formatar_reais(dados["saida_de_dados"])],
        ["Comissão da imobiliária (4%)", formatar_reais(dados["comissao_imobiliaria"])],
    ]

    tabela_saidas = Table(saidas, colWidths=[105 * mm, 65 * mm], repeatRows=1)
    tabela_saidas.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5E7EB")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#6B7280")),
        ("FONTNAME", (0, -3), (-1, -1), "Helvetica-Bold"),
        ("BACKGROUND", (0, -2), (-1, -1), colors.HexColor("#DCFCE7")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    conteudo.append(tabela_saidas)

    documento.build(conteudo)
    return caminho_saida
