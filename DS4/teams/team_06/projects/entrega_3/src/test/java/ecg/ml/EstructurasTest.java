package ecg.ml;

import ecg.ml.estructuras.CircularQueue;
import ecg.ml.estructuras.DynamicArray;
import ecg.ml.estructuras.Grafo;
import ecg.ml.estructuras.Kruskal;
import ecg.ml.estructuras.ListaEnlazada;
import ecg.ml.estructuras.MapaHash;
import ecg.ml.estructuras.MinHeap;
import ecg.ml.estructuras.MovingMean;
import ecg.ml.estructuras.TreeNode;
import ecg.ml.estructuras.UnionFind;
import org.junit.jupiter.api.Test;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedList;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Random;

import static org.junit.jupiter.api.Assertions.*;

/** Pruebas de las estructuras propias contra las colecciones estándar (espejo de test_estructuras.py). */
class EstructurasTest {

    @Test
    void dynamicArrayContraArrayList() {
        Random rng = new Random(1);
        DynamicArray<Double> da = new DynamicArray<>(1);
        List<Double> ref = new ArrayList<>();
        // operaciones soportadas por esta DynamicArray: add, set, removeIdx
        String ops = "aaas r".replace(" ", "");   // a=add, s=set, r=removeIdx
        for (int paso = 0; paso < 6000; paso++) {
            char op = ops.charAt(rng.nextInt(ops.length()));
            if (op == 'a') {
                double x = rng.nextDouble();
                da.add(x);
                ref.add(x);
            } else if (op == 's' && !ref.isEmpty()) {
                int i = rng.nextInt(ref.size());
                double x = rng.nextDouble();
                da.set(i, x);
                ref.set(i, x);
            } else if (op == 'r' && !ref.isEmpty()) {
                int i = rng.nextInt(ref.size());
                da.removeIdx(i);
                ref.remove(i);
            }
            assertEquals(ref.size(), da.length());
        }
        // misma secuencia de elementos
        for (int i = 0; i < ref.size(); i++) {
            assertEquals(ref.get(i), da.get(i));
        }
    }

    @Test
    void dynamicArrayAccesoYBusqueda() {
        DynamicArray<Integer> da = new DynamicArray<>(2);
        for (int i = 0; i < 1000; i++) {
            da.add(i);
        }
        assertEquals(1000, da.length());
        assertEquals(0, da.get(0));
        assertEquals(999, da.get(999));
        assertTrue(da.search(500));
        assertFalse(da.search(5000));
        da.set(0, -1);
        assertEquals(-1, da.get(0));
        assertThrows(IndexOutOfBoundsException.class, () -> da.get(1000));
    }

    @Test
    void dynamicArrayEliminarYReset() {
        DynamicArray<Integer> da = new DynamicArray<>(4);
        for (int i = 0; i < 10; i++) {
            da.add(i);
        }
        assertEquals(0, da.eliminarPrimero());   // saca el primero
        assertEquals(1, da.get(0));
        assertEquals(9, da.length());
        da.remove(5);                            // borra el valor 5
        assertFalse(da.search(5));
        assertEquals(8, da.length());
        da.reset();
        assertTrue(da.isEmpty());
        assertEquals(0, da.length());
    }

    @Test
    void circularQueueContraDeque() {
        Random rng = new Random(2);
        CircularQueue<Double> q = new CircularQueue<>(7);
        Deque<Double> ref = new ArrayDeque<>();
        for (int paso = 0; paso < 5000; paso++) {
            if (rng.nextDouble() < 0.55) {
                double x = rng.nextDouble();
                if (q.isFull()) {
                    assertThrows(IllegalStateException.class, () -> q.enqueue(0.0));
                } else {
                    q.enqueue(x);
                    ref.addLast(x);
                }
            } else if (!ref.isEmpty()) {
                assertEquals(ref.pollFirst(), q.dequeue());
            }
            assertEquals(ref.size(), q.size());
        }
    }

    @Test
    void mediaMovil() {
        Random rng = new Random(3);
        MovingMean m = new MovingMean(10);
        Deque<Double> ref = new ArrayDeque<>();
        assertTrue(Double.isNaN(m.mean()));
        for (int i = 0; i < 100_000; i++) {
            double x = 0.3 + rng.nextDouble() * 1.2;
            m.push(x);
            ref.addLast(x);
            if (ref.size() > 10) {
                ref.pollFirst();
            }
        }
        double suma = 0;
        for (double v : ref) {
            suma += v;
        }
        assertEquals(suma / ref.size(), m.mean(), 1e-9);
    }

    @Test
    void heapContraPriorityQueue() {
        Random rng = new Random(4);
        MinHeap<Double, Double> h = MinHeap.of(x -> x);
        PriorityQueue<Double> ref = new PriorityQueue<>();
        for (int i = 0; i < 2000; i++) {
            double x = rng.nextDouble();
            h.push(x);
            ref.add(x);
        }
        while (!ref.isEmpty()) {
            assertEquals(ref.poll(), h.pop());
        }
    }

    @Test
    void heapClaveYEmpatesFifo() {
        MinHeap<String[], Integer> h = new MinHeap<>(t -> Integer.parseInt(t[0]), Comparator.<Integer>naturalOrder());
        h.push(new String[]{"2", "a"});
        h.push(new String[]{"1", "b"});
        h.push(new String[]{"2", "c"});
        h.push(new String[]{"1", "d"});
        String salida = h.pop()[1] + h.pop()[1] + h.pop()[1] + h.pop()[1];
        assertEquals("bdac", salida);
    }

    @Test
    void heapReplace() {
        MinHeap<Integer, Integer> h = MinHeap.of(x -> x);
        for (int x : new int[]{5, 3, 8}) {
            h.push(x);
        }
        assertEquals(3, h.replace(10));
        assertEquals(5, h.pop());
        assertEquals(8, h.pop());
        assertEquals(10, h.pop());
    }

    @Test
    void topKContraOrden() {
        Random rng = new Random(6);
        List<int[]> datos = new ArrayList<>();
        for (int i = 0; i < 3000; i++) {
            datos.add(new int[]{rng.nextInt(101), i});
        }
        for (int k : new int[]{0, 1, 7, 50, 5000}) {
            List<int[]> esperado = new ArrayList<>(datos);
            // orden estable descendente por clave
            esperado.sort((a, b) -> Integer.compare(b[0], a[0]));
            List<int[]> obtenido = MinHeap.topK(datos, k, t -> t[0]);
            int lim = Math.min(k, datos.size());
            assertEquals(lim, obtenido.size());
            for (int i = 0; i < lim; i++) {
                assertEquals(esperado.get(i)[0], obtenido.get(i)[0]);
                assertEquals(esperado.get(i)[1], obtenido.get(i)[1], "mismo desempate por llegada");
            }
        }
    }

    @Test
    void listaEnlazadaContraLinkedList() {
        Random rng = new Random(7);
        ListaEnlazada<Integer> la = new ListaEnlazada<>();
        LinkedList<Integer> ref = new LinkedList<>();
        for (int paso = 0; paso < 6000; paso++) {
            double op = rng.nextDouble();
            if (op < 0.45) {                       // agregar al final
                int x = rng.nextInt(1000);
                la.agregarFinal(x);
                ref.addLast(x);
            } else if (op < 0.70) {                // agregar al inicio
                int x = rng.nextInt(1000);
                la.agregarInicio(x);
                ref.addFirst(x);
            } else if (!ref.isEmpty()) {           // borrar un valor existente
                int x = ref.get(rng.nextInt(ref.size()));
                assertEquals(ref.remove((Integer) x), la.eliminar(x));
            }
            assertEquals(ref.size(), la.size());
        }
        // misma secuencia recorriendo con for-each
        List<Integer> recorrido = new ArrayList<>();
        for (int v : la) recorrido.add(v);
        assertEquals(ref, recorrido);
    }

    @Test
    void listaEnlazadaInsertarOrdenado() {
        Random rng = new Random(8);
        ListaEnlazada<Long> la = new ListaEnlazada<>();
        List<Long> ref = new ArrayList<>();
        for (int i = 0; i < 2000; i++) {
            long x = rng.nextInt(500);             // repeticiones a propósito, para probar empates
            la.insertarOrdenado(x, v -> v);
            ref.add(x);
        }
        ref.sort(Long::compare);
        List<Long> recorrido = new ArrayList<>();
        for (long v : la) recorrido.add(v);
        assertEquals(ref, recorrido);              // la lista queda ordenada ascendente
        assertTrue(la.contiene(ref.get(0)));
        assertFalse(la.contiene(9999L));
    }

    @Test
    void mapaHashContraHashMap() {
        Random rng = new Random(9);
        MapaHash<Integer, Integer> m = new MapaHash<>(4);   // capacidad pequeña: fuerza colisiones y rehash
        Map<Integer, Integer> ref = new HashMap<>();
        for (int paso = 0; paso < 20_000; paso++) {
            int clave = rng.nextInt(300);
            if (rng.nextDouble() < 0.7) {
                int valor = rng.nextInt(1000);
                m.put(clave, valor);
                ref.put(clave, valor);
            } else {
                m.sumar(clave, 1);
                ref.merge(clave, 1, Integer::sum);
            }
            assertEquals(ref.size(), m.size());
        }
        for (Map.Entry<Integer, Integer> e : ref.entrySet()) {
            assertTrue(m.containsKey(e.getKey()));
            assertEquals(e.getValue(), m.get(e.getKey()));
        }
        assertNull(m.get(9999));
        assertEquals(-1, m.getOrDefault(9999, -1));
        // el iterador de claves recorre exactamente las mismas claves
        int n = 0;
        for (int k : m.claves()) { assertTrue(ref.containsKey(k)); n++; }
        assertEquals(ref.size(), n);
    }

    @Test
    void mapaHashComoContador() {
        MapaHash<String, Integer> conteo = new MapaHash<>();
        String[] tipos = {"N", "N", "V", "N", "A", "V", "N"};
        for (String t : tipos) conteo.sumar(t, 1);
        assertEquals(4, conteo.get("N"));
        assertEquals(2, conteo.get("V"));
        assertEquals(1, conteo.get("A"));
        assertEquals(3, conteo.size());
        assertEquals(0, conteo.getOrDefault("Z", 0));
    }

    @Test
    void unionFindAgrupaYCuenta() {
        UnionFind uf = new UnionFind(10);
        assertEquals(10, uf.numeroComponentes());
        assertTrue(uf.union(0, 1));
        assertTrue(uf.union(2, 3));
        assertTrue(uf.union(1, 3));          // junta {0,1} con {2,3}
        assertFalse(uf.union(0, 2));         // ya estaban juntos
        assertEquals(7, uf.numeroComponentes());   // {0,1,2,3} y 6 sueltos
        assertTrue(uf.conectados(0, 3));
        assertFalse(uf.conectados(0, 4));
        // todos los del grupo comparten representante
        int r = uf.find(0);
        assertEquals(r, uf.find(1));
        assertEquals(r, uf.find(2));
        assertEquals(r, uf.find(3));
    }

    @Test
    void unionFindComponentesConexasContraReferencia() {
        Random rng = new Random(11);
        int n = 200;
        UnionFind uf = new UnionFind(n);
        int[] ref = new int[n];              // etiqueta de componente de referencia
        for (int i = 0; i < n; i++) ref[i] = i;
        for (int paso = 0; paso < 400; paso++) {
            int a = rng.nextInt(n), b = rng.nextInt(n);
            uf.union(a, b);
            // fusión de etiquetas en el modelo de referencia (O(n), solo para el test)
            int ra = ref[a], rb = ref[b];
            if (ra != rb) for (int i = 0; i < n; i++) if (ref[i] == rb) ref[i] = ra;
        }
        for (int i = 0; i < n; i++) {
            for (int j = 0; j < n; j++) {
                assertEquals(ref[i] == ref[j], uf.conectados(i, j), "i=" + i + " j=" + j);
            }
        }
    }

    @Test
    void grafoListaDeAdyacencia() {
        Grafo g = new Grafo(5);
        g.agregarArista(0, 1);
        g.agregarArista(0, 2);
        g.agregarArista(3, 4);
        assertEquals(5, g.numeroVertices());
        assertEquals(3, g.numeroAristas());
        // la arista aparece en los dos extremos (grafo no dirigido)
        List<Integer> vec0 = new ArrayList<>();
        for (int v : g.vecinos(0)) vec0.add(v);
        assertTrue(vec0.contains(1) && vec0.contains(2));
        List<Integer> vec1 = new ArrayList<>();
        for (int v : g.vecinos(1)) vec1.add(v);
        assertTrue(vec1.contains(0));
        assertEquals(0, g.vecinos(2).length() == 0 ? -1 : g.vecinos(2).get(0));  // 2 apunta de vuelta a 0
        assertThrows(IndexOutOfBoundsException.class, () -> g.agregarArista(0, 9));
    }

    @Test
    void grafoYUnionFindDanLasMismasComponentes() {
        // Grafo con dos componentes: {0,1,2} y {3,4}; el vértice 5 queda aislado.
        Grafo g = new Grafo(6);
        g.agregarArista(0, 1);
        g.agregarArista(1, 2);
        g.agregarArista(3, 4);
        UnionFind uf = new UnionFind(6);
        for (int u = 0; u < g.numeroVertices(); u++) {
            for (int v : g.vecinos(u)) uf.union(u, v);
        }
        assertEquals(3, uf.numeroComponentes());
        assertTrue(uf.conectados(0, 2));
        assertTrue(uf.conectados(3, 4));
        assertFalse(uf.conectados(2, 3));
        assertFalse(uf.conectados(5, 0));
    }

    @Test
    void kruskalMstConocido() {
        // Grafo:   0—1 (1)   1—2 (2)   0—2 (3)   2—3 (4)   1—3 (5)
        // MST esperado: 0—1, 1—2, 2—3  → peso 1+2+4 = 7 (se descarta 0—2 por ciclo).
        Grafo g = new Grafo(4);
        g.agregarArista(0, 1, 1);
        g.agregarArista(1, 2, 2);
        g.agregarArista(0, 2, 3);
        g.agregarArista(2, 3, 4);
        g.agregarArista(1, 3, 5);
        Kruskal.Resultado r = Kruskal.mst(g);
        assertTrue(r.conexo);
        assertEquals(3, r.aristas.size());       // V-1 aristas
        assertEquals(7.0, r.pesoTotal, 1e-9);
    }

    @Test
    void kruskalBosqueSiNoEsConexo() {
        // Dos componentes: {0,1} y {2,3}. No puede haber un único árbol.
        Grafo g = new Grafo(4);
        g.agregarArista(0, 1, 2);
        g.agregarArista(2, 3, 5);
        Kruskal.Resultado r = Kruskal.mst(g);
        assertFalse(r.conexo);
        assertEquals(2, r.aristas.size());
        assertEquals(7.0, r.pesoTotal, 1e-9);
    }

    @Test
    void kruskalPesoMinimoContraFuerzaBruta() {
        Random rng = new Random(21);
        for (int caso = 0; caso < 300; caso++) {
            int n = 2 + rng.nextInt(6);          // 2..7 vértices
            Grafo g = new Grafo(n);
            List<int[]> aristas = new ArrayList<>();
            List<Double> pesos = new ArrayList<>();
            for (int u = 0; u < n; u++) {
                for (int v = u + 1; v < n; v++) {
                    if (rng.nextDouble() < 0.6) {
                        double w = Math.round(rng.nextDouble() * 1000) / 10.0;
                        g.agregarArista(u, v, w);
                        aristas.add(new int[]{u, v});
                        pesos.add(w);
                    }
                }
            }
            Kruskal.Resultado r = Kruskal.mst(g);
            double bruta = mstFuerzaBruta(n, aristas, pesos);
            if (Double.isNaN(bruta)) {
                assertFalse(r.conexo, "caso " + caso + ": el grafo no era conexo");
            } else {
                assertTrue(r.conexo, "caso " + caso);
                assertEquals(bruta, r.pesoTotal, 1e-6, "caso " + caso);
            }
        }
    }

    /**
     * Peso del MST por fuerza bruta (Prim ingenuo O(V^2) como oráculo independiente). Devuelve NaN si
     * el grafo no es conexo.
     */
    private static double mstFuerzaBruta(int n, List<int[]> aristas, List<Double> pesos) {
        double[][] w = new double[n][n];
        for (double[] fila : w) java.util.Arrays.fill(fila, Double.POSITIVE_INFINITY);
        for (int k = 0; k < aristas.size(); k++) {
            int u = aristas.get(k)[0], v = aristas.get(k)[1];
            w[u][v] = Math.min(w[u][v], pesos.get(k));
            w[v][u] = w[u][v];
        }
        boolean[] dentro = new boolean[n];
        double[] mejor = new double[n];
        java.util.Arrays.fill(mejor, Double.POSITIVE_INFINITY);
        mejor[0] = 0;
        double total = 0;
        for (int it = 0; it < n; it++) {
            int x = -1;
            for (int i = 0; i < n; i++) if (!dentro[i] && (x == -1 || mejor[i] < mejor[x])) x = i;
            if (mejor[x] == Double.POSITIVE_INFINITY) return Double.NaN;   // no conexo
            dentro[x] = true;
            total += mejor[x];
            for (int y = 0; y < n; y++) if (!dentro[y] && w[x][y] < mejor[y]) mejor[y] = w[x][y];
        }
        return total;
    }

    @Test
    void metricasArbol() {        TreeNode hojaA = new TreeNode(new int[]{1, 0, 0, 0});
        TreeNode hojaB = new TreeNode(new int[]{1, 0, 0, 0});
        TreeNode hojaC = new TreeNode(new int[]{1, 0, 0, 0});
        TreeNode interno = new TreeNode(7, 1.0, hojaA, hojaB);
        TreeNode raiz = new TreeNode(3, 0.5, interno, hojaC);
        assertEquals(3, TreeNode.height(raiz));
        assertEquals(5, TreeNode.countNodes(raiz));
        assertEquals(3, TreeNode.countLeaves(raiz));
        assertTrue(TreeNode.isFull(raiz));
        assertFalse(TreeNode.isFull(new TreeNode(0, 0.0, new TreeNode(new int[]{1, 0, 0, 0}), null)));
        assertEquals(0, TreeNode.height(null));
        assertEquals(0, TreeNode.countNodes(null));
    }
}
