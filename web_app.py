import json
import os
import tempfile
from pathlib import Path
from uuid import uuid4

import pandas as pd
from flask import (
	Flask,
	after_this_request,
	jsonify,
	render_template,
	request,
	send_file,
	send_from_directory,
)
from werkzeug.utils import secure_filename

from exportador_pdf import gerar_pdf_cliente
from extrator_universal import OUT_DIR, extrair_pdf_universal

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024


@app.get("/")
def index():
	return render_template("index.html")


@app.post("/api/upload")
def upload():
	arquivo = request.files.get("file")
	if not arquivo or not arquivo.filename:
		return jsonify(error="Selecione um arquivo PDF ou Excel."), 400

	nome_seguro = secure_filename(arquivo.filename)
	extensao = Path(nome_seguro).suffix.lower()
	try:
		if extensao == ".pdf":
			with tempfile.NamedTemporaryFile(
				mode="wb", suffix=".pdf", prefix="upload_", dir=OUT_DIR, delete=False
			) as temporario:
				arquivo.save(temporario)
				caminho_pdf = Path(temporario.name)
			try:
				resultado = extrair_pdf_universal(caminho_pdf)
			finally:
				caminho_pdf.unlink(missing_ok=True)
			dados = resultado["dados"]
			campos = resultado.get("campos_imobiliarios", {})
			planilha_url = f"/downloads/{resultado['arquivo_xlsx'].name}"
		elif extensao == ".xlsx":
			dados = pd.read_excel(arquivo)
			campos = {}
			planilha_url = None
		else:
			return jsonify(error="Formato não suportado. Envie um PDF ou arquivo .xlsx."), 400

		colunas_texto = [coluna for coluna in dados.columns if dados[coluna].dtype == "object"]
		colunas_numericas = [
			coluna for coluna in dados.columns if pd.api.types.is_numeric_dtype(dados[coluna])
		]
		registros = json.loads(dados.to_json(orient="records", date_format="iso"))
		return jsonify(
			fields=campos,
			columns=[str(coluna) for coluna in dados.columns],
			text_columns=[str(coluna) for coluna in colunas_texto],
			numeric_columns=[str(coluna) for coluna in colunas_numericas],
			rows=registros,
			spreadsheet_url=planilha_url,
		)
	except Exception as erro:
		return jsonify(error=f"Não foi possível processar o arquivo: {erro}"), 400


@app.get("/downloads/<path:nome_arquivo>")
def baixar_planilha(nome_arquivo):
	if Path(nome_arquivo).name != nome_arquivo:
		return jsonify(error="Arquivo inválido."), 400
	return send_from_directory(OUT_DIR, nome_arquivo, as_attachment=True)


@app.post("/api/proposal")
def proposta():
	dados = request.get_json(silent=True) or {}
	caminho_pdf = OUT_DIR / f"proposta_{uuid4().hex}.pdf"
	try:
		gerar_pdf_cliente(dados, caminho_pdf)
	except (KeyError, TypeError, ValueError) as erro:
		caminho_pdf.unlink(missing_ok=True)
		return jsonify(error=f"Dados incompletos para gerar a proposta: {erro}"), 400
	except Exception as erro:
		caminho_pdf.unlink(missing_ok=True)
		return jsonify(error=f"Não foi possível gerar o PDF: {erro}"), 500

	numero = secure_filename(str(dados.get("numero_apto") or "sem_numero"))

	@after_this_request
	def remover_pdf(response):
		caminho_pdf.unlink(missing_ok=True)
		return response

	return send_file(
		caminho_pdf,
		as_attachment=True,
		download_name=f"proposta_apartamento_{numero}.pdf",
		mimetype="application/pdf",
	)


if __name__ == "__main__":
	app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=True)
