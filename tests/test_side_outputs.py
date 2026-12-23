"""Tests SideOutputs (ADR-0014) — captura opcional de info interna.

Valida que passar `side_outputs=SideOutputs()` em `encode()` captura:
- Pre-pass features (ColumnFeatures, cadence_info, min_len)
- OBAT log + flag used_hint
- HCC trace + rede + seq_rle_runs
- Body bytes per coluna
- Multi-col: multi_info + per_col (com SideOutputs aninhados)
"""

from __future__ import annotations

from tcf import PipelineConfig, SideOutputs, encode, encoder
from tcf.core.online import TokLit
from tcf.column_features import ColumnFeatures


class TestSideOutputsSingleCol:
    def test_no_unused_analysis_or_log(self, monkeypatch):
        values = ["abc", "abcd", None, "abc", ""]
        cfg = PipelineConfig(pre_pass=False)

        def unexpected(*args, **kwargs):
            raise AssertionError("trabalho desnecessário no encode sem diagnóstico")

        with monkeypatch.context() as patch:
            patch.setattr(encoder, "analyze_column", unexpected)
            patch.setattr(TokLit, "__repr__", unexpected)
            text = encode(values, layers=cfg)

        side = SideOutputs()
        assert encode(values, layers=cfg, side_outputs=side) == text
        assert side.column_features.n_rows == 4
        assert side.column_features.n_unicas == 3
        assert side.cadence_detected is False
        assert side.min_len == 3
        assert "tokens:" in side.obat_log

    def test_side_outputs_captures_column_features(self):
        side = SideOutputs()
        encode(["abc", "abcd", "abcde"], side_outputs=side)
        assert isinstance(side.column_features, ColumnFeatures)
        assert side.column_features.n_rows == 3
        assert side.column_features.n_unicas == 3

    def test_side_outputs_captures_cadence_decision(self):
        side = SideOutputs()
        encode(["a", "b", "c"], side_outputs=side)
        assert side.cadence_detected in (True, False)
        assert isinstance(side.cadence_info, dict)

    def test_side_outputs_captures_min_len(self):
        side = SideOutputs()
        encode(["abc", "abcd"], side_outputs=side)
        assert isinstance(side.min_len, int)
        assert side.min_len >= 1

    def test_side_outputs_captures_obat_log(self):
        side = SideOutputs()
        encode(["abc", "abcd", "abcde"], side_outputs=side)
        assert isinstance(side.obat_log, str)
        assert len(side.obat_log) > 0
        assert isinstance(side.obat_used_hint, bool)

    def test_side_outputs_captures_hcc_trace_rede(self):
        side = SideOutputs()
        encode(["abc", "abcd", "abcde"], side_outputs=side)
        assert isinstance(side.hcc_trace, str)
        assert isinstance(side.hcc_rede, str)
        # Trace tem secoes
        assert "DETECTOR" in side.hcc_trace or len(side.hcc_trace) > 0

    def test_side_outputs_captures_seq_rle_runs(self):
        side = SideOutputs()
        # Dataset com cadencia gera seq_rle_runs (datetimes)
        encode(
            ["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"],
            side_outputs=side,
        )
        assert isinstance(side.seq_rle_runs, list)

    def test_side_outputs_captures_body_bytes(self):
        side = SideOutputs()
        text = encode(["a", "b", "c"], side_outputs=side)
        # `body_bytes` mede o CORPO; desde o ADR-0034 o wire leva `#TCF.8\n` por default,
        # entao o total = header + corpo. Confere pelas duas pontas.
        assert side.body_bytes == len(text.encode("utf-8")) - len(b"#TCF.8\n")
        assert side.body_bytes == len(
            encode(["a", "b", "c"], stamp=False).encode("utf-8")
        )


class TestSideOutputsMultiCol:
    def test_multi_info_populated(self):
        side = SideOutputs()
        encode({"x": ["1", "2"], "y": ["a", "b"]}, side_outputs=side)
        assert isinstance(side.multi_info, dict)
        assert side.multi_info["n_rows"] == 2
        assert side.multi_info["n_cols"] == 2
        assert side.multi_info["total_bytes"] > 0
        assert side.multi_info["header_bytes"] > 0
        assert side.multi_info["body_bytes"] > 0

    def test_per_col_has_all_columns(self):
        side = SideOutputs()
        encode({"a": ["1"], "b": ["2"], "c": ["3"]}, side_outputs=side)
        assert set(side.per_col.keys()) == {"a", "b", "c"}

    def test_per_col_nested_side_outputs(self):
        side = SideOutputs()
        encode({"col1": ["abc", "abcd", "abcde"]}, side_outputs=side)
        assert "col1" in side.per_col
        nested = side.per_col["col1"]
        assert isinstance(nested, SideOutputs)
        assert nested.column_features is not None
        assert nested.body_bytes is not None
        assert nested.obat_log is not None

    def test_multi_info_consistency(self):
        side = SideOutputs()
        text = encode({"a": ["x", "y"], "b": ["1", "2"]}, side_outputs=side)
        assert side.multi_info["total_bytes"] == len(text.encode("utf-8"))
        assert (
            side.multi_info["total_bytes"]
            == side.multi_info["header_bytes"] + side.multi_info["body_bytes"]
        )

    def test_single_col_fields_none_in_multi_container(self):
        """Multi container nao tem features per-coluna (vai em per_col)."""
        side = SideOutputs()
        encode({"x": ["1", "2"]}, side_outputs=side)
        assert side.column_features is None
        assert side.obat_log is None
        assert side.hcc_trace is None


class TestTraceOptIn:
    """Só um pedido de diagnóstico deve montar o trace e a rede do HCC."""

    def test_sem_side_outputs_nao_constroi_trace(self):
        import tcf.composicional.syntax as syn_mod

        chamadas = []
        orig_t, orig_r = syn_mod.build_trace, syn_mod.build_rede
        syn_mod.build_trace = lambda *a, **k: (
            chamadas.append("trace") or orig_t(*a, **k)
        )
        syn_mod.build_rede = lambda *a, **k: chamadas.append("rede") or orig_r(*a, **k)
        try:
            encode([f"registro-{i}" for i in range(200)])
            assert chamadas == [], f"telemetria construida sem side_outputs: {chamadas}"
            encode([f"registro-{i}" for i in range(200)], side_outputs=SideOutputs())
            assert "trace" in chamadas and "rede" in chamadas, (
                f"telemetria NAO construida COM side_outputs: {chamadas}"
            )
        finally:
            syn_mod.build_trace, syn_mod.build_rede = orig_t, orig_r

    def test_com_side_outputs_o_trace_continua_vindo(self):
        vals = [f"pedido {i} do lote {i % 7} com item {i % 3}" for i in range(300)]
        side = SideOutputs()
        encode(vals, side_outputs=side)
        assert side.hcc_trace, "hcc_trace vazio"
        assert side.hcc_rede, "hcc_rede vazio"

    def test_byte_identico_com_e_sem(self):
        """O diagnóstico preserva o texto emitido."""
        for vals in (
            [f"SKU-{i:05d}" for i in range(300)],
            ["true", "false"] * 150,
            [f"usuario{i}@empresa.com.br" for i in range(300)],
        ):
            side = SideOutputs()
            assert encode(vals) == encode(vals, side_outputs=side)
