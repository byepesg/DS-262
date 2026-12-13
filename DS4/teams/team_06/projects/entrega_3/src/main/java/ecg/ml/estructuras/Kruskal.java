package ecg.ml.estructuras;

import java.util.ArrayList;
import java.util.List;

/**
 * Árbol de expansión mínima (MST) con el algoritmo de Kruskal.
 *
 * <p>Un MST es el subconjunto de aristas que conecta todos los vértices de un grafo ponderado con el
 * <b>menor peso total posible y sin ciclos</b>. Kruskal lo construye así:
 * <ol>
 *   <li>ordenar todas las aristas de menor a mayor peso;
 *   <li>recorrerlas en ese orden y aceptar una arista solo si sus extremos aún no están conectados
 *       (si lo están, cerraría un ciclo y se descarta);
 *   <li>parar cuando el árbol tiene {@code V - 1} aristas.
 * </ol>
 *
 * <p>El paso clave «¿ya están conectados?» es exactamente {@link UnionFind#conectados}, y aceptar una
 * arista es {@link UnionFind#union}. Así, Kruskal reúne tres piezas propias: el {@link Grafo}
 * (lista de aristas), un orden por peso y {@link UnionFind} para evitar ciclos.
 *
 * <p>Uso en el proyecto: sobre el grafo de derivaciones (un vértice por canal, peso = disimilitud
 * entre dos señales), el MST es el «esqueleto de parentesco»: une primero las derivaciones más
 * parecidas y descarta las conexiones redundantes.
 */
public final class Kruskal {

    /** Resultado del MST: sus aristas y el peso total. */
    public static final class Resultado {
        public final List<Grafo.Arista> aristas;
        public final double pesoTotal;
        /** true si el grafo era conexo (el MST alcanzó V-1 aristas y es un único árbol). */
        public final boolean conexo;

        Resultado(List<Grafo.Arista> aristas, double pesoTotal, boolean conexo) {
            this.aristas = aristas;
            this.pesoTotal = pesoTotal;
            this.conexo = conexo;
        }
    }

    private Kruskal() { }

    /**
     * Calcula el MST del grafo. Si el grafo no es conexo, devuelve el bosque de expansión mínima (un
     * árbol por componente) y {@code conexo = false}.
     */
    public static Resultado mst(Grafo grafo) {
        int n = grafo.numeroVertices();

        // 1) Todas las aristas, ordenadas por peso ascendente. Se vuelcan a una lista estándar solo
        //    para ordenarlas; el algoritmo en sí usa Grafo y UnionFind propios.
        List<Grafo.Arista> ordenadas = new ArrayList<>();
        for (Grafo.Arista a : grafo.aristas()) ordenadas.add(a);
        ordenadas.sort((x, y) -> Double.compare(x.peso, y.peso));

        // 2) Recorrer en orden, aceptando la arista si no cierra ciclo (Union-Find).
        UnionFind uf = new UnionFind(n);
        List<Grafo.Arista> arbol = new ArrayList<>(Math.max(0, n - 1));
        double total = 0.0;
        for (Grafo.Arista a : ordenadas) {
            if (uf.union(a.u, a.v)) {          // union devuelve false si ya estaban conectados
                arbol.add(a);
                total += a.peso;
                if (arbol.size() == n - 1) break;   // el MST ya está completo
            }
        }

        boolean conexo = (n <= 1) || (arbol.size() == n - 1);
        return new Resultado(arbol, total, conexo);
    }
}
