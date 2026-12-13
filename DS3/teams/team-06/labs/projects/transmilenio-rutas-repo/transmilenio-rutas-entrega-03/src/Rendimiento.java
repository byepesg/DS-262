import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Random;

// mide tiempos, memoria y compara alternativas con redes de distinto tamaño
public class Rendimiento {
    static final int CONSULTAS = 300;

    public static void main(String[] args) throws Exception {
        // sin argumentos corre todo; con uno corre solo esa parte
        String parte = args.length > 0 ? args[0].toLowerCase() : "todo";
        if (parte.equals("todo") || parte.equals("consultas")) consultas();
        if (parte.equals("todo") || parte.equals("memoria")) memoria();
        if (parte.equals("todo") || parte.equals("trie")) trieContraLineal();
        if (parte.equals("todo") || parte.equals("heap")) heapContraPriorityQueue();
        if (parte.equals("todo") || parte.equals("bellman")) dijkstraContraBellmanFord();
    }

    static void consultas() throws Exception {
        System.out.println("== 1. Tiempo por consulta ==");
        System.out.println("Red real (datos/):");
        long t0 = System.nanoTime();
        RedTransmilenio real = CargadorDatos.cargar(Path.of(System.getProperty("datos", "data")));
        double carga = (System.nanoTime() - t0) / 1e6;
        imprimirEncabezado();
        medir("real", real, carga);

        System.out.println();
        System.out.println("Redes sintéticas (troncales en paralelo, servicios corrientes y expresos):");
        imprimirEncabezado();
        for (int[] t : TAMANOS) {
            long ini = System.nanoTime();
            RedTransmilenio r = sintetica(t[0], t[1]);
            double ms = (System.nanoTime() - ini) / 1e6;
            medir(t[0] + "x" + t[1], r, ms);
        }
        System.out.println();
    }

    static final int[][] TAMANOS = {{2, 30}, {4, 50}, {8, 60}, {10, 100}, {20, 100}, {25, 200}};

    // memoria ocupada por la red: diferencia del heap de la JVM antes y después de construirla
    static void memoria() throws Exception {
        System.out.println("== 2. Memoria de la red ==");
        System.out.printf("%-8s %6s %7s %10s %12s%n", "red", "V", "arcos", "memoria KB", "bytes/arco");
        long antes = usada();
        RedTransmilenio real = CargadorDatos.cargar(Path.of(System.getProperty("datos", "data")));
        long despues = usada();
        imprimirMemoria("real", real, despues - antes);
        for (int[] t : TAMANOS) {
            antes = usada();
            RedTransmilenio r = sintetica(t[0], t[1]);
            despues = usada();
            imprimirMemoria(t[0] + "x" + t[1], r, despues - antes);
        }
        System.out.println("Nodos del trie de la red real: " + real.nodosTrie());
        System.out.println();
    }

    static void imprimirMemoria(String nombre, RedTransmilenio r, long bytes) {
        int arcos = r.numeroArcosServicio() + 2 * r.numeroTramos();
        System.out.printf("%-8s %6d %7d %10.1f %12.1f%n", nombre, r.numeroEstaciones(), arcos,
                bytes / 1024.0, (double) bytes / arcos);
    }

    static long usada() throws InterruptedException {
        Runtime rt = Runtime.getRuntime();
        for (int i = 0; i < 4; i++) {
            System.gc();
            Thread.sleep(40);
        }
        return rt.totalMemory() - rt.freeMemory();
    }

    // autocompletado: trie contra revisar todos los nombres uno por uno
    static void trieContraLineal() {
        System.out.println("== 3. Autocompletado: trie vs búsqueda lineal ==");
        System.out.printf("%-9s %9s %13s %12s %12s %10s%n", "nombres", "nodos", "coincidencias", "trie us", "lineal us", "veces");
        for (int n : new int[]{60, 1_000, 10_000, 100_000}) {
            Random rnd = new Random(n);
            List<String> nombres = new ArrayList<>();
            Trie trie = new Trie();
            for (int i = 0; i < n; i++) {
                String nom = nombreAleatorio(rnd);
                nombres.add(nom);
                for (int k = 0; k < nom.length(); k++) {
                    if (k == 0 || nom.charAt(k - 1) == ' ') trie.insertar(nom.substring(k), "N" + i);
                }
            }
            String[] prefijos = new String[500];
            for (int i = 0; i < prefijos.length; i++) {
                String[] w = nombres.get(rnd.nextInt(n)).split(" ");
                String p = w[rnd.nextInt(w.length)];
                prefijos[i] = p.substring(0, Math.min(4, p.length()));
            }
            long coincidencias = 0;
            for (String p : prefijos) coincidencias += trie.conPrefijo(p, Integer.MAX_VALUE).size();
            int total = 0;
            for (int i = 0; i < 3; i++) {
                for (String p : prefijos) total += trie.conPrefijo(p, Integer.MAX_VALUE).size() + lineal(nombres, p).size();
            }
            double tTrie = Double.MAX_VALUE, tLineal = Double.MAX_VALUE;
            for (int i = 0; i < 5; i++) {
                long a = System.nanoTime();
                for (String p : prefijos) total += trie.conPrefijo(p, Integer.MAX_VALUE).size();
                long b = System.nanoTime();
                for (String p : prefijos) total += lineal(nombres, p).size();
                long c = System.nanoTime();
                tTrie = Math.min(tTrie, (b - a) / 1e3 / prefijos.length);
                tLineal = Math.min(tLineal, (c - b) / 1e3 / prefijos.length);
            }
            System.out.printf("%-9d %9d %13.1f %12.2f %12.2f %10.1f%n", n, trie.numeroNodos(),
                    (double) coincidencias / prefijos.length, tTrie, tLineal, tLineal / tTrie);
            if (total < 0) System.out.println();
        }
        System.out.println();
    }

    static List<String> lineal(List<String> nombres, String p) {
        List<String> r = new ArrayList<>();
        for (int i = 0; i < nombres.size(); i++) {
            String n = nombres.get(i);
            for (int k = 0; k < n.length(); k++) {
                if ((k == 0 || n.charAt(k - 1) == ' ') && n.startsWith(p, k)) {
                    r.add("N" + i);
                    break;
                }
            }
        }
        return r;
    }

    static final String[] SILABAS = {"ca", "lle", "por", "tal", "san", "ma", "te", "o", "nor", "sur",
            "ri", "cau", "bo", "sa", "de", "la", "pe", "dro", "mo", "na", "ve", "ne", "cia", "al"};

    static String nombreAleatorio(Random rnd) {
        StringBuilder sb = new StringBuilder();
        int palabras = 1 + rnd.nextInt(3);
        for (int w = 0; w < palabras; w++) {
            if (w > 0) sb.append(' ');
            int s = 2 + rnd.nextInt(3);
            for (int k = 0; k < s; k++) sb.append(SILABAS[rnd.nextInt(SILABAS.length)]);
        }
        return sb.toString();
    }

    // nuestro MinHeap contra PriorityQueue de Java: n inserciones y n extracciones
    static void heapContraPriorityQueue() {
        System.out.println("== 4. MinHeap propio vs PriorityQueue ==");
        System.out.printf("%-10s %12s %16s%n", "n", "MinHeap ms", "PriorityQueue ms");
        for (int n : new int[]{10_000, 100_000, 1_000_000}) {
            Random rnd = new Random(n);
            Integer[] datos = new Integer[n];
            for (int i = 0; i < n; i++) datos[i] = rnd.nextInt();
            double tPropio = Double.MAX_VALUE, tJava = Double.MAX_VALUE;
            long suma = 0;
            for (int rep = 0; rep < 5; rep++) {
                long a = System.nanoTime();
                MinHeap<Integer> h = new MinHeap<>();
                for (Integer x : datos) h.insertar(x);
                while (!h.estaVacio()) suma += h.extraerMin();
                long b = System.nanoTime();
                PriorityQueue<Integer> q = new PriorityQueue<>();
                for (Integer x : datos) q.add(x);
                while (!q.isEmpty()) suma += q.poll();
                long c = System.nanoTime();
                if (rep >= 1) {
                    tPropio = Math.min(tPropio, (b - a) / 1e6);
                    tJava = Math.min(tJava, (c - b) / 1e6);
                }
            }
            System.out.printf("%-10d %12.2f %16.2f%n", n, tPropio, tJava);
            if (suma == 42) System.out.println();
        }
        System.out.println();
    }

    // una consulta origen-destino: Dijkstra (con heap) contra Bellman-Ford (sin heap)
    static void dijkstraContraBellmanFord() throws Exception {
        System.out.println("== 5. Dijkstra vs Bellman-Ford (una consulta) ==");
        System.out.printf("%-8s %6s %7s %14s %16s %8s%n", "red", "V", "arcos", "Dijkstra ms", "Bellman-Ford ms", "veces");
        RedTransmilenio real = CargadorDatos.cargar(Path.of(System.getProperty("datos", "data")));
        compararCaminos("real", real);
        compararCaminos("4x50", sintetica(4, 50));
        compararCaminos("8x60", sintetica(8, 60));
        System.out.println();
    }

    static void compararCaminos(String nombre, RedTransmilenio r) {
        CalculadorRutas c = new CalculadorRutas(r);
        List<Estacion> est = r.estacionesOrdenadas();
        Random rnd = new Random(262);
        String[][] pares = new String[20][2];
        for (String[] p : pares) {
            p[0] = est.get(rnd.nextInt(est.size())).getId();
            p[1] = est.get(rnd.nextInt(est.size())).getId();
        }
        double tD = Double.MAX_VALUE, tB = Double.MAX_VALUE;
        long suma = 0;
        // calentamiento de Dijkstra
        for (int i = 0; i < 500; i++) {
            c.rutaMasRapida(est.get(rnd.nextInt(est.size())).getId(), est.get(rnd.nextInt(est.size())).getId());
        }
        for (int rep = 0; rep < 4; rep++) {
            long a = System.nanoTime();
            for (String[] p : pares) {
                Ruta ruta = c.rutaMasRapida(p[0], p[1]);
                if (ruta != null) suma += ruta.getSegundosEnVehiculo();
            }
            long b = System.nanoTime();
            // Bellman-Ford no se detiene en el destino: calcula desde el origen hacia todos
            for (String[] p : pares) suma += Pruebas.bellmanFord(r, p[0], Ruta.ESPERA_TRANSBORDO_SEG).size();
            long e = System.nanoTime();
            if (rep >= 1) {
                tD = Math.min(tD, (b - a) / 1e6 / pares.length);
                tB = Math.min(tB, (e - b) / 1e6 / pares.length);
            }
        }
        System.out.printf("%-8s %6d %7d %14.3f %16.3f %8.1f%n", nombre, r.numeroEstaciones(), r.numeroArcosServicio(),
                tD, tB, tB / tD);
        if (suma == 42) System.out.println();
    }

    static void imprimirEncabezado() {
        System.out.printf("%-8s %6s %6s %7s %10s %10s %10s %10s%n",
                "red", "V", "serv", "arcos", "carga ms", "rápida ms", "transb ms", "BFS ms");
    }

    // promedio por consulta sobre pares aleatorios (semilla fija)
    static void medir(String nombre, RedTransmilenio r, double cargaMs) {
        CalculadorRutas c = new CalculadorRutas(r);
        List<Estacion> est = r.estacionesOrdenadas();
        Random rnd = new Random(262);
        String[][] pares = new String[CONSULTAS][2];
        for (String[] p : pares) {
            p[0] = est.get(rnd.nextInt(est.size())).getId();
            p[1] = est.get(rnd.nextInt(est.size())).getId();
        }
        // calentamiento para que la JVM compile el código
        for (int i = 0; i < 2; i++) ronda(c, pares);
        // se toma el mejor de 5 rondas para reducir el ruido
        double[] mejor = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE};
        for (int i = 0; i < 5; i++) {
            double[] t = ronda(c, pares);
            for (int k = 0; k < 3; k++) mejor[k] = Math.min(mejor[k], t[k]);
        }
        System.out.printf("%-8s %6d %6d %7d %10.1f %10.3f %10.3f %10.3f%n", nombre, r.numeroEstaciones(),
                r.numeroServicios(), r.numeroArcosServicio(), cargaMs,
                mejor[0], mejor[1], mejor[2]);
    }

    // tiempo promedio por consulta (ms) de cada criterio
    static double[] ronda(CalculadorRutas c, String[][] pares) {
        long a = System.nanoTime();
        for (String[] p : pares) c.rutaMasRapida(p[0], p[1]);
        long b = System.nanoTime();
        for (String[] p : pares) c.rutaMenosTransbordos(p[0], p[1]);
        long d = System.nanoTime();
        for (String[] p : pares) c.rutaMenosParadas(p[0], p[1]);
        long e = System.nanoTime();
        return new double[]{(b - a) / 1e6 / pares.length, (d - b) / 1e6 / pares.length, (e - d) / 1e6 / pares.length};
    }

    // t troncales de l estaciones, unidas cada 10 estaciones
    static RedTransmilenio sintetica(int t, int l) {
        RedTransmilenio r = new RedTransmilenio();
        Random rnd = new Random(t * 1000L + l);
        for (int i = 0; i < t; i++)
            for (int j = 0; j < l; j++) r.agregarEstacion(new Estacion(id(i, j), "T" + i + " E" + j, List.of()));
        for (int i = 0; i < t; i++)
            for (int j = 0; j + 1 < l; j++) r.agregarTramo(id(i, j), id(i, j + 1), 90 + rnd.nextInt(61));
        for (int i = 0; i + 1 < t; i++)
            for (int j = 0; j < l; j += 10) r.agregarTramo(id(i, j), id(i + 1, j), 150);

        for (int i = 0; i < t; i++) {
            servicioIdaYRegreso(r, "L" + i, troncal(i, 0, l, 1));     // corriente
            servicioIdaYRegreso(r, "X" + i, troncal(i, 0, l, 3));     // expreso
            servicioIdaYRegreso(r, "Y" + i, troncal(i, 1, l, 4));     // expreso
            if (i + 1 < t) {
                // pasa de la troncal i a la i+1 por un cruce
                int cruce = 10 * (1 + rnd.nextInt(Math.max(1, (l - 1) / 10)));
                if (cruce >= l) cruce = 0;
                List<String> p = new ArrayList<>();
                for (int j = 0; j <= cruce; j += 2) p.add(id(i, j));
                if (!p.get(p.size() - 1).equals(id(i, cruce))) p.add(id(i, cruce));
                for (int j = cruce; j < l; j += 2) p.add(id(i + 1, j));
                servicioIdaYRegreso(r, "C" + i, p);
            }
        }
        return r;
    }

    static List<String> troncal(int i, int desde, int l, int paso) {
        List<String> p = new ArrayList<>();
        for (int j = desde; j < l; j += paso) p.add(id(i, j));
        if (!p.get(p.size() - 1).equals(id(i, l - 1))) p.add(id(i, l - 1));
        return p;
    }

    static void servicioIdaYRegreso(RedTransmilenio r, String cod, List<String> p) {
        r.agregarServicio(new Servicio(cod, "ini", "fin", p));
        List<String> inv = new ArrayList<>(p);
        java.util.Collections.reverse(inv);
        r.agregarServicio(new Servicio(cod, "fin", "ini", inv));
    }

    static String id(int i, int j) {
        return "T" + i + "-" + j;
    }
}
