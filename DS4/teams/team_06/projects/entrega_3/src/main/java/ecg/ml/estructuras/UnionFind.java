package ecg.ml.estructuras;

/**
 * Conjuntos disjuntos (Union-Find) sobre {@code n} elementos numerados {@code 0..n-1}.
 *
 * <p>Sirve para responder, muy rápido, a dos preguntas sobre grupos que se van uniendo:
 * «¿están estos dos elementos en el mismo grupo?» ({@link #conectados}) y «únelos en un mismo
 * grupo» ({@link #union}). Internamente cada grupo es un árbol y cada elemento apunta a su padre;
 * la raíz del árbol identifica al grupo.
 *
 * <p>Dos optimizaciones clásicas lo dejan casi en O(1) amortizado por operación:
 * <ul>
 *   <li><b>unión por rango</b>: al unir dos árboles, el más bajo cuelga del más alto, para que no
 *       crezcan en altura.
 *   <li><b>compresión de caminos</b>: al buscar la raíz, se reengancha cada nodo visitado
 *       directamente a la raíz, aplanando el árbol para las próximas búsquedas.
 * </ul>
 *
 * <p>Uso en el proyecto: agrupar las detecciones de QRS que el grafo conecta por cercanía temporal;
 * cada grupo (componente conexa) es un latido fusionado.
 */
public class UnionFind {

    private final int[] padre;   // padre[i] = padre de i en su árbol; raíz si padre[i] == i
    private final int[] rango;   // cota superior de la altura del árbol con raíz i
    private int numeroComponentes;

    /** Crea {@code n} elementos, cada uno en su propio grupo. */
    public UnionFind(int n) {
        if (n < 0) throw new IllegalArgumentException("n debe ser >= 0");
        padre = new int[n];
        rango = new int[n];
        for (int i = 0; i < n; i++) padre[i] = i;
        numeroComponentes = n;
    }

    /** Raíz (representante) del grupo de {@code x}, comprimiendo el camino. Casi O(1) amortizado. */
    public int find(int x) {
        int raiz = x;
        while (padre[raiz] != raiz) raiz = padre[raiz];
        // Segunda pasada: cuelga todo el camino directamente de la raíz.
        while (padre[x] != raiz) {
            int sig = padre[x];
            padre[x] = raiz;
            x = sig;
        }
        return raiz;
    }

    /** Une los grupos de {@code a} y {@code b}. Devuelve false si ya estaban juntos. */
    public boolean union(int a, int b) {
        int ra = find(a), rb = find(b);
        if (ra == rb) return false;
        if (rango[ra] < rango[rb]) { int t = ra; ra = rb; rb = t; }   // ra será el de mayor rango
        padre[rb] = ra;
        if (rango[ra] == rango[rb]) rango[ra]++;
        numeroComponentes--;
        return true;
    }

    /** ¿Están {@code a} y {@code b} en el mismo grupo? */
    public boolean conectados(int a, int b) {
        return find(a) == find(b);
    }

    /** Nº de grupos (componentes) actuales. */
    public int numeroComponentes() {
        return numeroComponentes;
    }
}
