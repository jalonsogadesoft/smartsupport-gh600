import http.client
import json
import threading
import unittest

from app.api import IncidentServer, MAX_BODY_SIZE


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.server = IncidentServer(("127.0.0.1", 0))
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()
        self.connection = http.client.HTTPConnection(*self.server.server_address, timeout=2)

    def tearDown(self):
        self.connection.close()
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def request(self, method, path, body=None, headers=None):
        self.connection.request(method, path, body, headers or {})
        response = self.connection.getresponse()
        content_type = response.getheader("Content-Type")
        data = json.loads(response.read())
        self.assertEqual(content_type, "application/json; charset=utf-8")
        return response.status, data

    def test_health_and_incident_creation(self):
        self.assertEqual(self.request("GET", "/health"), (200, {"status": "ok"}))
        self.assertEqual(self.request("GET", "/incidents"), (200, []))
        body = json.dumps({"title": "  Acceso   bloqueado ", "description": "Falló",
                           "severity": "alta"}).encode("utf-8")
        status, incident = self.request("POST", "/incidents", body)
        self.assertEqual(status, 201)
        self.assertEqual(incident, {"id": 1, "title": "Acceso bloqueado",
                                    "description": "Falló", "severity": "alta",
                                    "category": "general", "status": "abierta"})
        self.assertEqual(self.request("GET", "/incidents"), (200, [incident]))

    def test_validation_does_not_create_incidents(self):
        invalid = [b"{", b"[]", b"null", b"\xff",
                   b'{"title":"Caso","description":"x","severity":[]}',
                   b'{"title":"Caso","description":"x","severity":"invalida"}',
                   b'{"title":"Caso","description":"x","severity":"alta","category":null}',
                   b'{"description":"x","severity":"alta"}']
        for body in invalid:
            with self.subTest(body=body):
                status, result = self.request("POST", "/incidents", body)
                self.assertEqual(status, 400)
                self.assertIn("error", result)
        self.assertEqual(self.request("GET", "/incidents"), (200, []))

    def test_duplicate_and_unknown_routes(self):
        body = json.dumps({"title": "Caso", "description": "x", "severity": "media"})
        self.assertEqual(self.request("POST", "/incidents", body)[0], 201)
        self.assertEqual(self.request("POST", "/incidents", body)[0], 400)
        self.assertEqual(self.request("GET", "/incidents")[1][0]["id"], 1)
        self.assertEqual(self.request("GET", "/missing")[0], 404)
        self.assertEqual(self.request("POST", "/missing", body)[0], 404)

    def test_large_body_rejected(self):
        self.assertEqual(self.request("POST", "/incidents", b"x" * (MAX_BODY_SIZE + 1))[0], 413)


if __name__ == "__main__":
    unittest.main()
