import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "vector"))
RAW = Path(__file__).parent.parent / "data" / "raw" / "enterprise-attack-20.1.json"
pytestmark = pytest.mark.skipif(not RAW.exists(), reason="falta el STIX de ATT&CK 20.1")


def test_expansion_trae_nombres_de_herramientas():
    from expansion import texto_expansion
    assert "psexec" in texto_expansion("T1569.002").lower()      # PsExec aparece como ejemplo de procedimiento


def test_expansion_respeta_limites_de_palabras():
    from expansion import texto_expansion
    assert len(texto_expansion("T1055.012", 50, 20).split()) <= 70


def test_tecnica_inexistente_no_revienta():
    from expansion import texto_expansion
    assert texto_expansion("T9999") == ""
