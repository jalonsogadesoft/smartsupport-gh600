"""API de ejemplo para uso local; las incidencias se guardan en memoria."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from app.incidents import create_incident, list_incidents


MAX_BODY_SIZE = 65536


class IncidentServer(HTTPServer):
    def __init__(self, server_address):
        super().__init__(server_address, IncidentHandler)
        self.incidents = []


class IncidentHandler(BaseHTTPRequestHandler):
    def respond(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, {"status": "ok"})
        elif self.path == "/incidents":
            self.respond(200, list_incidents(self.server.incidents))
        else:
            self.respond(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if self.path != "/incidents":
            self.respond(404, {"error": "Ruta no encontrada"})
            return

        length = self.headers.get("Content-Length")
        if length is None:
            self.respond(411, {"error": "Content-Length obligatorio"})
            return
        if not length.isascii() or not length.isdecimal():
            self.respond(400, {"error": "Content-Length no valido"})
            return
        if len(length) > 10 or int(length) > MAX_BODY_SIZE:
            self.respond(413, {"error": "Cuerpo demasiado grande"})
            return
        try:
            data = json.loads(self.rfile.read(int(length)))
        except (ValueError, UnicodeDecodeError):
            self.respond(400, {"error": "JSON no valido"})
            return
        if not isinstance(data, dict):
            self.respond(400, {"error": "Se esperaba un objeto JSON"})
            return
        if not isinstance(data.get("severity"), str):
            self.respond(400, {"error": "Severidad no valida"})
            return
        try:
            incident = create_incident(
                data.get("title"), data.get("description"), data["severity"],
                self.server.incidents, data.get("category", "general"))
        except ValueError as error:
            self.respond(400, {"error": str(error)})
            return
        self.respond(201, incident)


def main():
    with IncidentServer(("127.0.0.1", 8000)) as server:
        print("API disponible en http://127.0.0.1:8000", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
