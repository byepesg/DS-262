import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "vector"))
from sparse import tokens, vector_disperso  # noqa: E402


def test_palabras_vacias_fuera_en_ambos_idiomas():
    t = tokens("PsExec was executed on a server at 3 AM")
    assert t == ["psexec", "executed", "server"]
    assert "servidor" in tokens("el servidor de la empresa") and "el" not in tokens("el servidor")


def test_ids_conservan_forma_completa_y_partes():
    t = tokens("T1021.002 y CVE-2024-3400")
    assert {"t1021.002", "t1021", "002", "cve-2024-3400", "cve", "2024", "3400"} <= set(t)


def test_vector_disperso_ordenado_y_determinista():
    v = vector_disperso("psexec psexec lsass")
    assert v["indices"] == sorted(v["indices"]) and sorted(v["values"]) == [1.0, 2.0]
    assert v == vector_disperso("psexec psexec lsass")
