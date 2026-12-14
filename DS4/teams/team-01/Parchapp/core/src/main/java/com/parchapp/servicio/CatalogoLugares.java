package com.parchapp.servicio;

import com.parchapp.dominio.Categoria;
import com.parchapp.dominio.Lugar;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.estructuras.TablaHash;
import java.text.Normalizer;
import java.util.Locale;

// La lista guarda el orden y se recorre para buscar y filtrar; la tabla hash es el índice por id
// (buscarPorId en O(1) esperado en vez de O(n)). Se usa al abrir un lugar y al cargar el archivo.
public class CatalogoLugares {

    private final ListaEnlazada<Lugar> lugares;
    private final TablaHash<String, Lugar> porId = new TablaHash<>();

    public CatalogoLugares(ListaEnlazada<Lugar> lugares) {
        this.lugares = lugares;
        for (Lugar lugar : lugares) {
            if (porId.poner(clave(lugar.getId()), lugar) != null) {
                throw new IllegalArgumentException("Id de lugar repetido: " + lugar.getId());
            }
        }
    }

    // Los id se comparan sin importar mayúsculas ("p01" = "P01")
    static String clave(String id) {
        return id.trim().toUpperCase(Locale.ROOT);
    }

    // Devuelve una lista nueva; texto vacío o categoría null significa "sin ese filtro"
    public ListaEnlazada<Lugar> buscar(String texto, Categoria categoria) {
        String consulta = normalizar(texto);
        ListaEnlazada<Lugar> resultado = new ListaEnlazada<>();
        for (Lugar lugar : lugares) {
            boolean categoriaCoincide = categoria == null || lugar.getCategoria() == categoria;
            boolean textoCoincide = consulta.isEmpty()
                    || normalizar(lugar.getNombre()).contains(consulta)
                    || normalizar(lugar.getDireccion()).contains(consulta)
                    || normalizar(lugar.getDescripcion()).contains(consulta);
            if (categoriaCoincide && textoCoincide) {
                resultado.agregarAlFinal(lugar);
            }
        }
        return resultado;
    }

    public ListaEnlazada<Lugar> todos() {
        return buscar("", null);
    }

    // O(1) esperado con la tabla hash
    public Lugar buscarPorId(String id) {
        return id == null ? null : porId.obtener(clave(id));
    }

    public int contarPorCategoria(Categoria categoria) {
        int cantidad = 0;
        for (Lugar lugar : lugares) {
            if (lugar.getCategoria() == categoria) {
                cantidad++;
            }
        }
        return cantidad;
    }

    public int cantidad() {
        return lugares.tamano();
    }

    public boolean invariantesValidos() {
        return lugares.invariantesValidos() && porId.invariantesValidos() && porId.tamano() == lugares.tamano();
    }

    // Para la pantalla de estructuras: cómo está repartido el índice por id
    public String describirIndice() {
        return String.format(Locale.ROOT, "%d claves · %d casillas · α = %.2f · cadena más larga: %d",
                porId.tamano(), porId.capacidad(), porId.factorCarga(), porId.cadenaMasLarga());
    }

    public static void ordenarPorNombre(ListaEnlazada<Lugar> lista) {
        lista.ordenar((a, b) -> normalizar(a.getNombre()).compareTo(normalizar(b.getNombre())));
    }

    public static void ordenarPorCategoria(ListaEnlazada<Lugar> lista) {
        // Primero por nombre y luego por categoría: como el merge sort es estable,
        // dentro de cada categoría los lugares quedan en orden alfabético
        ordenarPorNombre(lista);
        lista.ordenar((a, b) -> a.getCategoria().compareTo(b.getCategoria()));
    }

    public static void ordenarPorCercania(ListaEnlazada<Lugar> lista, Ubicacion desde) {
        lista.ordenar((a, b) -> Double.compare(desde.distanciaKm(a), desde.distanciaKm(b)));
    }

    // Minúsculas y sin tildes, para que "León" y "leon" coincidan
    public static String normalizar(String texto) {
        if (texto == null) {
            return "";
        }
        String sinTildes = Normalizer.normalize(texto, Normalizer.Form.NFD).replaceAll("\\p{M}", "");
        return sinTildes.toLowerCase().trim();
    }
}
