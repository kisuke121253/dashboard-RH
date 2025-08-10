"""
HR Analytics Dashboard — Aplicação Principal
=============================================
Ponto de entrada do dashboard. Instancia o app Dash, define o layout
e registra todos os callbacks interativos.

Uso:
    python app.py
    Abra http://localhost:8050 no navegador.
"""

import io
import dash
from dash import dcc, html, Input, Output, callback
import pandas as pd

# Módulos internos
from data.data_pipeline import run_pipeline, PipelineConfig
from components.charts import (
    fig_contratacoes_por_mes,
    fig_distribuicao_setor,
    fig_turnover_setor,
    fig_salario_vs_tempo,
    fig_distribuicao_salarial,
    fig_motivos_desligamento,
    fig_diversidade_genero,
    fig_avaliacao_desempenho,
)
from components.kpi_cards import kpi_row

# ─────────────────────────────────────────────
# 1. Pipeline de dados
# ─────────────────────────────────────────────
cfg = PipelineConfig(n_funcionarios=500, seed=42)
df_global, kpis_global, validation_report = run_pipeline(cfg)

SETORES_OPCOES = [{"label": s, "value": s} for s in sorted(df_global["setor"].unique())]
ANOS_OPCOES    = [{"label": str(a), "value": a} for a in sorted(df_global["ano_contratacao"].unique())]

# ─────────────────────────────────────────────
# 2. Instância do App
# ─────────────────────────────────────────────
app = dash.Dash(
    __name__,
    title="HR Analytics",
    suppress_callback_exceptions=True,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server   # Expose para Gunicorn / produção


# ─────────────────────────────────────────────
# 3. Helpers de Layout
# ─────────────────────────────────────────────

def section_header(title: str, subtitle: str = "") -> html.Div:
    return html.Div(
        style={"borderBottom": "2px solid #EEF1F5", "marginBottom": "20px", "paddingBottom": "12px"},
        children=[
            html.H3(title, style={"margin": "0 0 4px 0", "fontSize": "16px", "fontWeight": "700", "color": "#1A2332"}),
            html.P(subtitle, style={"margin": "0", "fontSize": "12px", "color": "#7F8C9A"}) if subtitle else None,
        ],
    )


def card(children, span: int = 1) -> html.Div:
    """Cartão genérico de gráfico no grid."""
    return html.Div(
        children,
        style={
            "backgroundColor": "#FFFFFF",
            "borderRadius": "12px",
            "padding": "20px",
            "boxShadow": "0 2px 12px rgba(0,0,0,0.06)",
            "gridColumn": f"span {span}",
        },
    )


def graph_card(fig, title: str, subtitle: str = "", span: int = 1) -> html.Div:
    return card([
        section_header(title, subtitle),
        dcc.Graph(figure=fig, config={"displayModeBar": False}, style={"height": "300px"}),
    ], span=span)


# ─────────────────────────────────────────────
# 4. Layout
# ─────────────────────────────────────────────

def build_layout() -> html.Div:
    return html.Div(
        style={
            "fontFamily": "Inter, system-ui, sans-serif",
            "backgroundColor": "#F0F4F8",
            "minHeight": "100vh",
            "padding": "0",
        },
        children=[

            # ── Topbar ──────────────────────────────────
            html.Div(
                style={
                    "backgroundColor": "#1B4F8A",
                    "padding": "16px 32px",
                    "display": "flex",
                    "alignItems": "center",
                    "justifyContent": "space-between",
                    "boxShadow": "0 2px 8px rgba(0,0,0,0.2)",
                },
                children=[
                    html.Div([
                        html.Span("◈ ", style={"color": "#17A589", "fontSize": "20px"}),
                        html.Span("HR Analytics", style={"color": "#FFFFFF", "fontSize": "20px", "fontWeight": "700", "letterSpacing": "-.5px"}),
                        html.Span(" · People Intelligence", style={"color": "#AED6F1", "fontSize": "13px", "marginLeft": "8px"}),
                    ]),
                    html.Div(
                        id="last-update",
                        style={"color": "#AED6F1", "fontSize": "12px"},
                        children=f"Base: {len(df_global)} registros  ·  Validação: {'✓ OK' if validation_report.is_valid else '⚠ Avisos'}",
                    ),
                ],
            ),

            # ── Corpo principal ──────────────────────────
            html.Div(
                style={"maxWidth": "1400px", "margin": "0 auto", "padding": "28px 24px"},
                children=[

                    # Filtros
                    html.Div(
                        style={
                            "backgroundColor": "#FFFFFF",
                            "borderRadius": "10px",
                            "padding": "16px 24px",
                            "marginBottom": "24px",
                            "display": "flex",
                            "gap": "24px",
                            "alignItems": "center",
                            "flexWrap": "wrap",
                            "boxShadow": "0 1px 6px rgba(0,0,0,0.05)",
                        },
                        children=[
                            html.Div([
                                html.Label("Setor", style={"fontSize": "11px", "fontWeight": "600", "color": "#5D6D7E", "textTransform": "uppercase", "letterSpacing": ".5px", "display": "block", "marginBottom": "6px"}),
                                dcc.Dropdown(
                                    id="filtro-setor",
                                    options=[{"label": "Todos", "value": "Todos"}] + SETORES_OPCOES,
                                    value="Todos",
                                    clearable=False,
                                    style={"width": "200px", "fontSize": "13px"},
                                ),
                            ]),
                            html.Div([
                                html.Label("Ano de Contratação", style={"fontSize": "11px", "fontWeight": "600", "color": "#5D6D7E", "textTransform": "uppercase", "letterSpacing": ".5px", "display": "block", "marginBottom": "6px"}),
                                dcc.Dropdown(
                                    id="filtro-ano",
                                    options=[{"label": "Todos", "value": 0}] + ANOS_OPCOES,
                                    value=0,
                                    clearable=False,
                                    style={"width": "180px", "fontSize": "13px"},
                                ),
                            ]),
                            html.Div([
                                html.Label("Status", style={"fontSize": "11px", "fontWeight": "600", "color": "#5D6D7E", "textTransform": "uppercase", "letterSpacing": ".5px", "display": "block", "marginBottom": "6px"}),
                                dcc.RadioItems(
                                    id="filtro-status",
                                    options=[
                                        {"label": " Todos", "value": "Todos"},
                                        {"label": " Ativos", "value": "Ativo"},
                                        {"label": " Desligados", "value": "Desligado"},
                                    ],
                                    value="Todos",
                                    inline=True,
                                    style={"fontSize": "13px", "color": "#1A2332"},
                                    inputStyle={"marginRight": "4px", "marginLeft": "12px"},
                                ),
                            ]),
                        ],
                    ),

                    # KPIs
                    html.Div(id="kpi-container"),

                    # Grid de gráficos — linha 1
                    html.Div(
                        style={
                            "display": "grid",
                            "gridTemplateColumns": "repeat(2, 1fr)",
                            "gap": "20px",
                            "marginBottom": "20px",
                        },
                        children=[
                            html.Div(id="chart-contratacoes"),
                            html.Div(id="chart-setor"),
                        ],
                    ),

                    # Grid de gráficos — linha 2
                    html.Div(
                        style={
                            "display": "grid",
                            "gridTemplateColumns": "repeat(2, 1fr)",
                            "gap": "20px",
                            "marginBottom": "20px",
                        },
                        children=[
                            html.Div(id="chart-turnover-setor"),
                            html.Div(id="chart-motivos"),
                        ],
                    ),

                    # Grid de gráficos — linha 3
                    html.Div(
                        style={
                            "display": "grid",
                            "gridTemplateColumns": "repeat(2, 1fr)",
                            "gap": "20px",
                            "marginBottom": "20px",
                        },
                        children=[
                            html.Div(id="chart-salario-tempo"),
                            html.Div(id="chart-salarial-dist"),
                        ],
                    ),

                    # Grid de gráficos — linha 4
                    html.Div(
                        style={
                            "display": "grid",
                            "gridTemplateColumns": "repeat(2, 1fr)",
                            "gap": "20px",
                            "marginBottom": "32px",
                        },
                        children=[
                            html.Div(id="chart-genero"),
                            html.Div(id="chart-desempenho"),
                        ],
                    ),

                    # Footer
                    html.Div(
                        style={"textAlign": "center", "paddingTop": "16px", "borderTop": "1px solid #E5E9F0"},
                        children=[
                            html.P(
                                "HR Analytics Dashboard · Dados simulados para fins de demonstração",
                                style={"fontSize": "11px", "color": "#AAB7C4", "margin": "0"},
                            )
                        ],
                    ),
                ],
            ),

            # Store para dados filtrados
            dcc.Store(id="store-df-json"),
        ],
    )


app.layout = build_layout()


# ─────────────────────────────────────────────
# 5. Callbacks
# ─────────────────────────────────────────────

@callback(
    Output("store-df-json", "data"),
    Input("filtro-setor",  "value"),
    Input("filtro-ano",    "value"),
    Input("filtro-status", "value"),
)
def filtrar_dados(setor, ano, status):
    df = df_global.copy()
    if setor != "Todos":
        df = df[df["setor"] == setor]
    if ano != 0:
        df = df[df["ano_contratacao"] == ano]
    if status != "Todos":
        df = df[df["status"] == status]

    # Converte tipos não-serializáveis pelo ujson antes de to_json()
    # pd.Period e pd.Categorical causam OverflowError no ujson
    for col in df.columns:
        if hasattr(df[col], "dt") and hasattr(df[col].dt, "to_timestamp"):
            # Coluna Period → string "2023-01"
            try:
                df[col] = df[col].astype(str)
            except Exception:
                pass
        elif str(df[col].dtype) == "category":
            df[col] = df[col].astype(str)

    return df.to_json(date_format="iso", orient="split")


@callback(
    Output("kpi-container", "children"),
    Input("store-df-json", "data"),
)
def atualizar_kpis(json_data):
    from data.data_pipeline import compute_kpis
    df = pd.read_json(io.StringIO(json_data), orient="split")
    if df.empty:
        return html.P("Nenhum dado para os filtros selecionados.", style={"color": "#C0392B"})
    kpis = compute_kpis(df)
    keys_row1 = ["headcount", "turnover", "media_salarial", "mediana_salarial"]
    keys_row2 = ["tempo_medio", "pcd", "nps_interno", "gap_salarial"]
    return html.Div([kpi_row(kpis, keys_row1), kpi_row(kpis, keys_row2)])


def _rebuild_charts(json_data):
    df = pd.read_json(io.StringIO(json_data), orient="split")
    if df.empty:
        empty = html.P("Sem dados.", style={"color": "#AAB7C4", "padding": "40px", "textAlign": "center"})
        return [empty] * 8

    # Converter colunas de data
    if "mes_contratacao" in df.columns:
        df["mes_contratacao"] = df["mes_contratacao"].astype(str).apply(
            lambda x: pd.Period(x) if x != "NaT" else None
        )

    return [
        fig_contratacoes_por_mes(df),
        fig_distribuicao_setor(df),
        fig_turnover_setor(df),
        fig_motivos_desligamento(df),
        fig_salario_vs_tempo(df),
        fig_distribuicao_salarial(df),
        fig_diversidade_genero(df),
        fig_avaliacao_desempenho(df),
    ]


@callback(
    Output("chart-contratacoes",  "children"),
    Output("chart-setor",         "children"),
    Output("chart-turnover-setor","children"),
    Output("chart-motivos",       "children"),
    Output("chart-salario-tempo", "children"),
    Output("chart-salarial-dist", "children"),
    Output("chart-genero",        "children"),
    Output("chart-desempenho",    "children"),
    Input("store-df-json", "data"),
)
def atualizar_graficos(json_data):
    figs = _rebuild_charts(json_data)
    titles = [
        ("Contratações por Mês", "Volume mensal de novas admissões"),
        ("Headcount por Setor",  "Distribuição de colaboradores ativos"),
        ("Turnover por Setor",   "Taxa de desligamento (vermelho > 20%)"),
        ("Motivos de Desligamento", ""),
        ("Salário × Tempo de Casa", "Correlação entre remuneração e senioridade"),
        ("Distribuição Salarial por Nível", "Análise de equidade por faixa de carreira"),
        ("Diversidade de Gênero por Setor", ""),
        ("Avaliação de Desempenho", "Distribuição de notas (1–5)"),
    ]

    cards = []
    for fig, (title, subtitle) in zip(figs, titles):
        if isinstance(fig, go_Figure := type(figs[0])):
            cards.append(graph_card(fig, title, subtitle))
        else:
            cards.append(fig)
    return cards


# Import necessário para type check interno
import plotly.graph_objects as _go


# ─────────────────────────────────────────────
# 6. Entrypoint
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, port=8050)