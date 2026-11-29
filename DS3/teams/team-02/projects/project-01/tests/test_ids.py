import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "vector"))
from ids import normalizar_id, punto_id  # noqa: E402


def test_normaliza_mayusculas_y_espacios():
    assert normalizar_id("Technique", " t1021.002 ") == "T1021.002"
    assert normalizar_id("CVE", "cve-2024-3400") == "CVE-2024-3400"
    assert normalizar_id("Mitigation", "d3-fapa") == "D3-FAPA"


def test_product_y_sigma_en_minusculas():
    assert normalizar_id("Product", "PaloAltoNetworks:PAN-OS") == "paloaltonetworks:pan-os"
    u = "A4E3B1C2-0000-4000-8000-123456789ABC"
    assert normalizar_id("DetectionRule", u) == u.lower()


@pytest.mark.parametrize("tipo,valor", [
    ("Technique", "T12"), ("Technique", "T1021.2"), ("CVE", "CVE-24-1"),
    ("Group", "g16"), ("Tactic", "T1021"), ("DetectionRule", "no-es-uuid"),
])
def test_rechaza_formatos_invalidos(tipo, valor):
    with pytest.raises(ValueError):
        normalizar_id(tipo, valor)


def test_tipo_desconocido():
    with pytest.raises(ValueError):
        normalizar_id("Otra", "X")


def test_punto_id_es_uuid_determinista():
    a = punto_id("Technique", "T1566", 0)
    assert a == punto_id("Technique", " t1566 ", 0)      # misma entidad tras normalizar
    uuid.UUID(a)                                          # es UUID valido (lo exige Qdrant)
    assert a != punto_id("Technique", "T1566", 1)         # otro fragmento -> otro punto
    assert a != punto_id("Technique", "T1567", 0)


def test_punto_id_valor_fijo():
    # Si este test falla, alguien cambio NAMESPACE_AEGIS y se rompe la reingesta.
    assert punto_id("Technique", "T1566", 0) == str(
        uuid.uuid5(uuid.uuid5(uuid.NAMESPACE_DNS, "aegis.local"), "T1566#0"))
