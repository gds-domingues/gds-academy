"""Testes de unidade de tests/load/metrics.py."""

from __future__ import annotations

import unittest

from metrics import summarize


class SummarizeTests(unittest.TestCase):
    def test_nearest_rank_com_vinte_valores_decrescentes(self) -> None:
        values = list(range(20, 0, -1))

        result = summarize(values)

        self.assertEqual(
            result,
            {"n": 20, "p50": 10.0, "p95": 19.0, "p99": 20.0, "max": 20.0},
        )

    def test_nearest_rank_arredonda_posto_para_cima(self) -> None:
        values = list(range(21, 0, -1))

        result = summarize(values)

        self.assertEqual(
            result,
            {"n": 21, "p50": 11.0, "p95": 20.0, "p99": 21.0, "max": 21.0},
        )

    def test_quatro_valores_usa_ultimo_elemento_em_p95_e_p99(self) -> None:
        result = summarize([40, 10, 30, 20])

        self.assertEqual(
            result,
            {"n": 4, "p50": 20.0, "p95": 40.0, "p99": 40.0, "max": 40.0},
        )

    def test_lista_com_um_valor(self) -> None:
        result = summarize([12.345])

        self.assertEqual(
            result,
            {"n": 1, "p50": 12.35, "p95": 12.35, "p99": 12.35, "max": 12.35},
        )

    def test_arredonda_somente_o_resultado_final(self) -> None:
        result = summarize([1.239, 2.999])

        self.assertEqual(
            result,
            {"n": 2, "p50": 1.24, "p95": 3.0, "p99": 3.0, "max": 3.0},
        )
        self.assertIsInstance(result["p50"], float)
        self.assertIsInstance(result["p95"], float)
        self.assertIsInstance(result["p99"], float)
        self.assertIsInstance(result["max"], float)
        self.assertIs(type(result["n"]), int)

    def test_aceita_zero_e_inteiros_sem_alterar_tipos_do_resumo(self) -> None:
        result = summarize([0, 0, 0])

        self.assertEqual(
            result,
            {"n": 3, "p50": 0.0, "p95": 0.0, "p99": 0.0, "max": 0.0},
        )

    def test_nao_altera_a_lista_de_entrada(self) -> None:
        values = [9.876, 1.234, 5.555, 3.333]
        original = values.copy()

        summarize(values)

        self.assertEqual(values, original)

    def test_rejeita_lista_vazia(self) -> None:
        with self.assertRaises(ValueError):
            summarize([])

    def test_rejeita_valores_nao_finitos(self) -> None:
        for invalid in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    summarize([1.0, invalid, 2.0])

    def test_rejeita_valores_negativos(self) -> None:
        for invalid in (-0.001, -1, -100.0):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    summarize([1.0, 2.0, invalid])

    def test_rejeita_negativo_que_nao_seria_selecionado(self) -> None:
        values = [-1.0] + list(range(1, 100))

        with self.assertRaises(ValueError):
            summarize(values)

    def test_rejeita_valores_nao_numericos_e_booleanos(self) -> None:
        for invalid in ("1.0", None, True, False, 1 + 2j):
            with self.subTest(invalid=invalid):
                with self.assertRaises(TypeError):
                    summarize([1.0, invalid])


if __name__ == "__main__":
    unittest.main()
