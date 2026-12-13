package ecg.ml.estructuras;

/**
 * Grafo no dirigido sobre {@code n} vértices numerados {@code 0..n-1}, representado con
 * <b>lista de adyacencia</b>: para cada vértice se guarda la lista de sus vecinos. Se apoya en la
 * estructura propia {@link DynamicArray} (una lista dinámica por vértice), así que no usa colecciones
 * de {@code java.util}.
 *
 * <p>Las aristas pueden llevar <b>peso</b> (por defecto 1.0). El peso se guarda emparejado con el
 * vecino, así que recorrer {@link #vecinos} y {@link #pesos} con el mismo índice da la arista y su
 * coste. Además, {@link #aristas()} devuelve la lista de aristas únicas (cada una una vez), que es lo
 * que necesita un algoritmo como Kruskal.
 *
 * <p>La lista de adyacencia es eficiente cuando el grafo es disperso (pocas aristas por vértice),
 * como el de las detecciones de QRS: cada detección solo se conecta con las pocas que caen en su
 * ventana temporal.
 *
 * <p>Operaciones:
 * <ul>
 *   <li>{@link #agregarArista}: O(1), registra la arista en las dos listas (grafo no dirigido).
 *   <li>{@link #vecinos}: O(1) para obtener la lista; recorrerla es O(grado del vértice).
 *   <li>{@link #aristas()}: O(V + E), cada arista no dirigida una sola vez.
 * </ul>
 *
 * <p>Uso en el proyecto: {@code FusionDetecciones} construye un vértice por detección y una arista
 * entre detecciones cercanas en el tiempo; las componentes conexas (halladas con {@link UnionFind})
 * son los latidos fusionados. El grafo de derivaciones (un vértice por canal, aristas ponderadas por
 * disimilitud) alimenta el árbol de expansión mínima de {@code Kruskal}.
 */
public class Grafo {

    /** Arista no dirigida con peso, usada por los algoritmos que recorren todas las aristas. */
    public static final class Arista {
        public final int u;
        public final int v;
        public final double peso;

        public Arista(int u, int v, double peso) {
            this.u = u;
            this.v = v;
            this.peso = peso;
        }

        @Override public String toString() { return u + "—" + v + " (" + peso + ")"; }
    }

    private final int numeroVertices;
    private final DynamicArray<Integer>[] adyacencia;
    private final DynamicArray<Double>[] pesos;
    private int numeroAristas;

    @SuppressWarnings("unchecked")
    public Grafo(int numeroVertices) {
        if (numeroVertices < 0) throw new IllegalArgumentException("numeroVertices debe ser >= 0");
        this.numeroVertices = numeroVertices;
        this.adyacencia = new DynamicArray[numeroVertices];
        this.pesos = new DynamicArray[numeroVertices];
        for (int v = 0; v < numeroVertices; v++) {
            adyacencia[v] = new DynamicArray<>(2);
            pesos[v] = new DynamicArray<>(2);
        }
    }

    public int numeroVertices() { return numeroVertices; }

    public int numeroAristas() { return numeroAristas; }

    /** Añade una arista no dirigida {@code u—v} con peso 1.0. */
    public void agregarArista(int u, int v) {
        agregarArista(u, v, 1.0);
    }

    /** Añade una arista no dirigida {@code u—v} con el peso indicado (la registra en ambos extremos). */
    public void agregarArista(int u, int v, double peso) {
        validar(u);
        validar(v);
        adyacencia[u].add(v);
        pesos[u].add(peso);
        adyacencia[v].add(u);
        pesos[v].add(peso);
        numeroAristas++;
    }

    /** Lista de vecinos de {@code v} (los vértices unidos a él por una arista). */
    public DynamicArray<Integer> vecinos(int v) {
        validar(v);
        return adyacencia[v];
    }

    /** Pesos de las aristas de {@code v}, en el mismo orden que {@link #vecinos}. */
    public DynamicArray<Double> pesos(int v) {
        validar(v);
        return pesos[v];
    }

    /**
     * Todas las aristas del grafo, cada una una sola vez (se evita el duplicado del grafo no dirigido
     * devolviendo solo las aristas {@code u < v}). Útil para Kruskal, que las ordena por peso.
     */
    public DynamicArray<Arista> aristas() {
        DynamicArray<Arista> salida = new DynamicArray<>(Math.max(1, numeroAristas));
        for (int u = 0; u < numeroVertices; u++) {
            DynamicArray<Integer> vec = adyacencia[u];
            DynamicArray<Double> pes = pesos[u];
            for (int k = 0; k < vec.length(); k++) {
                int v = vec.get(k);
                if (u < v) salida.add(new Arista(u, v, pes.get(k)));
            }
        }
        return salida;
    }

    private void validar(int v) {
        if (v < 0 || v >= numeroVertices) {
            throw new IndexOutOfBoundsException("vértice " + v + " fuera de [0, " + numeroVertices + ")");
        }
    }
}
