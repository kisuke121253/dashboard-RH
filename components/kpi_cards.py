"""
KPI Components
==============
Funções que retornam os componentes Dash para os cartões de KPIs.
"""

from dash import html


def _fmt(valor, fmt: str) -> str:
    if fmt == "currency":
        s = f"R$ {valor:,.2f}"
        return s.replace(",", "X").replace(".", ",").replace("X", ".")
    if fmt == "pct":
        return f"{valor:.1f}%"
    if fmt == "float":
        return f"{valor:.2f}"
    if fmt == "int":
        return f"{int(valor):,}".replace(",", ".")
    return str(valor)


COR_MAP = {
    "blue":   ("#EBF5FB", "#1B4F8A"),
    "green":  ("#E9F7EF", "#1E8449"),
    "red":    ("#FDEDEC", "#C0392B"),
    "orange": ("#FEF9E7", "#D35400"),
    "purple": ("#F5EEF8", "#7D3C98"),
    "teal":   ("#E8F8F5", "#17A589"),
}

ARROW_UP   = "↑"
ARROW_DOWN = "↓"


def kpi_card(kpi: dict, delta: float | None = None) -> html.Div:
    """
    Renderiza um cartão de KPI com ícone de tendência opcional.

    Args:
        kpi  : dicionário com chaves valor, label, fmt, cor
        delta: variação percentual em relação ao período anterior (opcional)
    """
    bg, fg = COR_MAP.get(kpi["cor"], ("#F8FAFC", "#1A2332"))
    valor_fmt = _fmt(kpi["valor"], kpi["fmt"])

    delta_el = None
    if delta is not None:
        arrow = ARROW_UP if delta >= 0 else ARROW_DOWN
        d_cor = "#1E8449" if delta >= 0 else "#C0392B"
        delta_el = html.Span(
            f"{arrow} {abs(delta):.1f}% vs período anterior",
            style={"fontSize": "11px", "color": d_cor, "marginTop": "4px", "display": "block"},
        )

    return html.Div(
        style={
            "backgroundColor": bg,
            "border": f"1px solid {fg}22",
            "borderLeft": f"4px solid {fg}",
            "borderRadius": "10px",
            "padding": "20px 24px",
            "flex": "1",
            "minWidth": "160px",
            "boxShadow": "0 2px 8px rgba(0,0,0,0.06)",
            "transition": "box-shadow .2s",
        },
        children=[
            html.P(kpi["label"], style={"margin": "0 0 6px 0", "fontSize": "12px", "color": "#5D6D7E", "fontWeight": "600", "letterSpacing": ".5px", "textTransform": "uppercase"}),
            html.H2(valor_fmt, style={"margin": "0", "fontSize": "26px", "fontWeight": "700", "color": fg, "lineHeight": "1"}),
            delta_el or html.Span(),
        ],
    )


def kpi_row(kpis: dict, keys: list[str]) -> html.Div:
    """Renderiza uma fileira horizontal de cartões de KPI."""
    return html.Div(
        style={"display": "flex", "gap": "16px", "flexWrap": "wrap", "marginBottom": "24px"},
        children=[kpi_card(kpis[k]) for k in keys if k in kpis],
    )