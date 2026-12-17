import unittest
from app.incidents import (SEVERITIES, create_incident, list_incidents, change_status,
                           sla_hours, export_csv, metrics)
 
 
class IncidentTests(unittest.TestCase):
    def setUp(self):
        self.items = []
 
    def test_create_and_filter(self):
        create_incident("  Acceso   bloqueado ", "No entra", "alta", self.items, "identidad")
        self.assertEqual(self.items[0]["title"], "Acceso bloqueado")
        self.assertEqual(len(list_incidents(self.items, category="identidad")), 1)

    def test_search_title_with_filters(self):
        self.items = [
            {"title": "Error VPN", "status": "abierta", "category": "red"},
            {"title": "error vpn", "status": "cerrada", "category": "red"},
            {"title": "VPN lenta", "status": "abierta", "category": "acceso"},
            {"title": "Otro error", "status": "abierta", "category": "red"},
        ]
        self.assertEqual(list_incidents(self.items, text="VPN"), self.items[:3])
        self.assertEqual(list_incidents(self.items, text="vpn", status="cerrada"), self.items[1:2])
        self.assertEqual(list_incidents(self.items, text="vpn", category="red"), self.items[:2])
        self.assertEqual(list_incidents(self.items, text="vpn", status="abierta",
                                        category="red"), self.items[:1])
        self.assertEqual(list_incidents(self.items, text="inexistente"), [])
        self.assertEqual(list_incidents(self.items, text=""), self.items)
        self.assertEqual(list_incidents(self.items), self.items)
        with self.assertRaises(ValueError):
            list_incidents(self.items, text="vpn", status="invalido")
 
    def test_duplicate_case_insensitive(self):
        create_incident("Error VPN", "Fallo", "media", self.items)
        with self.assertRaises(ValueError):
            create_incident(" error vpn ", "Fallo nuevo", "media", self.items)
 
    def test_validation(self):
        with self.assertRaises(ValueError):
            create_incident("", "x", "alta", self.items)
        with self.assertRaises(ValueError):
            create_incident("Caso", "x", "urgentisima", self.items)
 
    def test_sla(self):
        expected = {"baja": 72, "media": 24, "alta": 8, "critica": 2}
        self.assertEqual(SEVERITIES, set(expected))
        for severity, hours in expected.items():
            with self.subTest(severity=severity):
                self.assertEqual(sla_hours(severity), hours)
        with self.assertRaises(ValueError):
            sla_hours("invalida")
 
    def test_status_and_metrics(self):
        item = create_incident("Caso", "x", "critica", self.items)
        change_status(self.items, item["id"], "cerrada")
        self.assertEqual(metrics(self.items), {"total": 1, "open": 0, "critical": 1})
 
    def test_csv(self):
        create_incident("Caso", "x", "baja", self.items)
        text = export_csv(self.items)
        self.assertIn("title,description", text)
        self.assertIn("Caso", text)
 
 
if __name__ == "__main__":
    unittest.main()
