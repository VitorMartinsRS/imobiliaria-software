import tempfile
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from extrator_universal import extrair_pdf_universal
from exportador_pdf import gerar_pdf_cliente

st.set_page_config(page_title="Leitor PDF → Planilha → Dashboard → Calculadora", layout="wide")
st.title("Calculo de Parcelamento de Apartamento")

uploaded_pdf = st.file_uploader("Envie qualquer arquivo PDF", type=["pdf"])
xlsx_existente = st.file_uploader("Ou envie um Excel já extraído (.xlsx)", type=["xlsx"])

df = None
xlsx_path = None

if uploaded_pdf is not None:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(uploaded_pdf.getbuffer())
        tmp_path = Path(tmp.name)

    try:
        resultado = extrair_pdf_universal(tmp_path)
        df = resultado["dados"]
        campos_pdf = resultado.get("campos_imobiliarios", {})
        xlsx_path = resultado["arquivo_xlsx"]
        with open(xlsx_path, "rb") as f:
            st.download_button(
                "Baixar planilha gerada (.xlsx)",
                data=f.read(),
                file_name=f"{Path(uploaded_pdf.name).stem}_extraido.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
    except Exception as exc:
        st.error(f"Nao foi possivel processar o PDF: {exc}")
        st.stop()
elif xlsx_existente is not None:
    campos_pdf = {}
    try:
        df = pd.read_excel(xlsx_existente)
    except Exception as exc:
        st.error(f"Nao foi possivel ler o Excel: {exc}")
        st.stop()

if df is None or df.empty:
    df = pd.DataFrame()
    campos_pdf = {}
    valor_apartamento_default = 0.0
    valor_financiamento_default = 0.0
    valor_subsidio_default = 0.0
    valor_morar_bem_default = 0.0
    valor_saldo_default = 0.0
    valor_sinal_default = 0.0
    titulo_apartamento = ""
    numero_apto_pdf = ""
    valor_parcela_pdf = 0.0
    total_parcelas_pdf = 0.0
    quantidade_parcelas_pdf = 1
    valor_intercalada_pdf = 0.0
    total_intercaladas_pdf = 0.0
    quantidade_intercaladas_pdf = 1
    valor_total_pdf = 0.0
    valor_chave_pdf = 0.0

# Filtros dinâmicos baseados nas colunas encontradas
colunas_texto = [c for c in df.columns if df[c].dtype == "object"]
colunas_num = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]

df_filtrado = df.copy()
if colunas_texto:
    col_filtro = st.sidebar.selectbox("Filtrar por coluna de texto", ["(nenhum)"] + colunas_texto)
    if col_filtro != "(nenhum)":
        opcoes = sorted(df[col_filtro].dropna().astype(str).unique().tolist())
        selecionados = st.sidebar.multiselect("Valores", opcoes, default=opcoes[: min(20, len(opcoes))])
        if selecionados:
            df_filtrado = df_filtrado[df_filtrado[col_filtro].astype(str).isin(selecionados)]


def formatar_reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def buscar_valor(rotulo):
    rotulo_normalizado = rotulo.lower().strip()

    for row in df.itertuples(index=False, name=None):
        for indice, valor in enumerate(row):
            if rotulo_normalizado not in str(valor).lower():
                continue

            candidatos = list(row[indice + 1:]) + list(row[:indice])
            for candidato in candidatos:
                if pd.api.types.is_number(candidato):
                    return float(candidato)

                if isinstance(candidato, str):
                    texto = candidato.strip().replace("R$", "").replace(" ", "")
                    texto = texto.replace(".", "").replace(",", ".")
                    try:
                        return float(texto)
                    except (TypeError, ValueError):
                        pass
    return None


st.subheader("Dados do apartamento")
if uploaded_pdf is not None:
    valor_apartamento_default = campos_pdf.get("valor_apartamento") or 0.0
    valor_financiamento_default = campos_pdf.get("financiamento") or 0.0
    valor_subsidio_default = campos_pdf.get("subsidio") or 0.0
    valor_morar_bem_default = campos_pdf.get("morar_bem") or 0.0
    valor_saldo_default = campos_pdf.get("saldo") or 0.0
    valor_sinal_default = campos_pdf.get("sinal") or 0.0
    titulo_apartamento = campos_pdf.get("titulo")
    numero_apto_pdf = campos_pdf.get("numero_apto") or ""
    valor_parcela_pdf = campos_pdf.get("valor_parcela") or 0.0
    total_parcelas_pdf = campos_pdf.get("total_parcelas") or 0.0
    quantidade_parcelas_pdf = campos_pdf.get("quantidade_parcelas")
    valor_intercalada_pdf = campos_pdf.get("valor_intercalada") or 0.0
    total_intercaladas_pdf = campos_pdf.get("total_intercaladas") or 0.0
    quantidade_intercaladas_pdf = campos_pdf.get("quantidade_intercaladas")
    valor_total_pdf = campos_pdf.get("valor_total") or 0.0
    valor_chave_pdf = campos_pdf.get("valor_chave") or 2800.0
elif xlsx_existente is not None:
    valor_apartamento_default = 255230.0
    valor_financiamento_default = 146758.0
    valor_subsidio_default = 13593.0
    valor_morar_bem_default = 20000.0
    valor_saldo_default = 68890.0
    valor_sinal_default = 23833.0
    titulo_apartamento = "Horizon - Apt 407"
    numero_apto_pdf = "407"
    valor_parcela_pdf = 888.35
    total_parcelas_pdf = 34645.65
    quantidade_parcelas_pdf = "39"
    valor_intercalada_pdf = 2800.0
    total_intercaladas_pdf = 5600.0
    quantidade_intercaladas_pdf = "2"
    valor_total_pdf = 68890.0
    valor_chave_pdf = 2800.0

if titulo_apartamento:
    st.caption(titulo_apartamento)

st.markdown("### Entrada de dados")
titulo_apartamento = st.text_input(
    "Título do apartamento",
    value=str(titulo_apartamento or ""),
)

col_identificacao, col_financiamento, col_subsidio = st.columns(3)
numero_apto = col_identificacao.text_input("Número do apartamento", value=numero_apto_pdf)
valor_financiamento = col_financiamento.number_input(
    "Financiamento", min_value=0.0, value=float(valor_financiamento_default), step=100.0, format="%.2f"
)
valor_subsidio = col_subsidio.number_input(
    "Subsídio", min_value=0.0, value=float(valor_subsidio_default), step=100.0, format="%.2f"
)

col_apartamento, col_morar_bem, col_sinal = st.columns(3)
valor_apartamento = col_apartamento.number_input(
    "Valor do apartamento", min_value=0.0, value=float(valor_apartamento_default), step=100.0, format="%.2f"
)
valor_morar_bem = col_morar_bem.number_input(
    "Morar Bem", min_value=0.0, value=float(valor_morar_bem_default), step=100.0, format="%.2f"
)
valor_sinal = col_sinal.number_input(
    "Sinal", min_value=0.0, value=float(valor_sinal_default), step=100.0, format="%.2f"
)

col_saldo, col_reserva, col_reserva = st.columns(3)
valor_saldo = col_saldo.number_input(
    "Saldo", min_value=0.0, value=float(valor_saldo_default), step=100.0, format="%.2f"
)

st.markdown("#### Sinal")
col_sinal_total, col_qtd_intercaladas, col_intercalada = st.columns(3)
col_sinal_total.metric("Sinal total", formatar_reais(valor_sinal))
qtd_intercaladas = 2
col_qtd_intercaladas.metric("Quantidade de intercaladas", "2")
valor_intercalada_digitado = col_intercalada.number_input(
    "Valor de cada intercalada",
    min_value=0.0,
    value=float(valor_intercalada_pdf),
    step=100.0,
    format="%.2f",
)

st.markdown("#### Chaves")
col_qtd_chaves, col_chave, col_chave_saida = st.columns(3)
qtd_chaves = col_qtd_chaves.number_input(
    "Quantidade de chaves", min_value=1, value=1, step=1
)
valor_chave = col_chave.number_input(
    "Valor de cada chave", min_value=0.0, value=float(valor_chave_pdf), step=100.0, format="%.2f"
)
col_chave_saida.metric("Total das chaves", formatar_reais(qtd_chaves * valor_chave))

st.markdown("#### Parcelamento")
col_qtd_final, col_valor_a_parcelar, col_valor_parcela_saida = st.columns(3)
qtd_parcelas = col_qtd_final.number_input(
    "Quantidade de parcelas", min_value=1, value=int(quantidade_parcelas_pdf or 39), step=1
)
valor_a_parcelar = col_valor_a_parcelar.number_input(
    "Valor a ser parcelado", min_value=0.0,
    value=float(total_parcelas_pdf or (qtd_parcelas * valor_parcela_pdf)),
    step=100.0, format="%.2f"
)
valor_parcela_digitado = valor_a_parcelar / qtd_parcelas if qtd_parcelas else 0.0
col_valor_parcela_saida.metric("Valor da parcela", formatar_reais(valor_parcela_digitado))

total_intercaladas_calculado = qtd_intercaladas * valor_intercalada_digitado
total_chaves_calculado = qtd_chaves * valor_chave
total_parcelas_calculado = valor_a_parcelar
pre_chaves = total_intercaladas_calculado + total_chaves_calculado + total_parcelas_calculado
total_entrada = valor_morar_bem + pre_chaves
descontos_saida = valor_financiamento + valor_subsidio + valor_morar_bem
saida_de_dados = valor_apartamento - descontos_saida
comissao_imobiliaria = valor_apartamento * 0.04

st.markdown("### Saída de dados")
col_valor, col_comissao, col_liquido = st.columns(3)
col_valor.metric("Valor do apartamento", formatar_reais(valor_apartamento))
col_comissao.metric("Imobiliária (4%)", formatar_reais(comissao_imobiliaria))
col_liquido.metric("Saldo após comissão", formatar_reais(valor_apartamento - comissao_imobiliaria))

st.subheader("Resumo do parcelamento")
col_parcela, col_intercalada, col_total = st.columns(3)
col_parcela.metric(
    f"Valor da parcela ({qtd_parcelas}x)",
    formatar_reais(valor_parcela_digitado),
)
col_intercalada.metric(
    f"Intercaladas ({qtd_intercaladas}x)",
    formatar_reais(valor_intercalada_digitado),
)
col_total.metric("Total calculado", formatar_reais(total_entrada))

saida_total, saida_pre_chaves, saida_saldo = st.columns(3)
saida_total.metric("Total calculado da entrada", formatar_reais(total_entrada))
saida_pre_chaves.metric("Pré-chaves", formatar_reais(pre_chaves))
saida_saldo.metric("Saída de dados", formatar_reais(saida_de_dados))

st.markdown("### Exportar para o cliente")
dados_pdf = {
    "titulo": titulo_apartamento,
    "numero_apto": numero_apto,
    "valor_apartamento": valor_apartamento,
    "financiamento": valor_financiamento,
    "subsidio": valor_subsidio,
    "morar_bem": valor_morar_bem,
    "saldo": valor_saldo,
    "sinal": valor_sinal,
    "qtd_intercaladas": qtd_intercaladas,
    "valor_intercalada": valor_intercalada_digitado,
    "total_intercaladas": total_intercaladas_calculado,
    "qtd_chaves": qtd_chaves,
    "valor_chave": valor_chave,
    "total_chaves": total_chaves_calculado,
    "qtd_parcelas": qtd_parcelas,
    "valor_a_parcelar": valor_a_parcelar,
    "valor_parcela": valor_parcela_digitado,
    "total_parcelas": total_parcelas_calculado,
    "pre_chaves": pre_chaves,
    "total_entrada": total_entrada,
    "saida_de_dados": saida_de_dados,
    "comissao_imobiliaria": comissao_imobiliaria,
}

try:
    arquivo_pdf_cliente = gerar_pdf_cliente(dados_pdf)
    with open(arquivo_pdf_cliente, "rb") as pdf_cliente:
        st.download_button(
            "Baixar proposta em PDF",
            data=pdf_cliente.read(),
            file_name=f"proposta_apartamento_{numero_apto or 'sem_numero'}.pdf",
            mime="application/pdf",
        )
except Exception as exc:
    st.error(f"Não foi possível gerar o PDF: {exc}")

if uploaded_pdf is not None:
    st.caption(
        f"Total das parcelas: {formatar_reais(total_parcelas_calculado)} | "
        f"Total das intercaladas: {formatar_reais(total_intercaladas_calculado)} | "
        f"Total das chaves: {formatar_reais(total_chaves_calculado)}"
    )

    todos_campos = campos_pdf.get("todos_campos", {})
    if todos_campos:
        with st.expander("Todos os dados monetários encontrados no PDF"):
            for rotulo, valores in todos_campos.items():
                valores_formatados = [formatar_reais(valor) for valor in valores]
                st.write(f"**{rotulo}:** {' | '.join(valores_formatados)}")

# KPIs genéricos
k1, k2, k3 = st.columns(3)
k1.metric("Linhas extraídas", len(df_filtrado))
k2.metric("Colunas", len(df_filtrado.columns))
k3.metric("Colunas numéricas", len(colunas_num))

# Gráficos automáticos se houver colunas numéricas
if len(colunas_num) >= 1:
    c1, c2 = st.columns(2)
    col_y = c1.selectbox("Métrica numérica (Y)", colunas_num)
    opcoes_x = (["pagina_origem"] if "pagina_origem" in df_filtrado.columns else []) + colunas_texto
    opcoes_x = list(dict.fromkeys(opcoes_x))

    if opcoes_x:
        col_x = c2.selectbox("Eixo X / Agrupamento", opcoes_x)
    else:
        col_x = df_filtrado.columns.difference([col_y])[0]

    agrupado = (
        df_filtrado.groupby(col_x, dropna=False, as_index=False)[col_y]
        .sum()
        .sort_values(col_y, ascending=False)
        .head(20)
    )
    fig = px.bar(agrupado, x=col_x, y=col_y, title=f"Soma de {col_y} por {col_x}")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Prévia dos dados")
st.dataframe(df_filtrado, use_container_width=True)