"""
HR Analytics Data Pipeline
===========================
Responsável por geração, validação, limpeza e transformação dos dados de RH.
Em produção, substituir generate_raw_data() pela conexão com o banco de dados real.
"""

import pandas as pd
import numpy as np
from dataclasses import dataclass
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("hr_pipeline")


# ─────────────────────────────────────────────
# 1. SCHEMA & CONSTANTS
# ─────────────────────────────────────────────

SETORES = ["TI", "Vendas", "Marketing", "RH", "Financeiro", "Operações"]
CARGOS = {
    "TI":         ["Desenvolvedor Jr", "Desenvolvedor Sr", "DevOps", "Data Engineer", "Tech Lead"],
    "Vendas":     ["SDR", "Account Executive", "Gerente de Contas", "Head de Vendas"],
    "Marketing":  ["Analista de Marketing", "Designer", "Growth Hacker", "Gerente de Marketing"],
    "RH":         ["Analista de RH", "Recruiter", "HRBP", "Gerente de RH"],
    "Financeiro": ["Analista Financeiro", "Controller", "Contador", "CFO"],
    "Operações":  ["Analista de Operações", "Coordenador", "Gerente de Operações"],
}
FAIXAS_SALARIO = {
    "Jr":        (3_500,  6_000),
    "Pleno":     (6_000, 10_000),
    "Sr":        (10_000, 18_000),
    "Gerente":   (12_000, 22_000),
    "Head":      (18_000, 35_000),
}
MOTIVOS_DESLIGAMENTO = [
    "Pedido de demissão", "Demissão sem justa causa",
    "Demissão por justa causa", "Acordo mútuo", "Aposentadoria",
]


@dataclass
class PipelineConfig:
    n_funcionarios: int = 500
    seed: int = 42
    start_date: str = "2022-01-01"
    end_date: str = "2024-12-31"
    turnover_rate: float = 0.18   # 18% de desligamentos
    pcd_rate: float = 0.05
    min_salary: float = 1_500.0


# ─────────────────────────────────────────────
# 2. GERAÇÃO DE DADOS BRUTOS (Mock / Seed)
# ─────────────────────────────────────────────

def generate_raw_data(cfg: PipelineConfig) -> pd.DataFrame:
    """
    Gera um DataFrame simulando uma extração bruta de HRIS/ERP.
    Contém inconsistências propositais para demonstrar o pipeline de limpeza.
    """
    rng = np.random.default_rng(cfg.seed)
    n = cfg.n_funcionarios

    setores = rng.choice(SETORES, size=n)
    cargos  = [rng.choice(CARGOS[s]) for s in setores]

    # Salários: ruído gaussiano por faixa, com alguns outliers
    salarios = []
    for cargo in cargos:
        nivel = _detect_nivel(cargo)
        lo, hi = FAIXAS_SALARIO.get(nivel, (4_000, 8_000))
        sal = rng.uniform(lo, hi)
        salarios.append(round(sal, 2))

    datas_contratacao = pd.to_datetime(
        rng.integers(
            pd.Timestamp(cfg.start_date).value // 10**6,
            pd.Timestamp(cfg.end_date).value   // 10**6,
            size=n,
        ),
        unit="ms",
    )

    status_choices = rng.choice(
        ["Ativo", "Desligado"],
        size=n,
        p=[1 - cfg.turnover_rate, cfg.turnover_rate],
    )

    # Introduz dados sujos para o pipeline de limpeza
    salarios_sujos = salarios.copy()
    idx_negativos = rng.choice(n, size=int(n * 0.01), replace=False)
    idx_nulos     = rng.choice(n, size=int(n * 0.02), replace=False)
    for i in idx_negativos:
        salarios_sujos[i] = -abs(salarios_sujos[i])
    for i in idx_nulos:
        salarios_sujos[i] = np.nan

    motivos = [
        rng.choice(MOTIVOS_DESLIGAMENTO) if s == "Desligado" else None
        for s in status_choices
    ]

    df = pd.DataFrame({
        "id_funcionario":    [f"EMP-{i+1:04d}" for i in range(n)],
        "setor":             setores,
        "cargo":             cargos,
        "salario_bruto":     salarios_sujos,
        "data_contratacao":  datas_contratacao,
        "status":            status_choices,
        "motivo_desligamento": motivos,
        "pcd":               rng.choice([True, False], size=n, p=[cfg.pcd_rate, 1 - cfg.pcd_rate]),
        "genero":            rng.choice(["Masculino", "Feminino", "Não informado"], size=n, p=[0.52, 0.43, 0.05]),
        "idade":             rng.integers(22, 62, size=n),
        "avaliacao_desempenho": rng.choice([1, 2, 3, 4, 5], size=n, p=[0.05, 0.10, 0.30, 0.40, 0.15]),
    })

    logger.info(f"[generate_raw_data] {len(df)} registros gerados (seed={cfg.seed})")
    return df


def _detect_nivel(cargo: str) -> str:
    cargo_lower = cargo.lower()
    if any(k in cargo_lower for k in ["head", "cfo", "cto", "coo"]):
        return "Head"
    if any(k in cargo_lower for k in ["gerente", "tech lead"]):
        return "Gerente"
    if any(k in cargo_lower for k in [" sr", "sênior", "senior"]):
        return "Sr"
    if any(k in cargo_lower for k in [" jr", "junior", "júnior"]):
        return "Jr"
    return "Pleno"


# ─────────────────────────────────────────────
# 3. VALIDAÇÃO
# ─────────────────────────────────────────────

@dataclass
class ValidationReport:
    total_rows: int
    nulls_per_column: dict
    negative_salaries: int
    invalid_dates: int
    is_valid: bool

    def __str__(self):
        issues = []
        if self.negative_salaries:
            issues.append(f"  ⚠  {self.negative_salaries} salário(s) negativo(s)")
        for col, cnt in self.nulls_per_column.items():
            if cnt:
                issues.append(f"  ⚠  {cnt} nulo(s) em '{col}'")
        if not issues:
            return f"✅ Dataset válido — {self.total_rows} linhas"
        return "Relatório de Validação:\n" + "\n".join(issues)


def validate(df: pd.DataFrame, cfg: PipelineConfig) -> ValidationReport:
    nulls = df.isnull().sum().to_dict()
    neg   = int((df["salario_bruto"] < 0).sum()) if "salario_bruto" in df.columns else 0

    try:
        invalid_dates = int(pd.to_datetime(df["data_contratacao"], errors="coerce").isna().sum())
    except Exception:
        invalid_dates = 0

    valid = (neg == 0) and all(v == 0 for k, v in nulls.items() if k != "motivo_desligamento")

    report = ValidationReport(
        total_rows=len(df),
        nulls_per_column={k: int(v) for k, v in nulls.items()},
        negative_salaries=neg,
        invalid_dates=invalid_dates,
        is_valid=valid,
    )
    logger.info(f"[validate] {report}")
    return report


# ─────────────────────────────────────────────
# 4. LIMPEZA / TRANSFORMAÇÃO
# ─────────────────────────────────────────────

def clean_and_transform(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
    """
    Aplica regras de negócio e sanitiza o DataFrame bruto.
    Retorna um DataFrame analítico pronto para os KPIs.
    """
    df = df.copy()

    # 4.1 – Salários inválidos → imputação pela mediana do cargo
    mediana_por_cargo = (
        df.loc[df["salario_bruto"] > 0, ["cargo", "salario_bruto"]]
        .groupby("cargo")["salario_bruto"]
        .median()
    )
    mask_invalido = (df["salario_bruto"].isna()) | (df["salario_bruto"] < cfg.min_salary)
    df.loc[mask_invalido, "salario_bruto"] = (
        df.loc[mask_invalido, "cargo"].map(mediana_por_cargo)
    )
    # Fallback global
    df["salario_bruto"].fillna(df["salario_bruto"].median(), inplace=True)
    logger.info(f"[clean] {mask_invalido.sum()} salários corrigidos por imputação")

    # 4.2 – Datas
    df["data_contratacao"] = pd.to_datetime(df["data_contratacao"], errors="coerce")
    df.dropna(subset=["data_contratacao"], inplace=True)

    # 4.3 – Features derivadas
    today = pd.Timestamp.today()
    df["tempo_empresa_anos"] = ((today - df["data_contratacao"]).dt.days / 365.25).round(1)
    df["mes_contratacao"]    = df["data_contratacao"].dt.to_period("M")
    df["ano_contratacao"]    = df["data_contratacao"].dt.year
    df["trimestre"]          = df["data_contratacao"].dt.to_period("Q").astype(str)
    df["nivel"]              = df["cargo"].apply(_detect_nivel)
    df["faixa_etaria"]       = pd.cut(
        df["idade"],
        bins=[0, 30, 40, 50, 100],
        labels=["< 30", "30-40", "40-50", "> 50"],
    )

    # 4.4 – Padronização categórica
    df["status"]  = df["status"].str.strip().str.title()
    df["setor"]   = df["setor"].str.strip()
    df["genero"]  = df["genero"].str.strip()

    logger.info(f"[clean] Pipeline concluído — {len(df)} linhas prontas")
    return df.reset_index(drop=True)


# ─────────────────────────────────────────────
# 5. CÁLCULO DE KPIs
# ─────────────────────────────────────────────

def compute_kpis(df: pd.DataFrame) -> dict:
    """
    Retorna um dicionário com todos os KPIs do dashboard.
    Cada KPI possui: valor, label, variação (delta) e cor de alerta.
    """
    total       = len(df)
    ativos      = df[df["status"] == "Ativo"]
    desligados  = df[df["status"] == "Desligado"]

    turnover    = len(desligados) / total * 100
    media_sal   = ativos["salario_bruto"].mean()
    mediana_sal = ativos["salario_bruto"].median()
    tempo_medio = ativos["tempo_empresa_anos"].mean()
    headcount   = len(ativos)
    pcd_pct     = ativos["pcd"].mean() * 100
    nps_interno = ativos["avaliacao_desempenho"].mean()  # proxy de engajamento

    # Gap salarial de gênero (simplificado)
    gap = _gender_pay_gap(ativos)

    # Distribuição de turnover por setor
    turnover_setor = (
        df.groupby("setor")
        .apply(lambda g: (g["status"] == "Desligado").mean() * 100)
        .round(1)
        .to_dict()
    )

    kpis = {
        "headcount":      {"valor": headcount,           "label": "Headcount Ativo",        "fmt": "int",      "cor": "blue"},
        "turnover":       {"valor": round(turnover, 1),  "label": "Turnover Anual (%)",      "fmt": "pct",      "cor": "red" if turnover > 15 else "green"},
        "media_salarial": {"valor": round(media_sal, 2), "label": "Média Salarial (R$)",     "fmt": "currency", "cor": "green"},
        "mediana_salarial":{"valor": round(mediana_sal,2),"label":"Mediana Salarial (R$)",   "fmt": "currency", "cor": "green"},
        "tempo_medio":    {"valor": round(tempo_medio,1),"label": "Tempo Médio de Casa (anos)","fmt": "float",  "cor": "orange"},
        "pcd":            {"valor": round(pcd_pct, 1),   "label": "Inclusão PcD (%)",        "fmt": "pct",      "cor": "purple"},
        "nps_interno":    {"valor": round(nps_interno,2),"label": "Desempenho Médio (1-5)",  "fmt": "float",    "cor": "teal"},
        "gap_salarial":   {"valor": gap,                 "label": "Gap Salarial Gênero (%)", "fmt": "pct",      "cor": "red" if abs(gap) > 10 else "orange"},
        "turnover_setor": turnover_setor,
    }
    logger.info(f"[kpis] Turnover={turnover:.1f}% | Headcount={headcount} | Média Salarial=R${media_sal:,.0f}")
    return kpis


def _gender_pay_gap(df: pd.DataFrame) -> float:
    """Diferença percentual de salário médio: (Masculino - Feminino) / Masculino * 100."""
    try:
        masc = df[df["genero"] == "Masculino"]["salario_bruto"].mean()
        fem  = df[df["genero"] == "Feminino"]["salario_bruto"].mean()
        return round((masc - fem) / masc * 100, 1)
    except Exception:
        return 0.0


# ─────────────────────────────────────────────
# 6. PONTO DE ENTRADA DO PIPELINE
# ─────────────────────────────────────────────

def run_pipeline(cfg: Optional[PipelineConfig] = None) -> tuple[pd.DataFrame, dict, ValidationReport]:
    """
    Executa o pipeline completo e retorna:
      - df_clean    : DataFrame analítico
      - kpis        : dicionário de KPIs
      - report      : relatório de validação
    """
    if cfg is None:
        cfg = PipelineConfig()

    raw_df  = generate_raw_data(cfg)
    report  = validate(raw_df, cfg)
    df      = clean_and_transform(raw_df, cfg)
    kpis    = compute_kpis(df)

    return df, kpis, report


if __name__ == "__main__":
    df, kpis, report = run_pipeline()
    print(report)
    print("\nKPIs principais:")
    for k, v in kpis.items():
        if isinstance(v, dict) and "valor" in v:
            print(f"  {v['label']:35s}: {v['valor']}")