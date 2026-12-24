import re
from pathlib import Path
from typing import Optional, Union
import pandas as pd
import pdfplumber

OUT_DIR = Path("saida")
OUT_DIR.mkdir(exist_ok=True)

MOEDA_RE = re.compile(r"^\s*R?\$?\s*-?\d{1,3}(?:\.\d{3})*,\d{2}\s*$")
AREA_RE = re.compile(r"^\s*(\d+(?:,\d+)?)\s*m?²?\s*$", re.IGNORECASE)
DINHEIRO_RE = re.compile(r"R?\$?\s*([+-]?\d{1,3}(?:\.\d{3})*,\d{2})", re.IGNORECASE)


def converter_valor_reais(texto: str) -> Optional[float]:
    match = DINHEIRO_RE.search(texto or "")
    if not match:
        return None
    limpo = match.group(1).replace(".", "").replace(",", ".")
    try:
        return float(limpo)
    except ValueError:
        return None


def extrair_campos_imobiliarios(texto_paginas: list[dict]) -> dict:
    texto_completo = "\n".join(
        str(pagina.get("texto", "")) for pagina in texto_paginas
    )
    linhas = [linha.strip() for linha in texto_completo.splitlines() if linha.strip()]

    def valores_da_linha(linha: str) -> list[float]:
        matches = re.findall(r"R?\$?\s*([+-]?\d{1,3}(?:\.\d{3})*,\d{2})", linha, re.IGNORECASE)
        return [float(match.replace(".", "").replace(",", ".")) for match in matches]

    def buscar_por_rotulos(rotulos: list[str]) -> Optional[float]:
        rotulos_normalizados = [rotulo.lower() for rotulo in rotulos]
        for indice, linha in enumerate(linhas):
            linha_normalizada = linha.lower()
            if any(rotulo in linha_normalizada for rotulo in rotulos_normalizados):
                valores = valores_da_linha(linha)
                if valores:
                    return valores[0]
                if indice + 1 < len(linhas):
                    valores = valores_da_linha(linhas[indice + 1])
                    if valores:
                        return valores[0]
        return None

    def buscar_valores_por_rotulo(rotulos: list[str]) -> list[float]:
        rotulos_normalizados = [rotulo.lower() for rotulo in rotulos]
        for indice, linha in enumerate(linhas):
            if any(rotulo in linha.lower() for rotulo in rotulos_normalizados):
                valores = valores_da_linha(linha)
                if valores:
                    return valores
                if indice + 1 < len(linhas):
                    valores = valores_da_linha(linhas[indice + 1])
                    if valores:
                        return valores
        return []

    parcelas_mensais = buscar_valores_por_rotulo(["39 x", "parcela", "mensal"])
    intercaladas = buscar_valores_por_rotulo(["intercaladas", "intercalada"])
    todos_campos = {}

    for linha in linhas:
        valores = valores_da_linha(linha)
        if not valores:
            continue
        rotulo = re.sub(r"R?\$?\s*[+-]?\d{1,3}(?:\.\d{3})*,\d{2}", "", linha, flags=re.IGNORECASE)
        rotulo = re.sub(r"\s+", " ", rotulo).strip(" :-")
        if rotulo:
            todos_campos[rotulo] = valores

    titulo = ""
    numero_apto = None
    for linha in linhas:
        if re.search(r"(?:apt|apto|apartamento|horizon)", linha, re.IGNORECASE):
            titulo = linha
            match_apto = re.search(r"(?:apt(?:o)?\.?|apartamento)\s*[-–]?\s*(\d+)", linha, re.IGNORECASE)
            if match_apto:
                numero_apto = match_apto.group(1)
            break

    valor_sinal_extraido = buscar_por_rotulos(["sinal"])
    quantidade_intercaladas = 2
    valor_intercalada_calculada = intercaladas[0] if intercaladas else None

    return {
        "titulo": titulo,
        "numero_apto": numero_apto,
        "valor_apartamento": buscar_por_rotulos(["valor do apartamento", "tabela"]),
        "financiamento": buscar_por_rotulos(["financiamento"]),
        "subsidio": buscar_por_rotulos(["subsidio", "subsídio"]),
        "morar_bem": buscar_por_rotulos(["morar bem"]),
        "saldo": buscar_por_rotulos(["saldo"]),
        "sinal": valor_sinal_extraido,
        "valor_total": buscar_por_rotulos(["total", "valor total"]),
        "valor_chave": buscar_por_rotulos(["chave", "chaves"]),
        "valor_parcela": parcelas_mensais[0] if parcelas_mensais else buscar_por_rotulos(["parcela"]),
        "total_parcelas": parcelas_mensais[1] if len(parcelas_mensais) > 1 else None,
        "quantidade_parcelas": re.search(r"(\d+)\s*x", texto_completo, re.IGNORECASE).group(1) if re.search(r"(\d+)\s*x", texto_completo, re.IGNORECASE) else None,
        "valor_intercalada": valor_intercalada_calculada,
        "total_intercaladas": valor_sinal_extraido,
        "quantidade_intercaladas": str(quantidade_intercaladas),
        "todos_campos": todos_campos,
    }


def normalizar_cabecalhos(cols: list[str]) -> list[str]:
    vistos: dict[str, int] = {}
    resultado = []
    for i, c in enumerate(cols):
        base = re.sub(r"\s+", " ", (c or "").strip()) or f"coluna_{i + 1}"
        base = re.sub(r"[^\w\s/-]", "", base).strip().lower().replace(" ", "_")
        vistos[base] = vistos.get(base, 0) + 1
        resultado.append(base if vistos[base] == 1 else f"{base}_{vistos[base]}")
    return resultado


def tentar_converter_serie(serie: pd.Series) -> pd.Series:
    amostra = serie.dropna().astype(str).str.strip()
    if amostra.empty:
        return serie

    # Moeda PT-BR
    if amostra.str.match(MOEDA_RE).mean() > 0.6:
        limpo = (
            serie.astype(str)
            .str.replace(r"[^\d,.-]", "", regex=True)
            .str.replace(".", "", regex=False)
            .str.replace(",", ".", regex=False)
        )
        return pd.to_numeric(limpo, errors="coerce")

    # Numérico simples com vírgula ou ponto
    num = pd.to_numeric(
        serie.astype(str).str.replace(",", ".", regex=False),
        errors="coerce",
    )
    if num.notna().mean() > 0.7:
        return num

    return serie


def extrair_pdf_universal(pdf_path: Union[str, Path]) -> dict[str, pd.DataFrame]:
    pdf_path = Path(pdf_path)
    tabelas_dfs: list[pd.DataFrame] = []
    texto_paginas: list[dict] = []

    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            texto = page.extract_text() or ""
            texto_paginas.append({"pagina": idx, "texto": texto})

            raw_tables = page.extract_tables(
                table_settings={
                    "vertical_strategy": "lines",
                    "horizontal_strategy": "lines",
                    "snap_tolerance": 3,
                }
            )
            if not raw_tables:
                raw_tables = page.extract_tables(
                    table_settings={
                        "vertical_strategy": "text",
                        "horizontal_strategy": "text",
                        "snap_tolerance": 4,
                    }
                )

            for tabela in raw_tables:
                linhas_limpas = [
                    [c.strip() if isinstance(c, str) else "" for c in row]
                    for row in tabela
                    if row and any(c and str(c).strip() for c in row)
                ]
                if len(linhas_limpas) < 2:
                    continue

                cabecalho = normalizar_cabecalhos(linhas_limpas[0])
                corpo = linhas_limpas[1:]
                max_len = max(len(cabecalho), max(len(r) for r in corpo))
                cabecalho += [f"extra_{i}" for i in range(len(cabecalho), max_len)]
                corpo = [r + [""] * (max_len - len(r)) for r in corpo]

                df_t = pd.DataFrame(corpo, columns=cabecalho[:max_len])
                df_t.insert(0, "pagina_origem", idx)
                tabelas_dfs.append(df_t)

    if tabelas_dfs:
        df_dados = pd.concat(tabelas_dfs, ignore_index=True)
        for col in df_dados.columns:
            if col != "pagina_origem":
                df_dados[col] = tentar_converter_serie(df_dados[col])
    else:
        # Fallback: transforma linhas de texto em colunas aproximadas
        linhas = []
        for p in texto_paginas:
            for linha in p["texto"].splitlines():
                partes = [x.strip() for x in re.split(r"\s{2,}|\s\|\s|;", linha) if x.strip()]
                if len(partes) >= 2:
                    linhas.append({"pagina_origem": p["pagina"], "campos": partes})
        if linhas:
            max_c = max(len(x["campos"]) for x in linhas)
            cols = ["pagina_origem"] + [f"campo_{i+1}" for i in range(max_c)]
            rows = [[x["pagina_origem"]] + x["campos"] + [""] * (max_c - len(x["campos"])) for x in linhas]
            df_dados = pd.DataFrame(rows, columns=cols)
        else:
            df_dados = pd.DataFrame(texto_paginas)

    df_texto = pd.DataFrame(texto_paginas)
    xlsx_out = OUT_DIR / f"{pdf_path.stem}_extraido.xlsx"

    with pd.ExcelWriter(xlsx_out, engine="openpyxl") as writer:
        df_dados.to_excel(writer, sheet_name="Dados_Extraidos", index=False)
        df_texto.to_excel(writer, sheet_name="Texto_Bruto", index=False)

    campos_imobiliarios = extrair_campos_imobiliarios(texto_paginas)

    return {
        "arquivo_xlsx": xlsx_out,
        "dados": df_dados,
        "texto": df_texto,
        "campos_imobiliarios": campos_imobiliarios,
    }