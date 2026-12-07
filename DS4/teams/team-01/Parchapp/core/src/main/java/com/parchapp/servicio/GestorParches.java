package com.parchapp.servicio;

import com.parchapp.dominio.Lugar;
import com.parchapp.dominio.Parche;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.dominio.Usuario;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.estructuras.TablaHash;
import java.time.LocalDateTime;
import java.util.Locale;

// Guarda los parches: la lista conserva el orden de creación (y se recorre para filtrar), la tabla
// hash los indexa por id. Los métodos reciben "ahora" para poder probarlos con cualquier fecha.
public class GestorParches {

    private static final String PREFIJO = "PCH-";

    private final ListaEnlazada<Parche> parches = new ListaEnlazada<>();
    private final TablaHash<String, Parche> porId = new TablaHash<>();
    private int consecutivo = 1;

    public Parche crear(Usuario creador, Lugar lugar, String titulo, LocalDateTime fechaHora,
                        int capacidad, LocalDateTime ahora) {
        if (fechaHora == null || !fechaHora.isAfter(ahora)) {
            throw new IllegalArgumentException("La fecha y hora del parche deben ser futuras");
        }
        String id = String.format(Locale.ROOT, PREFIJO + "%03d", consecutivo);
        Parche parche = new Parche(id, lugar, creador, titulo, fechaHora, capacidad);
        agregar(parche);
        return parche;
    }

    // Para parches que ya existían (cargados del archivo): no valida que la fecha sea futura,
    // porque un parche guardado puede haber pasado y quedar finalizado. El id no se puede repetir.
    public void restaurar(Parche parche) {
        if (porId.contieneClave(clave(parche.getId()))) {
            throw new IllegalArgumentException("Parche repetido: " + parche.getId());
        }
        agregar(parche);
    }

    private void agregar(Parche parche) {
        parches.agregarAlFinal(parche);
        porId.poner(clave(parche.getId()), parche);
        // El siguiente id nuevo sigue después del mayor que exista
        consecutivo = Math.max(consecutivo, numero(parche.getId()) + 1);
    }

    private static int numero(String id) {
        if (!id.startsWith(PREFIJO)) {
            return 0;
        }
        try {
            return Integer.parseInt(id.substring(PREFIJO.length()));
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    private static String clave(String id) {
        return id.trim().toUpperCase(Locale.ROOT);
    }

    // O(1) esperado con la tabla hash (en la Entrega 2 era una búsqueda lineal O(n))
    public Parche buscarPorId(String id) {
        return id == null ? null : porId.obtener(clave(id));
    }

    public ListaEnlazada<Parche> activos(LocalDateTime ahora) {
        actualizarEstados(ahora);
        ListaEnlazada<Parche> resultado = new ListaEnlazada<>();
        for (Parche parche : parches) {
            if (parche.estaActivo()) {
                resultado.agregarAlFinal(parche);
            }
        }
        return resultado;
    }

    public ListaEnlazada<Parche> activosEn(Lugar lugar, LocalDateTime ahora) {
        ListaEnlazada<Parche> resultado = new ListaEnlazada<>();
        for (Parche parche : activos(ahora)) {
            if (parche.getLugar().equals(lugar)) {
                resultado.agregarAlFinal(parche);
            }
        }
        return resultado;
    }

    // Incluye cancelados y finalizados, para que el usuario vea su historial
    public ListaEnlazada<Parche> delUsuario(Usuario usuario, LocalDateTime ahora) {
        actualizarEstados(ahora);
        ListaEnlazada<Parche> resultado = new ListaEnlazada<>();
        for (Parche parche : parches) {
            boolean participa = parche.esParticipante(usuario) || parche.posicionEnEspera(usuario) > 0;
            if (participa || parche.esCreador(usuario)) {
                resultado.agregarAlFinal(parche);
            }
        }
        return resultado;
    }

    public void actualizarEstados(LocalDateTime ahora) {
        for (Parche parche : parches) {
            parche.finalizarSiYaPaso(ahora);
        }
    }

    public Iterable<Parche> todos() {
        return parches;
    }

    public int cantidad() {
        return parches.tamano();
    }

    public boolean invariantesValidos() {
        return parches.invariantesValidos() && porId.invariantesValidos() && porId.tamano() == parches.tamano();
    }

    // Para la pantalla de estructuras: cómo está repartido el índice por id
    public String describirIndice() {
        return String.format(Locale.ROOT, "%d claves · %d casillas · α = %.2f · cadena más larga: %d",
                porId.tamano(), porId.capacidad(), porId.factorCarga(), porId.cadenaMasLarga());
    }

    public static void ordenarPorFecha(ListaEnlazada<Parche> lista) {
        lista.ordenar((a, b) -> a.getFechaHora().compareTo(b.getFechaHora()));
    }

    public static void ordenarPorCercania(ListaEnlazada<Parche> lista, Ubicacion desde) {
        lista.ordenar((a, b) -> Double.compare(desde.distanciaKm(a.getLugar()), desde.distanciaKm(b.getLugar())));
    }
}
