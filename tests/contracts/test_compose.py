import unittest

from check_compose import CONTRACT, validate


class ComposeContractTest(unittest.TestCase):
    def setUp(self):
        self.services = {name: {"healthcheck": {"test": ["CMD", "true"]}} for name in CONTRACT["services_required"]}
        self.config = {"services": self.services, "volumes": dict.fromkeys(CONTRACT["persistent_volumes"])}
        for name, deps in CONTRACT["dependencies"].items():
            self.services[name]["depends_on"] = {dep: {"condition": cond} for dep, cond in deps.items()}
        for name, volume in zip(["db", "redis", "api"], CONTRACT["persistent_volumes"]):
            self.services[name]["volumes"] = [{"source": volume}]
        self.services["proxy"]["ports"] = [{"host_ip": "127.0.0.1", "published": "8080", "target": 80}]

    def test_contract(self):
        self.assertEqual(validate(self.config), [])

    def test_exposure(self):
        self.services["db"]["ports"] = [{"target": 5432}]
        self.services["web"]["volumes"] = [{"source": "media_data"}]
        self.services["proxy"]["networks"] = self.services["db"]["networks"] = {"internal": None}
        self.assertEqual(len(validate(self.config)), 3)

    def test_startup(self):
        self.services["worker"]["depends_on"].clear()
        self.services["api"].pop("healthcheck")
        self.assertEqual(len(validate(self.config)), 3)
