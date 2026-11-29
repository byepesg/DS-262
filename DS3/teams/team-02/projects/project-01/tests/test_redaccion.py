from app.redaccion import Redactor

def test_redacta_y_restaura():
    r = Redactor({"CUENTA": ["svc-backup"], "EQUIPO": ["marcaruya"]})
    t = "svc-backup entró desde 203.0.113.9 y 203.0.113.9 de nuevo en marcaruya; correo ana@corp.co, ruta /home/ana/.ssh, mac aa:bb:cc:dd:ee:ff"
    o = r.redactar(t)
    assert "203.0.113.9" not in o and "svc-backup" not in o and "marcaruya" not in o and "ana@corp.co" not in o and "aa:bb:cc" not in o and "/home/ana" not in o
    assert o.count("<IP1>") == 2                      # la misma IP lleva siempre la misma etiqueta
    assert r.restaurar(o) == t.replace("/home/ana", "/home/ana")   # ida y vuelta exacta

def test_secretos_no_se_restauran_y_no_chocan_etiquetas():
    r = Redactor()
    o = r.redactar("password=hunter2 y https://u:clave@x.com/a; " + " ".join(f"10.0.0.{i}" for i in range(1, 12)))
    assert "hunter2" not in o and "clave" not in o and "<SECRETO>" in o
    assert r.restaurar("<IP11> y <IP1>") == "10.0.0.11 y 10.0.0.1"          # <IP11> no se pisa con <IP1>

def test_no_toca_texto_normal():
    r = Redactor({"CUENTA": ["root"]})                 # menos de 4 letras no cuenta como nombre conocido: "root" si, "ab" no
    assert r.redactar("muchos logins fallidos contra varias cuentas") == "muchos logins fallidos contra varias cuentas"
