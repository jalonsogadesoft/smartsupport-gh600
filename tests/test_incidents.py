import csv
import io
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

    def test_title_comparison_and_whitespace(self):
        item = create_incident("  Straße \t bloqueada  ", "Fallo", "media", self.items)
        self.assertEqual(item["title"], "Straße bloqueada")
        with self.assertRaisesRegex(ValueError, "^Incidencia duplicada$"):
            create_incident("STRASSE   BLOQUEADA", "Fallo", "media", self.items)
        self.assertEqual(list_incidents(self.items, text="STRASSE"), [item])
        self.assertEqual(list_incidents(self.items, text=" Straße "), [])
        self.assertEqual(list_incidents(self.items, text=""), [item])

    def test_existing_titles_are_not_normalized_for_comparison(self):
        self.items = [{"id": 1, "title": " Error  VPN ", "status": "abierta",
                       "category": "red"}]
        self.assertEqual(list_incidents(self.items, text="error vpn"), [])
        item = create_incident("Error VPN", "Fallo", "media", self.items)
        self.assertEqual(item["title"], "Error VPN")

    def test_title_validation_precedes_other_validation(self):
        for title in ("", " \t\n ", None, 123):
            with self.subTest(title=title):
                with self.assertRaisesRegex(ValueError, "^El titulo es obligatorio$"):
                    create_incident(title, "", "invalida", self.items, "")
        create_incident("Caso", "Fallo", "media", self.items)
        with self.assertRaisesRegex(ValueError, "^La descripcion es obligatoria$"):
            create_incident("caso", "", "media", self.items)
 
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
 
    def test_csv_filter_by_severity(self):
        for severity in sorted(SEVERITIES):
            create_incident(f"Caso {severity}", "Descripcion", severity, self.items)

        for severity in SEVERITIES:
            with self.subTest(severity=severity):
                rows = list(csv.DictReader(io.StringIO(
                    export_csv(self.items, severity=severity))))
                self.assertEqual([row["severity"] for row in rows], [severity])

        self.assertEqual(
            len(list(csv.DictReader(io.StringIO(export_csv(self.items))))),
            len(SEVERITIES))

    def test_csv_filter_validation_and_empty_results(self):
        for severity in ("urgente", "", 123, []):
            with self.subTest(severity=severity):
                with self.assertRaisesRegex(ValueError, "^Severidad no valida$"):
                    export_csv(self.items, severity=severity)

        self.assertEqual(
            export_csv(self.items, severity="critica"),
            "id,title,description,severity,category,status\r\n")
        self.assertEqual(
            export_csv([]),
            "id,title,description,severity,category,status\r\n")

    def test_csv_filter_escapes_fields(self):
        create_incident('Caso, "especial"', 'Linea 1\nLinea 2', "alta", self.items)
        rows = list(csv.DictReader(io.StringIO(
            export_csv(self.items, severity="alta"))))
        self.assertEqual(rows[0]["title"], 'Caso, "especial"')
        self.assertEqual(rows[0]["description"], "Linea 1\nLinea 2")

 
if __name__ == "__main__":
    unittest.main()
