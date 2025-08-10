"""
Testes Unitários — Data Pipeline
=================================
Execute com: python -m pytest tests/ -v
"""

import pytest
import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from data.data_pipeline import (
    PipelineConfig,
    generate_raw_data,
    validate,
    clean_and_transform,
    compute_kpis,
    run_pipeline,
    _detect_nivel,
)


@pytest.fixture(scope="module")
def cfg():
    return PipelineConfig(n_funcionarios=100, seed=0)


@pytest.fixture(scope="module")
def raw_df(cfg):
    return generate_raw_data(cfg)


@pytest.fixture(scope="module")
def clean_df(raw_df, cfg):
    return clean_and_transform(raw_df, cfg)


# ─────────────────────────────────────────────
# Geração de dados
# ─────────────────────────────────────────────

class TestGenerate:
    def test_row_count(self, raw_df, cfg):
        assert len(raw_df) == cfg.n_funcionarios

    def test_required_columns(self, raw_df):
        cols = {"id_funcionario", "setor", "cargo", "salario_bruto", "data_contratacao", "status"}
        assert cols.issubset(raw_df.columns)

    def test_unique_ids(self, raw_df):
        assert raw_df["id_funcionario"].nunique() == len(raw_df)

    def test_status_values(self, raw_df):
        assert set(raw_df["status"].unique()).issubset({"Ativo", "Desligado"})


# ─────────────────────────────────────────────
# Validação
# ─────────────────────────────────────────────

class TestValidate:
    def test_report_has_fields(self, raw_df, cfg):
        report = validate(raw_df, cfg)
        assert hasattr(report, "total_rows")
        assert hasattr(report, "negative_salaries")
        assert hasattr(report, "nulls_per_column")

    def test_total_rows(self, raw_df, cfg):
        report = validate(raw_df, cfg)
        assert report.total_rows == len(raw_df)


# ─────────────────────────────────────────────
# Limpeza
# ─────────────────────────────────────────────

class TestClean:
    def test_no_negative_salaries(self, clean_df):
        assert (clean_df["salario_bruto"] >= 0).all()

    def test_no_null_salaries(self, clean_df):
        assert clean_df["salario_bruto"].isna().sum() == 0

    def test_derived_columns(self, clean_df):
        assert "tempo_empresa_anos" in clean_df.columns
        assert "nivel" in clean_df.columns
        assert "faixa_etaria" in clean_df.columns

    def test_tempo_empresa_positive(self, clean_df):
        assert (clean_df["tempo_empresa_anos"] >= 0).all()


# ─────────────────────────────────────────────
# KPIs
# ─────────────────────────────────────────────

class TestKPIs:
    def test_kpi_keys(self, clean_df):
        kpis = compute_kpis(clean_df)
        expected = {"headcount", "turnover", "media_salarial", "mediana_salarial",
                    "tempo_medio", "pcd", "nps_interno", "gap_salarial"}
        assert expected.issubset(kpis.keys())

    def test_turnover_range(self, clean_df):
        kpis = compute_kpis(clean_df)
        assert 0 <= kpis["turnover"]["valor"] <= 100

    def test_headcount_positive(self, clean_df):
        kpis = compute_kpis(clean_df)
        assert kpis["headcount"]["valor"] > 0

    def test_media_salarial_positive(self, clean_df):
        kpis = compute_kpis(clean_df)
        assert kpis["media_salarial"]["valor"] > 0


# ─────────────────────────────────────────────
# Pipeline completo
# ─────────────────────────────────────────────

class TestPipeline:
    def test_run_pipeline_returns_tuple(self):
        df, kpis, report = run_pipeline(PipelineConfig(n_funcionarios=50, seed=1))
        assert isinstance(df, pd.DataFrame)
        assert isinstance(kpis, dict)
        assert len(df) > 0

    def test_pipeline_deterministic(self):
        cfg = PipelineConfig(n_funcionarios=50, seed=99)
        df1, kpis1, _ = run_pipeline(cfg)
        df2, kpis2, _ = run_pipeline(cfg)
        assert kpis1["headcount"]["valor"] == kpis2["headcount"]["valor"]


# ─────────────────────────────────────────────
# Auxiliares
# ─────────────────────────────────────────────

class TestHelpers:
    @pytest.mark.parametrize("cargo,esperado", [
        ("Desenvolvedor Jr", "Jr"),
        ("Tech Lead", "Gerente"),
        ("Head de Vendas", "Head"),
        ("Analista Financeiro", "Pleno"),
        ("Gerente de RH", "Gerente"),
    ])
    def test_detect_nivel(self, cargo, esperado):
        assert _detect_nivel(cargo) == esperado