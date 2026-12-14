"""Ids segun docs/CONTRATO_IDS.md. Sin dependencias externas."""
import re
import uuid

# Namespace fijo del proyecto: NO cambiar nunca, o todos los puntos de Qdrant cambian de id.
NAMESPACE_AEGIS = uuid.uuid5(uuid.NAMESPACE_DNS, "aegis.local")

_PATRONES = {
    "Tactic": r"TA\d{4}",
    "Technique": r"T\d{4}(\.\d{3})?",
    "Group": r"G\d{4}",
    "Software": r"S\d{4}",
    "Mitigation": r"(M\d{4}|D3-[A-Z0-9]+)",
    "CVE": r"CVE-\d{4}-\d{4,}",
    "CWE": r"CWE-\d+",
    "DetectionRule": r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
    "Product": r"[a-z0-9_.\-]+:[a-z0-9_.\-]+",
}
TIPOS = tuple(_PATRONES)


def normalizar_id(tipo: str, valor: str) -> str:
    """strip + mayusculas (Product y DetectionRule van en minusculas). Falla si el formato no cuadra."""
    if tipo not in _PATRONES:
        raise ValueError(f"tipo desconocido: {tipo!r} (validos: {', '.join(TIPOS)})")
    v = valor.strip()
    v = v.lower() if tipo in ("Product", "DetectionRule") else v.upper()
    if not re.fullmatch(_PATRONES[tipo], v):
        raise ValueError(f"{tipo}: id con formato invalido: {valor!r}")
    return v


def punto_id(tipo: str, entity_id: str, n_fragmento: int = 0) -> str:
    """UUID determinista del punto en Qdrant. Reingestar el mismo fragmento actualiza, no duplica."""
    eid = normalizar_id(tipo, entity_id)
    if n_fragmento < 0:
        raise ValueError("n_fragmento debe ser >= 0")
    return str(uuid.uuid5(NAMESPACE_AEGIS, f"{eid}#{n_fragmento}"))
