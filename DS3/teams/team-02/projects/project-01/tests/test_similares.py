"""Casos parecidos: vectorizacion por rasgos, ranking, abstencion, y que el orden de las etapas cuente."""
from app import similares as S

def inc(tecs, orden, acciones=(), nivel="alto"):
    return {"id": "x", "nivel": nivel, "tacticas_en_orden": orden, "hallazgos": [{"tecnica": t, "accion": a} for t, a in zip(tecs, list(acciones) + [""] * len(tecs))]}

def caso(i, res, cid):
    return {"incidente_id": cid, "resultado": res, "rasgos": S.rasgos(i), "titulo": cid}

SPRAY = inc(["T1110.003", "T1078"], ["TA0006", "TA0001"], ["authentication-failure", "logged-in"], "critico")
SUDO = inc(["T1548.003", "T1136"], ["TA0004", "TA0003"], ["sudo"], "alto")
OFIMATICA = inc(["T1059.001", "T1204.002"], ["TA0002", "TA0002"], ["process-start"], "medio")

def test_rasgos_incluyen_padre_transicion_y_nivel():
    r = S.rasgos(SPRAY)
    assert "t:T1110.003" in r and "p:T1110" in r and "tr:TA0006>TA0001" in r and "nv:critico" in r and "ac:logged-in" in r

def test_el_parecido_gana_y_trae_su_desenlace():
    base = [caso(SPRAY, "confirmado", "a"), caso(SUDO, "falso_positivo", "b"), caso(OFIMATICA, "mitigado", "c")]
    r = S.parecidos(inc(["T1110.003", "T1078"], ["TA0006", "TA0001"], ["authentication-failure", "logged-in"], "critico"), base)
    assert not r["abstiene"] and r["casos"][0]["id"] == "a" and r["casos"][0]["resultado"] == "confirmado" and r["casos"][0]["similitud"] > 0.95

def test_el_orden_de_las_etapas_cuenta():
    inverso = inc(["T1110.003", "T1078"], ["TA0001", "TA0006"], ["authentication-failure", "logged-in"], "critico")
    ok = S.parecidos(SPRAY, [caso(SPRAY, "confirmado", "a")])["casos"][0]["similitud"]
    r = S.parecidos(inverso, [caso(SPRAY, "confirmado", "a")], umbral=0.0)["casos"][0]["similitud"]
    assert r < ok

def test_se_abstiene_cuando_nada_se_parece_o_no_hay_casos():
    assert S.parecidos(SPRAY, [])["abstiene"]
    r = S.parecidos(SPRAY, [caso(OFIMATICA, "mitigado", "c")])
    assert r["abstiene"] and "mínimo" in r["motivo"]
    assert S.parecidos({"id": "z", "hallazgos": [], "tacticas_en_orden": []}, [caso(SPRAY, "confirmado", "a")])["abstiene"]

def test_un_rasgo_comun_a_todos_no_distingue():
    sudo2 = inc(["T1548.003", "T1098"], ["TA0004", "TA0003"], ["sudo"], "alto")
    base = [caso(SUDO, "falso_positivo", "b"), caso(sudo2, "confirmado", "d")]
    q = inc(["T1548.003", "T1098"], ["TA0004", "TA0003"], ["sudo"], "alto")
    assert S.parecidos(q, base)["casos"][0]["id"] == "d"       # T1098 es la que desempata, no T1548.003 que esta en los dos


def test_firma_estable_y_agrupa_estructuras_iguales():
    from app import memoria
    assert memoria.firma(S.rasgos(SPRAY)) == memoria.firma(list(reversed(S.rasgos(SPRAY)))) != memoria.firma(S.rasgos(SUDO))

def test_reordenar_usa_conteos_y_se_abstiene():
    q = S.rasgos(SPRAY)
    cands = [{"rasgos": S.rasgos(SPRAY), "p": {"conteo": {"confirmado": 3, "falso_positivo": 1}, "n": 4, "titulo": "a", "firma": "f1"}},
             {"rasgos": S.rasgos(OFIMATICA), "p": {"conteo": {"mitigado": 9}, "n": 9, "titulo": "b", "firma": "f2"}}]
    df = {f: 1 for r in (S.rasgos(SPRAY), S.rasgos(OFIMATICA)) for f in r}
    r = S.reordenar(q, cands, df, 2)
    assert r["casos"][0]["firma"] == "f1" and r["casos"][0]["veces"] == 4 and r["casos"][0]["resultado"] == "confirmado" and len(r["casos"]) == 1   # el segundo no pasa el umbral
    assert S.reordenar(q, [cands[1]], df, 2)["abstiene"]

def test_tokens_de_qdrant_firmados_y_con_una_sola_coleccion():
    import base64, hmac, hashlib, json, sys
    sys.path.insert(0, "scripts")
    import emitir_tokens_qdrant as E
    t = E.emitir("clave", [{"collection": "aegis_tecnicas", "access": "r"}], 1); cab, cuerpo, firma = t.split(".")
    esperado = E.b64(hmac.new(b"clave", f"{cab}.{cuerpo}".encode(), hashlib.sha256).digest())
    assert firma == esperado
    claims = json.loads(base64.urlsafe_b64decode(cuerpo + "=="))
    assert claims["access"] == [{"collection": "aegis_tecnicas", "access": "r"}] and claims["exp"] > 0


def test_consulta_nula_tiene_la_forma_de_un_incidente_pero_otras_tecnicas():
    import random
    from app import memoria, tacticas
    r = S.rasgos(SPRAY); tt = tacticas.tecnica_tactica(); orden = {t["id"]: i for i, t in enumerate(tacticas.orden())}
    n = memoria.nulo(r, tt, orden, random.Random(1))
    assert sum(f.startswith("t:") for f in n) == sum(f.startswith("t:") for f in r) and "nv:critico" in n
    assert {f for f in n if f.startswith("t:")} != {f for f in r if f.startswith("t:")}
