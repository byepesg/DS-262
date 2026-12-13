package ecg.procesamiento;

import ecg.ml.estructuras.Grafo;
import ecg.ml.estructuras.MapaHash;
import ecg.ml.estructuras.UnionFind;
import ecg.modelo.ResultadoDeteccion;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Combina las detecciones de varios canales en una única lista de latidos mediante consenso.
 *
 * <p>El reagrupamiento se plantea como un problema de <b>grafo</b>: cada detección individual es un
 * vértice y se traza una arista entre dos detecciones si están lo bastante cerca en el tiempo (menos
 * que {@code ventanaSegundos}), es decir, si probablemente son el mismo latido visto en dos canales.
 * Cada <b>componente conexa</b> de ese grafo es un latido físico. Las componentes se obtienen con
 * <b>Union-Find</b>: se recorren las aristas uniendo sus extremos, y al final las detecciones que
 * comparten representante forman un grupo.
 *
 * <p>De cada grupo aceptado (suficientes canales distintos) se devuelve el índice mediano. Las
 * estructuras {@link Grafo}, {@link UnionFind} y {@link MapaHash} son propias de la asignatura.
 */
public class FusionDetecciones {

    private static final class Candidato {
        final long indice; final int canal;
        Candidato(long i, int c) { indice = i; canal = c; }
    }

    /**
     * @param ventanaSegundos separación máxima entre candidatos consecutivos de un mismo latido
     * @param votosMinimos    canales distintos que deben coincidir para aceptar el latido
     * @return índice mediano de cada grupo aceptado, en orden creciente
     */
    public List<Long> fusionar(List<ResultadoDeteccion> porCanal, double ventanaSegundos, double fs,
                               int votosMinimos) {
        List<Candidato> todos = new ArrayList<>();
        for (ResultadoDeteccion r : porCanal) {
            for (long i : r.getIndicesDetectados()) todos.add(new Candidato(i, r.getCanalUtilizado()));
        }
        todos.sort(Comparator.comparingLong(c -> c.indice));

        int n = todos.size();
        List<Long> fusion = new ArrayList<>();
        if (n == 0) return fusion;

        long ventana = Math.round(ventanaSegundos * fs);

        // 1) GRAFO: un vértice por detección; arista entre detecciones cercanas en el tiempo.
        //    Como están ordenadas por índice, cada una solo se conecta con las siguientes que caen
        //    dentro de la ventana (evita comparar todas contra todas).
        Grafo grafo = new Grafo(n);
        for (int i = 0; i < n; i++) {
            for (int j = i + 1; j < n && todos.get(j).indice - todos.get(i).indice <= ventana; j++) {
                grafo.agregarArista(i, j);
            }
        }

        // 2) UNION-FIND: recorrer las aristas del grafo uniendo sus extremos. Cada conjunto disjunto
        //    resultante es una componente conexa = un latido.
        UnionFind uf = new UnionFind(n);
        for (int u = 0; u < n; u++) {
            for (int v : grafo.vecinos(u)) uf.union(u, v);
        }

        // 3) Reunir los índices de cada componente por su representante (raíz del Union-Find).
        MapaHash<Integer, List<Integer>> componentes = new MapaHash<>();
        for (int i = 0; i < n; i++) {
            int raiz = uf.find(i);
            List<Integer> grupo = componentes.get(raiz);
            if (grupo == null) { grupo = new ArrayList<>(); componentes.put(raiz, grupo); }
            grupo.add(i);
        }

        // 4) Cada componente que reúne suficientes canales distintos aporta su índice mediano.
        for (int raiz : componentes.claves()) {
            cerrar(componentes.get(raiz), todos, votosMinimos, fusion);
        }
        fusion.sort(Long::compare);
        return fusion;
    }

    /** Mayoría simple de los canales disponibles. */
    public static int votosPorMayoria(int numeroCanales) { return Math.max(1, (numeroCanales + 1) / 2); }

    /**
     * Acepta un grupo si reúne {@code votosMinimos} canales distintos y, en tal caso, añade su índice
     * mediano a {@code salida}. Los índices del grupo se ordenan para que la mediana sea estable.
     */
    private void cerrar(List<Integer> grupo, List<Candidato> todos, int votosMinimos, List<Long> salida) {
        if (grupo == null || grupo.isEmpty()) return;

        MapaHash<Integer, Boolean> canales = new MapaHash<>();
        int distintos = 0;
        for (int idx : grupo) {
            int canal = todos.get(idx).canal;
            if (!canales.containsKey(canal)) { canales.put(canal, Boolean.TRUE); distintos++; }
        }
        if (distintos < votosMinimos) return;

        List<Long> indices = new ArrayList<>(grupo.size());
        for (int idx : grupo) indices.add(todos.get(idx).indice);
        indices.sort(Long::compare);
        salida.add(indices.get(indices.size() / 2));   // mediana del grupo
    }
}
