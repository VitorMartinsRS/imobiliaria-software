const currency = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });
const inputIds = [
  'valor_apartamento', 'financiamento', 'subsidio', 'morar_bem', 'saldo', 'sinal',
  'valor_intercalada', 'qtd_chaves', 'valor_chave', 'qtd_parcelas', 'valor_a_parcelar',
];
let tableRows = [];
let tableColumns = [];
let textColumns = [];
let numericColumns = [];
let toastTimeout;

const byId = (id) => document.getElementById(id);
const numberValue = (id) => Math.max(0, Number(byId(id).value) || 0);

function showToast(message) {
  const toast = byId('toast');
  toast.textContent = message;
  toast.classList.add('is-visible');
  clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => toast.classList.remove('is-visible'), 4500);
}

function updateCalculations() {
  const apartment = numberValue('valor_apartamento');
  const financing = numberValue('financiamento');
  const subsidy = numberValue('subsidio');
  const morarBem = numberValue('morar_bem');
  const intercalated = numberValue('valor_intercalada');
  const keys = Math.max(1, Math.floor(numberValue('qtd_chaves')));
  const keyValue = numberValue('valor_chave');
  const installments = Math.max(1, Math.floor(numberValue('qtd_parcelas')));
  const installmentTotal = numberValue('valor_a_parcelar');
  const intercalatedTotal = 2 * intercalated;
  const keyTotal = keys * keyValue;
  const preKeys = intercalatedTotal + keyTotal + installmentTotal;
  const entranceTotal = morarBem + preKeys;
  const dataOutput = apartment - financing - subsidy - morarBem;
  const commission = apartment * 0.04;

  byId('total_intercaladas').textContent = currency.format(intercalatedTotal);
  byId('total_chaves').textContent = currency.format(keyTotal);
  byId('valor_parcela').textContent = currency.format(installmentTotal / installments);
  byId('total_entrada').textContent = currency.format(entranceTotal);
  byId('pre_chaves').textContent = currency.format(preKeys);
  byId('saida_de_dados').textContent = currency.format(dataOutput);
  byId('comissao').textContent = currency.format(commission);
  byId('liquido').textContent = currency.format(apartment - commission);
}

function applyPdfFields(fields) {
  const mapping = {
    titulo: 'titulo', numero_apto: 'numero_apto', valor_apartamento: 'valor_apartamento',
    financiamento: 'financiamento', subsidio: 'subsidio', morar_bem: 'morar_bem',
    saldo: 'saldo', sinal: 'sinal', valor_intercalada: 'valor_intercalada',
    valor_chave: 'valor_chave', total_parcelas: 'valor_a_parcelar',
    quantidade_parcelas: 'qtd_parcelas',
  };
  for (const [source, target] of Object.entries(mapping)) {
    if (fields[source] !== null && fields[source] !== undefined && fields[source] !== '') {
      byId(target).value = fields[source];
    }
  }
  updateCalculations();
}

function setSelectOptions(select, values, placeholder) {
  select.replaceChildren();
  const first = document.createElement('option');
  first.value = '';
  first.textContent = placeholder;
  select.append(first);
  for (const value of values) {
    const option = document.createElement('option');
    option.value = value;
    option.textContent = value;
    select.append(option);
  }
  select.disabled = values.length === 0;
}

function renderSelects() {
  const filterColumn = byId('filter-column');
  const oldFilterColumn = filterColumn.value;
  setSelectOptions(filterColumn, textColumns, 'Sem filtro');
  filterColumn.value = textColumns.includes(oldFilterColumn) ? oldFilterColumn : '';
  updateFilterValues();

  const chartColumn = byId('chart-column');
  const oldChartColumn = chartColumn.value;
  const groupColumns = [...textColumns, ...tableColumns.filter((column) => !textColumns.includes(column))];
  setSelectOptions(chartColumn, groupColumns, 'Selecione uma coluna');
  chartColumn.value = groupColumns.includes(oldChartColumn) ? oldChartColumn : (textColumns[0] || groupColumns[0] || '');

  const metricColumn = byId('metric-column');
  const oldMetricColumn = metricColumn.value;
  setSelectOptions(metricColumn, numericColumns, 'Selecione uma métrica');
  metricColumn.value = numericColumns.includes(oldMetricColumn) ? oldMetricColumn : (numericColumns[0] || '');
}

function updateFilterValues() {
  const selectedColumn = byId('filter-column').value;
  const uniqueValues = selectedColumn
    ? [...new Set(tableRows.map((row) => row[selectedColumn]).filter((value) => value !== null && value !== undefined).map(String))].sort()
    : [];
  setSelectOptions(byId('filter-value'), uniqueValues, 'Todos');
}

function filteredRows() {
  const column = byId('filter-column').value;
  const value = byId('filter-value').value;
  if (!column || !value) return tableRows;
  return tableRows.filter((row) => String(row[column]) === value);
}

function renderTable(rows) {
  const table = byId('data-table');
  const head = document.createElement('thead');
  const headRow = document.createElement('tr');
  for (const column of tableColumns) {
    const cell = document.createElement('th');
    cell.textContent = column;
    headRow.append(cell);
  }
  head.append(headRow);

  const body = document.createElement('tbody');
  if (rows.length === 0) {
    const row = document.createElement('tr');
    const cell = document.createElement('td');
    cell.colSpan = Math.max(tableColumns.length, 1);
    cell.className = 'empty-cell';
    cell.textContent = tableRows.length ? 'Nenhum registro corresponde ao filtro.' : 'Importe um PDF ou Excel para visualizar os dados.';
    row.append(cell);
    body.append(row);
  } else {
    for (const record of rows.slice(0, 100)) {
      const row = document.createElement('tr');
      for (const column of tableColumns) {
        const cell = document.createElement('td');
        const value = record[column];
        cell.textContent = value === null || value === undefined ? '—' : String(value);
        row.append(cell);
      }
      body.append(row);
    }
  }
  table.replaceChildren(head, body);
}

function renderChart(rows) {
  const chart = byId('chart');
  chart.replaceChildren();
  const groupColumn = byId('chart-column').value;
  const metricColumn = byId('metric-column').value;
  if (!groupColumn || !metricColumn || rows.length === 0) return;

  const totals = new Map();
  for (const row of rows) {
    const label = String(row[groupColumn] ?? '(vazio)');
    totals.set(label, (totals.get(label) || 0) + (Number(row[metricColumn]) || 0));
  }
  const items = [...totals.entries()].sort((a, b) => b[1] - a[1]).slice(0, 12);
  const maxValue = Math.max(...items.map((item) => Math.abs(item[1])), 1);
  for (const [label, value] of items) {
    const row = document.createElement('div');
    row.className = 'chart-row';
    const name = document.createElement('span');
    name.className = 'chart-label';
    name.textContent = label;
    const track = document.createElement('span');
    track.className = 'chart-track';
    const bar = document.createElement('span');
    bar.className = 'chart-bar';
    bar.style.width = `${Math.max(1, Math.abs(value) / maxValue * 100)}%`;
    track.append(bar);
    const amount = document.createElement('span');
    amount.className = 'chart-value';
    amount.textContent = currency.format(value);
    row.append(name, track, amount);
    chart.append(row);
  }
}

function renderData() {
  const rows = filteredRows();
  byId('data-count').textContent = tableRows.length
    ? `${rows.length} de ${tableRows.length} linhas · ${tableColumns.length} colunas`
    : 'Nenhum arquivo importado';
  renderTable(rows);
  renderChart(rows);
}

async function uploadSelectedFile(file) {
  if (!file) return;
  const status = byId('upload-status');
  status.className = 'notice';
  status.textContent = `Processando ${file.name}…`;
  byId('file-input').disabled = true;
  const form = new FormData();
  form.append('file', file);
  try {
    const response = await fetch('/api/upload', { method: 'POST', body: form });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Não foi possível processar o arquivo.');
    tableRows = result.rows || [];
    tableColumns = result.columns || [];
    textColumns = result.text_columns || [];
    numericColumns = result.numeric_columns || [];
    applyPdfFields(result.fields || {});
    renderSelects();
    renderData();
    if (result.spreadsheet_url) {
      byId('download-xlsx').href = result.spreadsheet_url;
      byId('download-xlsx').classList.remove('is-hidden');
    } else {
      byId('download-xlsx').classList.add('is-hidden');
    }
    status.className = 'notice is-success';
    status.textContent = `${file.name} importado com sucesso.`;
  } catch (error) {
    status.className = 'notice is-error';
    status.textContent = error.message;
  } finally {
    byId('file-input').disabled = false;
    byId('file-input').value = '';
  }
}

function proposalData() {
  const apartment = numberValue('valor_apartamento');
  const financing = numberValue('financiamento');
  const subsidy = numberValue('subsidio');
  const morarBem = numberValue('morar_bem');
  const intercalated = numberValue('valor_intercalada');
  const keyCount = Math.max(1, Math.floor(numberValue('qtd_chaves')));
  const keyValue = numberValue('valor_chave');
  const installmentCount = Math.max(1, Math.floor(numberValue('qtd_parcelas')));
  const installmentTotal = numberValue('valor_a_parcelar');
  const intercalatedTotal = 2 * intercalated;
  const keyTotal = keyCount * keyValue;
  const preKeys = intercalatedTotal + keyTotal + installmentTotal;
  return {
    titulo: byId('titulo').value,
    numero_apto: byId('numero_apto').value,
    valor_apartamento: apartment,
    financiamento: financing,
    subsidio: subsidy,
    morar_bem: morarBem,
    saldo: numberValue('saldo'),
    sinal: numberValue('sinal'),
    qtd_intercaladas: 2,
    valor_intercalada: intercalated,
    total_intercaladas: intercalatedTotal,
    qtd_chaves: keyCount,
    valor_chave: keyValue,
    total_chaves: keyTotal,
    qtd_parcelas: installmentCount,
    valor_a_parcelar: installmentTotal,
    valor_parcela: installmentTotal / installmentCount,
    total_parcelas: installmentTotal,
    pre_chaves: preKeys,
    total_entrada: morarBem + preKeys,
    saida_de_dados: apartment - financing - subsidy - morarBem,
    comissao_imobiliaria: apartment * 0.04,
  };
}

for (const id of inputIds) byId(id).addEventListener('input', updateCalculations);
byId('file-input').addEventListener('change', (event) => uploadSelectedFile(event.target.files[0]));
byId('filter-column').addEventListener('change', () => { updateFilterValues(); renderData(); });
byId('filter-value').addEventListener('change', renderData);
byId('chart-column').addEventListener('change', renderData);
byId('metric-column').addEventListener('change', renderData);

const dropArea = byId('drop-area');
dropArea.addEventListener('dragover', (event) => { event.preventDefault(); dropArea.classList.add('is-dragging'); });
dropArea.addEventListener('dragleave', () => dropArea.classList.remove('is-dragging'));
dropArea.addEventListener('drop', (event) => {
  event.preventDefault();
  dropArea.classList.remove('is-dragging');
  uploadSelectedFile(event.dataTransfer.files[0]);
});

byId('download-pdf').addEventListener('click', async () => {
  const button = byId('download-pdf');
  button.disabled = true;
  button.textContent = 'Gerando PDF…';
  try {
    const response = await fetch('/api/proposal', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(proposalData()),
    });
    if (!response.ok) {
      const result = await response.json();
      throw new Error(result.error || 'Não foi possível gerar a proposta.');
    }
    const file = await response.blob();
    const url = URL.createObjectURL(file);
    const link = document.createElement('a');
    link.href = url;
    link.download = `proposta_apartamento_${byId('numero_apto').value || 'sem_numero'}.pdf`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.innerHTML = '<span aria-hidden="true">↓</span> Gerar proposta PDF';
  }
});

updateCalculations();
renderData();