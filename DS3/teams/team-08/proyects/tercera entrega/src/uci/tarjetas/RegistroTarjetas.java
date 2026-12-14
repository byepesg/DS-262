package uci.tarjetas;

import java.io.IOException;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import uci.persistencia.RepositorioCSV;

/**
 * Relacion tarjeta NFC -> ID de persona (paciente o funcionario).
 * Dos HashMap (UID -> ID e ID -> UID) permiten consultar en O(1) promedio desde la tarjeta
 * (login) y desde la persona (desvincular). Una tarjeta pertenece a una sola persona y
 * una persona tiene una sola tarjeta.
 */
public class RegistroTarjetas {

    private final HashMap<String, String> uidAId = new HashMap<>();
    private final HashMap<String, String> idAUid = new HashMap<>();
    private final RepositorioCSV repositorio; // puede ser null (solo memoria)

    public RegistroTarjetas() {
        this(null);
    }

    public RegistroTarjetas(RepositorioCSV repositorio) {
        this.repositorio = repositorio;
        if (repositorio != null) {
            try {
                for (Map.Entry<String, String> e : repositorio.cargarTarjetas().entrySet()) {
                    if (normalizar(e.getKey()) != null) {
                        poner(normalizar(e.getKey()), e.getValue());
                    }
                }
            } catch (IOException ex) {
                System.err.println("No se pudo leer tarjetas.csv: " + ex.getMessage());
            }
        }
    }

    /** UID en hexadecimal (4, 7 o 10 bytes = 8, 14 o 20 caracteres), en mayusculas; null si no es valido. */
    public static String normalizar(String uid) {
        if (uid == null) {
            return null;
        }
        String u = uid.trim().toUpperCase();
        if (!u.matches("[0-9A-F]+") || !(u.length() == 8 || u.length() == 14 || u.length() == 20)) {
            return null;
        }
        return u;
    }

    /** ID asociado a la tarjeta, o null si no esta vinculada. */
    public String idDe(String uid) {
        String u = normalizar(uid);
        return u == null ? null : uidAId.get(u);
    }

    /** UID de la tarjeta de la persona, o null si no tiene. */
    public String tarjetaDe(String id) {
        return idAUid.get(id);
    }

    public int cantidad() { return uidAId.size(); }

    /**
     * Vincula la tarjeta a la persona. Si la tarjeta era de otra persona, se le quita;
     * si la persona tenia otra tarjeta, se reemplaza.
     * @return ID de la persona a la que pertenecia antes la tarjeta (null si estaba libre)
     */
    public String vincular(String uid, String id) {
        String u = normalizar(uid);
        if (u == null) {
            throw new IllegalArgumentException(
                    "UID invalido: use solo 0-9 y A-F (8, 14 o 20 caracteres), por ejemplo 04A3B2C1.");
        }
        if (id == null || id.isBlank()) {
            throw new IllegalArgumentException("Falta el ID de la persona.");
        }
        id = id.trim();
        String anterior = uidAId.get(u);
        if (anterior != null) {
            idAUid.remove(anterior);
        }
        String tarjetaVieja = idAUid.get(id);
        if (tarjetaVieja != null) {
            uidAId.remove(tarjetaVieja);
        }
        poner(u, id);
        guardar();
        return anterior;
    }

    /** Quita la tarjeta de la persona. @return true si tenia una. */
    public boolean desvincular(String id) {
        String u = idAUid.remove(id);
        if (u == null) {
            return false;
        }
        uidAId.remove(u);
        guardar();
        return true;
    }

    /** Copia ordenada por insercion (UID -> ID) para mostrar en tablas. */
    public Map<String, String> todas() {
        return new LinkedHashMap<>(uidAId);
    }

    private void poner(String uid, String id) {
        uidAId.put(uid, id);
        idAUid.put(id, uid);
    }

    private void guardar() {
        if (repositorio == null) {
            return;
        }
        try {
            repositorio.guardarTarjetas(uidAId);
        } catch (IOException e) {
            throw new java.io.UncheckedIOException("No se pudo guardar tarjetas.csv", e);
        }
    }
}
