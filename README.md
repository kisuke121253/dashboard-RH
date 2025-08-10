# ◈ HR Analytics Dashboard

> **People Intelligence para decisões estratégicas de RH.**  
> Dashboard analítico completo construído com Python · Dash · Plotly — pronto para produção.

---

## Visão Geral

O **HR Analytics Dashboard** transforma dados brutos de RH em inteligência acionável. Ele cobre o ciclo completo: ingestão de dados → validação → limpeza → cálculo de KPIs → visualizações interativas.

O projeto foi desenhado como referência de arquitetura para equipes que precisam evoluir de scripts analíticos isolados para uma plataforma analítica sustentável e apresentável a stakeholders de negócio.

---

## Funcionalidades

| Área | O que o dashboard entrega |
|------|--------------------------|
| **Headcount** | Volume de colaboradores ativos com drill-down por setor e nível |
| **Turnover** | Taxa anual e por setor com alertas de cor automáticos (verde / amarelo / vermelho) |
| **Remuneração** | Média, mediana e distribuição salarial por nível de carreira (violin plot) |
| **Diversidade** | Composição de gênero por setor e indicador de inclusão PcD |
| **Desempenho** | Distribuição de avaliações e gap salarial de gênero |
| **Recrutamento** | Tendência de contratações mensais com linha de média |
| **Desligamentos** | Análise de motivos com ranking visual |
| **Filtros** | Setor, ano de contratação e status filtram todos os gráficos e KPIs simultaneamente |

---

## Arquitetura

```
hr_dashboard/
│
├── app.py                   # Ponto de entrada — Dash App, layout, callbacks
│
├── data/
│   ├── __init__.py
│   └── data_pipeline.py     # Pipeline completo: geração → validação → limpeza → KPIs
│
├── components/
│   ├── __init__.py
│   ├── charts.py            # Todos os gráficos Plotly (design tokens centralizados)
│   └── kpi_cards.py         # Componentes de cartões KPI reutilizáveis
│
├── assets/
│   └── (CSS customizado, favicon — servidos automaticamente pelo Dash)
│
├── tests/
│   └── test_pipeline.py     # Testes unitários do pipeline de dados
│
├── requirements.txt
└── README.md
```

### Fluxo de Dados

```
[Fonte de dados]              [Pipeline Python]               [Interface Dash]
  HRIS / ERP       ──▶   generate_raw_data()    ──▶   Filtros (Dropdown / Radio)
  CSV / API              validate()                    │
  Banco de dados         clean_and_transform()   ◀── dcc.Store (estado reativo)
                         compute_kpis()                │
                                                  KPI Cards + 8 Gráficos Plotly
```

---

## Pré-requisitos

- Python **3.11+**
- pip

---

## Instalação e Execução

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/hr-analytics-dashboard.git
cd hr-analytics-dashboard

# 2. Crie e ative o ambiente virtual
python -m venv .venv
source .venv/bin/activate        # Linux / Mac
.venv\Scripts\activate           # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Execute
python app.py
```

Abra **http://localhost:8050** no navegador.

---

## Deploy em Produção

### Opção A — Gunicorn (Linux / Mac)
```bash
gunicorn app:server -b 0.0.0.0:8050 --workers 4
```

### Opção B — Waitress (Windows)
```bash
waitress-serve --host=0.0.0.0 --port=8050 app:server
```

### Opção C — Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8050
CMD ["gunicorn", "app:server", "-b", "0.0.0.0:8050"]
```

---

## Conectando Dados Reais

O projeto usa dados sintéticos por padrão. Para conectar ao seu HRIS ou banco de dados, substitua **apenas** a função `generate_raw_data()` em `data/data_pipeline.py`:

```python
# Exemplo com PostgreSQL
import psycopg2, pandas as pd

def generate_raw_data(cfg: PipelineConfig) -> pd.DataFrame:
    conn = psycopg2.connect("postgresql://user:pass@host/db")
    return pd.read_sql("SELECT * FROM vw_funcionarios", conn)
```

O pipeline de validação, limpeza e cálculo de KPIs é **agnóstico à fonte** e continuará funcionando sem alterações.

---

## KPIs Implementados

| KPI | Definição | Alerta |
|-----|-----------|--------|
| **Headcount Ativo** | Colaboradores com status = Ativo | — |
| **Turnover Anual** | Desligados / Total × 100 | > 15% → vermelho |
| **Média Salarial** | Média de salário dos ativos | — |
| **Mediana Salarial** | Mediana de salário dos ativos | — |
| **Tempo Médio de Casa** | Média de anos de empresa (ativos) | — |
| **Inclusão PcD** | % de colaboradores PcD entre ativos | — |
| **Desempenho Médio** | Média de avaliações 1–5 | — |
| **Gap Salarial de Gênero** | (Sal. Masc − Sal. Fem) / Sal. Masc × 100 | > 10% → vermelho |

---

## Pipeline de Dados — Detalhamento

### Etapas

1. **`generate_raw_data()`** — Simula extração de HRIS com ruído realista (nulos, negativos, outliers).
2. **`validate()`** — Produz um `ValidationReport` com contagem de nulos, salários negativos e datas inválidas.
3. **`clean_and_transform()`** — Imputação por mediana de cargo, features derivadas (nível, faixa etária, trimestre), padronização de strings.
4. **`compute_kpis()`** — Calcula todos os KPIs e retorna dicionário com valor, label, formato e cor.

### Substituição em Produção

```python
# Em data/data_pipeline.py, substitua apenas esta função:
def generate_raw_data(cfg: PipelineConfig) -> pd.DataFrame:
    # Conecte sua fonte real aqui
    ...
```

---

## Testes

```bash
python -m pytest tests/ -v
```

---

## Stack Tecnológica

| Tecnologia | Papel |
|-----------|-------|
| [Dash 2.x](https://dash.plotly.com) | Framework web reativo |
| [Plotly 5.x](https://plotly.com/python) | Gráficos interativos |
| [Pandas 2.x](https://pandas.pydata.org) | Manipulação e análise de dados |
| [NumPy](https://numpy.org) | Geração de dados e operações numéricas |
| [Gunicorn](https://gunicorn.org) | Servidor WSGI para produção |

---

## Roadmap

- [ ] Autenticação com `dash-auth` ou Okta
- [ ] Exportação de relatório em PDF
- [ ] Integração com Google Sheets via API
- [ ] Alertas por e-mail quando turnover ultrapassa threshold
- [ ] Modelo preditivo de risco de desligamento (Scikit-learn)
- [ ] Suporte a multi-tenant (múltiplas empresas)

---

## Licença

MIT License — uso livre para fins comerciais e educacionais.

---

> Desenvolvido como referência de arquitetura analítica para times de People Analytics.