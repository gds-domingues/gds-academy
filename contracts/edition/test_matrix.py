import json
import unittest
from matrix import HERE, coverage, demo, quota


class EditionTest(unittest.TestCase):
    def test_quota(self):
        for n in range(1, 2001):
            k = quota(n)
            self.assertGreater(n * k, 10000)
            self.assertTrue(k == 40 or (k - 1) * n <= 10000)
        for n in (0, -3, True, 1.5):
            with self.assertRaises(ValueError):
                quota(n)

    def test_demo(self):
        example = demo()
        self.assertEqual(
            example, json.loads((HERE / "demo.json").read_text(encoding="utf8"))
        )
        self.assertEqual(len(example["chapters"]), 2)
        for chapter in example["chapters"].values():
            self.assertEqual(len(chapter), 3)
            self.assertEqual(sum(o["families"] for o in chapter.values()), 40)
            self.assertTrue(all(o["references"] for o in chapter.values()))

    def test_equal_distribution(self):
        form = json.loads((HERE / "editorial.json").read_text(encoding="utf8"))
        self.assertEqual(coverage(form, [])["state"], "pending")
        form.update(
            state="confirmed",
            confirmed_by="editor",
            confirmed_at="2026-01-01",
            edition_id="fixture",
            exam_version="fixture",
            title="Fixture",
            language="pt-BR",
            source_inventory=["sample"],
            domains=["a"],
            chapters=[
                {"id": i, "assessable": True, "objectives": ["goal"]} for i in range(25)
            ],
        )
        form["authorization"] = dict(
            reference="local",
            confirmed_by="editor",
            process=True,
            adapt=True,
            display=True,
        )
        rows = [
            dict(
                origin="production",
                edition_id="fixture",
                current=True,
                authorized=True,
                reference_checked=True,
                state="published",
                reviewer="b",
                author="a",
                family=str(i),
                objective="goal",
                chapter=i // 401,
            )
            for i in range(10025)
        ]
        self.assertEqual(coverage(form, rows)["state"], "balanced")
        self.assertEqual(coverage(form, rows + rows)["published"], 10025)
        extra = dict(rows[0], family="extra")
        self.assertEqual(coverage(form, [*rows, extra])["state"], "incomplete")
        self.assertEqual(
            coverage(form, [*rows, dict(extra, state="approved")])["chapters"][0][
                "reserve"
            ],
            1,
        )
        self.assertEqual(
            coverage(form, [*rows, dict(rows[0], chapter=1)])["conflicts"], 1
        )
        for change in (
            dict(origin="demo"),
            dict(current=False),
            dict(authorized=False),
            dict(reviewer="a"),
            dict(reference_checked=False),
            dict(state="draft"),
        ):
            self.assertEqual(
                coverage(form, [*rows[1:], dict(rows[0], **change)])["published"], 10024
            )
