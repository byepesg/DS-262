import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "vector"))
from fusion import rrf  # noqa: E402


def test_un_documento_en_ambas_listas_gana():
    # b: 1/62 + 1/61 = 0.03252 ; a: 1/61 + 1/63 = 0.03226 -> b gana
    assert rrf([["a", "b", "c"], ["b", "d", "a"]])[0] == "b"
    assert set(rrf([["a", "b"], ["b", "a"]])) == {"a", "b"}


def test_consenso_supera_primer_puesto_unico():
    # x es 1o en una sola lista; y es 2o en las dos -> y debe ganar (1/62+1/62 > 1/61)
    assert rrf([["x", "y"], ["z", "y"]])[0] == "y"


def test_pesos():
    l1, l2 = ["a", "b"], ["b", "a"]
    assert rrf([l1, l2], pesos=[3, 1])[0] == "a"
    assert rrf([l1, l2], pesos=[1, 3])[0] == "b"


def test_top_y_determinismo():
    listas = [[f"d{i}" for i in range(50)], [f"d{i}" for i in range(49, -1, -1)]]
    r = rrf(listas, top=7)
    assert len(r) == 7 and r == rrf(listas, top=7)


def test_listas_vacias():
    assert rrf([[], []]) == []
