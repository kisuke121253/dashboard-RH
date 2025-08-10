"""
Chart Builder
=============
Centraliza a criação de todos os gráficos Plotly do dashboard.
Cada função recebe o DataFrame limpo e retorna uma figura Plotly pronta.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ─────────────────────────────────────────────
# Design tokens — paleta corporativa coesa
# ─────────────────────────────────────────────
PALETTE = {
    "primary":   "#1B4F8A",   # Azul marinho
    "secondary": "#2E86C1",
    "accent":    "#17A589",   # Verde-azulado
    "warning":   "#E67E22",
    "danger":    "#C0392B",
    "neutral":   "#5D6D7E",
    "bg":        "#F8FAFC",
    "surface":   "#FFFFFF",
    "text":      "#1A2332",
    "muted":     "#7F8C9A",
}

SEQUENTIAL = ["#D6EAF8", "#AED6F1", "#7FB3D3", "#5499C2", "#2E86C1", "#1B4F8A"]
CATEGORICAL = ["#1B4F8A", "#17A589", "#E67E22", "#C0392B", "#8E44AD", "#2C3E50"]

FONT = "Inter, system-ui, sans-serif"

BASE_LAYOUT = dict(
    font_family=FONT,
    font_color=PALETTE["text"],
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(t=48, b=36, l=36, r=24),
    legend=dict(
        orientation="h",
        yanchor="bottom", y=1.02,
        xanchor="right", x=1,
        font_size=11,
    ),
    hoverlabel=dict(bgcolor=PALETTE["surface"], font_size=12, font_family=FONT),
)


def _apply_base(fig: go.Figure, title: str = "") -> go.Figure:
    fig.update_layout(**BASE_LAYOUT, title_text=title, title_font_size=14, title_font_color=PALETTE["text"])
    fig.update_xaxes(showgrid=False, linecolor="#E5E9F0", tickfont_color=PALETTE["muted"])
    fig.update_yaxes(gridcolor="#EEF1F5", linecolor="rgba(0,0,0,0)", tickfont_color=PALETTE["muted"])
    return fig


# ─────────────────────────────────────────────
# Gráfico 1 – Contratações por Mês (tendência)
# ─────────────────────────────────────────────

def fig_contratacoes_por_mes(df: pd.DataFrame) -> go.Figure:
    df_m = (
        df["mes_contratacao"]
        .value_counts()
        .sort_index()
        .reset_index()
    )
    df_m.columns = ["Mês", "Contratações"]
    df_m["Mês"] = df_m["Mês"].astype(str)

    fig = go.Figure()
    fig.add_bar(
        x=df_m["Mês"],
        y=df_m["Contratações"],
        marker_color=PALETTE["primary"],
        marker_line_width=0,
        opacity=0.85,
        name="Contratações",
        hovertemplate="<b>%{x}</b><br>Contratações: %{y}<extra></extra>",
    )
    # Linha de média
    media = df_m["Contratações"].mean()
    fig.add_hline(
        y=media, line_dash="dot", line_color=PALETTE["accent"],
        annotation_text=f"Média: {media:.0f}",
        annotation_position="top right",
        annotation_font_color=PALETTE["accent"],
    )
    return _apply_base(fig, "Contratações por Mês")


# ─────────────────────────────────────────────
# Gráfico 2 – Distribuição por Setor (donut)
# ─────────────────────────────────────────────

def fig_distribuicao_setor(df: pd.DataFrame) -> go.Figure:
    df_s = df[df["status"] == "Ativo"]["setor"].value_counts().reset_index()
    df_s.columns = ["Setor", "Total"]

    fig = go.Figure(go.Pie(
        labels=df_s["Setor"],
        values=df_s["Total"],
        hole=0.55,
        marker_colors=CATEGORICAL,
        textinfo="label+percent",
        textfont_size=11,
        hovertemplate="<b>%{label}</b><br>Funcionários: %{value}<br>(%{percent})<extra></extra>",
    ))
    fig.update_layout(
        **BASE_LAYOUT,
        title_text="Headcount por Setor",
        title_font_size=14,
        annotations=[dict(text="Ativos", x=0.5, y=0.5, font_size=13, showarrow=False, font_color=PALETTE["muted"])],
    )
    return fig


# ─────────────────────────────────────────────
# Gráfico 3 – Turnover por Setor (barras horizontais)
# ─────────────────────────────────────────────

def fig_turnover_setor(df: pd.DataFrame) -> go.Figure:
    df_t = (
        df.groupby("setor")
        .apply(lambda g: (g["status"] == "Desligado").mean() * 100)
        .reset_index()
    )
    df_t.columns = ["Setor", "Turnover (%)"]
    df_t = df_t.sort_values("Turnover (%)", ascending=True)

    colors = [PALETTE["danger"] if v > 20 else PALETTE["warning"] if v > 15 else PALETTE["accent"]
              for v in df_t["Turnover (%)"]]

    fig = go.Figure(go.Bar(
        y=df_t["Setor"],
        x=df_t["Turnover (%)"],
        orientation="h",
        marker_color=colors,
        marker_line_width=0,
        text=df_t["Turnover (%)"].apply(lambda x: f"{x:.1f}%"),
        textposition="outside",
        textfont_color=PALETTE["muted"],
        hovertemplate="<b>%{y}</b><br>Turnover: %{x:.1f}%<extra></extra>",
    ))
    return _apply_base(fig, "Taxa de Turnover por Setor")


# ─────────────────────────────────────────────
# Gráfico 4 – Dispersão Salário × Tempo de Casa
# ─────────────────────────────────────────────

def fig_salario_vs_tempo(df: pd.DataFrame) -> go.Figure:
    df_a = df[df["status"] == "Ativo"].copy()

    fig = px.scatter(
        df_a,
        x="tempo_empresa_anos",
        y="salario_bruto",
        color="setor",
        color_discrete_sequence=CATEGORICAL,
        opacity=0.65,
        hover_data={"cargo": True, "id_funcionario": True},
        labels={"tempo_empresa_anos": "Tempo de Casa (anos)", "salario_bruto": "Salário (R$)", "setor": "Setor"},
    )
    # Linha de tendência
    fig.update_traces(marker_size=6)
    return _apply_base(fig, "Salário × Tempo de Casa")


# ─────────────────────────────────────────────
# Gráfico 5 – Distribuição Salarial por Nível (violin)
# ─────────────────────────────────────────────

def fig_distribuicao_salarial(df: pd.DataFrame) -> go.Figure:
    df_a = df[df["status"] == "Ativo"]
    ordem = ["Jr", "Pleno", "Sr", "Gerente", "Head"]
    presentes = [n for n in ordem if n in df_a["nivel"].values]

    fig = go.Figure()
    for i, nivel in enumerate(presentes):
        subset = df_a[df_a["nivel"] == nivel]["salario_bruto"]
        fig.add_trace(go.Violin(
            y=subset,
            name=nivel,
            box_visible=True,
            meanline_visible=True,
            fillcolor=CATEGORICAL[i % len(CATEGORICAL)],
            opacity=0.7,
            line_color=CATEGORICAL[i % len(CATEGORICAL)],
            hovertemplate=f"<b>{nivel}</b><br>Salário: R$ %{{y:,.0f}}<extra></extra>",
        ))
    return _apply_base(fig, "Distribuição Salarial por Nível")


# ─────────────────────────────────────────────
# Gráfico 6 – Motivos de Desligamento (barras)
# ─────────────────────────────────────────────

def fig_motivos_desligamento(df: pd.DataFrame) -> go.Figure:
    df_d = df[df["status"] == "Desligado"]["motivo_desligamento"].value_counts().reset_index()
    df_d.columns = ["Motivo", "Total"]
    df_d = df_d.sort_values("Total", ascending=True)

    fig = go.Figure(go.Bar(
        y=df_d["Motivo"],
        x=df_d["Total"],
        orientation="h",
        marker_color=PALETTE["secondary"],
        marker_line_width=0,
        text=df_d["Total"],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Total: %{x}<extra></extra>",
    ))
    return _apply_base(fig, "Motivos de Desligamento")


# ─────────────────────────────────────────────
# Gráfico 7 – Diversidade por Gênero (barras empilhadas por setor)
# ─────────────────────────────────────────────

def fig_diversidade_genero(df: pd.DataFrame) -> go.Figure:
    df_a = df[df["status"] == "Ativo"]
    df_g = (
        df_a.groupby(["setor", "genero"])
        .size()
        .reset_index(name="Total")
    )
    generos = df_g["genero"].unique()
    setores = df_g["setor"].unique()

    fig = go.Figure()
    cores_gen = {"Masculino": PALETTE["primary"], "Feminino": PALETTE["accent"], "Não informado": PALETTE["neutral"]}
    for gen in generos:
        sub = df_g[df_g["genero"] == gen].set_index("setor").reindex(setores).fillna(0)
        fig.add_bar(
            x=setores, y=sub["Total"].values,
            name=gen, marker_color=cores_gen.get(gen, PALETTE["neutral"]),
            hovertemplate=f"<b>%{{x}}</b><br>{gen}: %{{y}}<extra></extra>",
        )
    fig.update_layout(barmode="stack")
    return _apply_base(fig, "Diversidade de Gênero por Setor")


# ─────────────────────────────────────────────
# Gráfico 8 – Avaliação de Desempenho (histograma)
# ─────────────────────────────────────────────

def fig_avaliacao_desempenho(df: pd.DataFrame) -> go.Figure:
    df_a = df[df["status"] == "Ativo"]
    contagem = df_a["avaliacao_desempenho"].value_counts().sort_index().reset_index()
    contagem.columns = ["Nota", "Total"]

    cores = [PALETTE["danger"], PALETTE["warning"], PALETTE["neutral"], PALETTE["secondary"], PALETTE["accent"]]
    fig = go.Figure(go.Bar(
        x=contagem["Nota"].astype(str),
        y=contagem["Total"],
        marker_color=cores,
        marker_line_width=0,
        text=contagem["Total"],
        textposition="outside",
        hovertemplate="Nota <b>%{x}</b><br>Funcionários: %{y}<extra></extra>",
    ))
    return _apply_base(fig, "Distribuição de Avaliação de Desempenho")