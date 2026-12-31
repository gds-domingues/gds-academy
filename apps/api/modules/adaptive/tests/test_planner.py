import unittest
from datetime import date, timedelta

from modules.adaptive.planner import plan


class TestPlanner(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 28)
        self.topics = [
            {"title": "Estudo", "minutes": 60, "reason": "Revisão"},
            {"title": "Simulado", "minutes": 90, "reason": "Preparação"},
        ]

    def test_90_dias(self):
        result = plan(self.today, self.today + timedelta(days=90), 45, [], self.topics)
        self.assertEqual(len(result["days"]), 90)
        self.assertEqual(result["days"][0]["reserve_minutes"], 9)
        self.assertEqual(result["overflow_minutes"], 0)
        self.assertEqual(self.topics[0]["minutes"], 60)

    def test_atraso(self):
        result = plan(self.today, self.today - timedelta(days=1), 45, [], self.topics)
        self.assertEqual(result, {"days": [], "overflow_minutes": 150})

    def test_minutos_insuficientes(self):
        result = plan(self.today, self.today + timedelta(days=5), 30, [], self.topics)
        self.assertEqual(result["overflow_minutes"], 30)

    def test_dia_descanso(self):
        result = plan(self.today, self.today + timedelta(days=10), 45, [0], self.topics)
        self.assertEqual(result["days"][0]["activities"], [])
        self.assertEqual(result["days"][7]["activities"], [])
        self.assertEqual(result["days"][1]["activities"][0]["minutes"], 36)
        self.assertEqual(result["days"][2]["activities"][0]["minutes"], 24)
