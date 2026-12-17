"""SmartSupport: pure-Python reference implementation (no dependencies)."""
import csv
import io
from collections import Counter
 
SEVERITIES = {"baja", "media", "alta", "critica"}
STATUSES = {"abierta", "en_progreso", "cerrada"}
 
 
def normalize_title(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("El titulo es obligatorio")
    return " ".join(value.strip().split())
 
 
def _title_comparison_key(value):
    return value.casefold()


def create_incident(title, description, severity, incidents, category="general"):
    title = normalize_title(title)
    if not isinstance(description, str) or not description.strip():
        raise ValueError("La descripcion es obligatoria")
    if severity not in SEVERITIES:
        raise ValueError("Severidad no valida")
    if not isinstance(category, str) or not category.strip():
        raise ValueError("La categoria es obligatoria")
    if any(_title_comparison_key(i["title"]) == _title_comparison_key(title) for i in incidents):
        raise ValueError("Incidencia duplicada")
    next_id = max((i["id"] for i in incidents), default=0) + 1
    incident = {"id": next_id, "title": title, "description": description.strip(),
                "severity": severity, "category": category.strip(), "status": "abierta"}
    incidents.append(incident)
    return incident
 
 
def list_incidents(incidents, status=None, category=None, text=None):
    if status is not None and status not in STATUSES:
        raise ValueError("Estado no valido")
    if text is not None:
        text = _title_comparison_key(text)
    return [i for i in incidents if (status is None or i["status"] == status)
            and (category is None or i["category"] == category)
            and (text is None or text in _title_comparison_key(i["title"]))]
 
 
def change_status(incidents, incident_id, status):
    if status not in STATUSES:
        raise ValueError("Estado no valido")
    for i in incidents:
        if i["id"] == incident_id:
            i["status"] = status
            return i
    raise ValueError("Incidencia no encontrada")
 
 
def sla_hours(severity):
    mapping = {"baja": 72, "media": 24, "alta": 8, "critica": 2}
    if severity not in mapping:
        raise ValueError("Severidad no valida")
    return mapping[severity]
 
 
def export_csv(incidents, severity=None):
    if severity is not None and (
            not isinstance(severity, str) or severity not in SEVERITIES):
        raise ValueError("Severidad no valida")
    output = io.StringIO()
    fields = ["id", "title", "description", "severity", "category", "status"]
    writer = csv.DictWriter(output, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    selected = (incident for incident in incidents
                if severity is None or incident["severity"] == severity)
    writer.writerows(selected)
    return output.getvalue()
 
 
def metrics(incidents):
    by_severity = Counter(i["severity"] for i in incidents)
    return {"total": len(incidents), "open": sum(i["status"] != "cerrada" for i in incidents),
            "critical": by_severity["critica"]}
