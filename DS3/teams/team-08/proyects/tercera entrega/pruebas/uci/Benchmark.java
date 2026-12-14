package uci;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Random;
import uci.estructuras.ArbolBinarioBusqueda;
import uci.modelo.Paciente;
import uci.servicio.SistemaUCI;

/**
 * Resultados preliminares: tiempos y altura del arbol segun el tamano de la entrada,
 * con indices aleatorios (caso promedio) y ya ordenados (peor caso del ABB).
 * Ejecutar con: java -cp out uci.Benchmark
 */
public class Benchmark {

    public static void main(String[] args) {
        calentar();
        System.out.println("| Tipo de datos | n | Altura ABB | log2(n) | Insertar n (ms) | Inorden (ms) | 1000 búsq. por ID con HashMap (µs) | 1000 búsq. por ID recorriendo la lista (µs) |");
        System.out.println("|---|---:|---:|---:|---:|---:|---:|---:|");
        for (int n : new int[] {1000, 10000, 100000}) {
            medir("Aleatorios", n, false);
        }
        for (int n : new int[] {1000, 5000, 20000}) {
            medir("Ya ordenados", n, true);
        }
        System.out.println();
        System.out.println("Operaciones de SistemaUCI en memoria (indices aleatorios):");
        System.out.println("| n | registrar n (ms) | modificarIndice x1000 (ms) | asignar x1 (ms) | darAlta x1000 (ms) | altura del ABB antes de las altas |");
        System.out.println("|---:|---:|---:|---:|---:|---:|");
        for (int n : new int[] {1000, 10000, 50000}) {
            medirSistema(n);
        }
    }

    private static void medirSistema(int n) {
        Random r = new Random(11);
        SistemaUCI s = new SistemaUCI();
        s.definirCamas(30);
        long t0 = System.nanoTime();
        for (int i = 0; i < n; i++) {
            s.registrar(String.valueOf(10000000 + i), "Paciente Prueba", "Neumonía grave", r.nextInt(101));
        }
        double reg = (System.nanoTime() - t0) / 1e6;
        t0 = System.nanoTime();
        for (int i = 0; i < 1000; i++) {
            s.modificarIndice(String.valueOf(10000000 + r.nextInt(n)), r.nextInt(101));
        }
        double mod = (System.nanoTime() - t0) / 1e6;
        t0 = System.nanoTime();
        s.asignar();
        double asig = (System.nanoTime() - t0) / 1e6;
        int altura = s.alturaArbol();
        t0 = System.nanoTime();
        for (int i = 0; i < 1000; i++) {
            s.darAlta(String.valueOf(10000000 + i));
        }
        double alta = (System.nanoTime() - t0) / 1e6;
        if (!s.esConsistente() || s.cantidad() != n - 1000) {
            throw new IllegalStateException("Sistema inconsistente");
        }
        System.out.printf("| %d | %.1f | %.1f | %.2f | %.1f | %d |%n", n, reg, mod, asig, alta, altura);
    }

    private static void medir(String tipo, int n, boolean ordenados) {
        double[] mejor = null;
        int altura = 0;
        for (int rep = 0; rep < 3; rep++) { // 3 repeticiones; se reporta la mejor (menos ruido del sistema)
            double[] t = medirUna(n, ordenados);
            altura = (int) t[0];
            if (mejor == null) {
                mejor = t;
            } else {
                for (int i = 1; i < t.length; i++) {
                    mejor[i] = Math.min(mejor[i], t[i]);
                }
            }
        }
        System.out.printf("| %s | %d | %d | %.1f | %.1f | %.2f | %.1f | %.1f |%n", tipo, n, altura,
                Math.log(n) / Math.log(2), mejor[1], mejor[2], mejor[3], mejor[4]);
    }

    /** Devuelve {altura, insertar ms, inorden ms, busqueda hash us, busqueda secuencial us}. */
    private static double[] medirUna(int n, boolean ordenados) {
        Paciente[] datos = generar(n, ordenados);
        ArbolBinarioBusqueda<Paciente> arbol = new ArbolBinarioBusqueda<>();
        HashMap<String, Paciente> mapa = new HashMap<>();

        long t0 = System.nanoTime();
        for (Paciente p : datos) {
            arbol.insertar(p);
            mapa.put(p.getId(), p);
        }
        double insertar = (System.nanoTime() - t0) / 1e6;

        t0 = System.nanoTime();
        List<Paciente> lista = arbol.enOrden();
        double inorden = (System.nanoTime() - t0) / 1e6;

        Random r = new Random(7);
        t0 = System.nanoTime();
        int encontrados = 0;
        for (int i = 0; i < 1000; i++) {
            if (mapa.get(datos[r.nextInt(n)].getId()) != null) {
                encontrados++;
            }
        }
        double busqueda = (System.nanoTime() - t0) / 1e3;

        // misma busqueda, pero recorriendo la lista ordenada (lo que habria que hacer sin HashMap)
        List<Paciente> secuencial = new ArrayList<>(lista);
        r = new Random(7);
        t0 = System.nanoTime();
        int halladosSec = 0;
        for (int i = 0; i < 1000; i++) {
            String id = datos[r.nextInt(n)].getId();
            for (Paciente p : secuencial) {
                if (p.getId().equals(id)) {
                    halladosSec++;
                    break;
                }
            }
        }
        double busquedaSec = (System.nanoTime() - t0) / 1e3;

        if (lista.size() != n || encontrados != 1000 || halladosSec != 1000) {
            throw new IllegalStateException("Resultado inconsistente");
        }
        return new double[] {arbol.altura(), insertar, inorden, busqueda, busquedaSec};
    }

    /** Genera n pacientes con ID unico. Indice 0..100 aleatorio, o creciente si ordenados. */
    private static Paciente[] generar(int n, boolean ordenados) {
        Random r = new Random(42);
        Paciente[] datos = new Paciente[n];
        for (int i = 0; i < n; i++) {
            String id = String.valueOf(10000000 + i);
            int indice = ordenados ? Math.min(100, i * 101 / n) : r.nextInt(101);
            datos[i] = new Paciente(id, "Paciente Prueba", "Neumonía grave", indice, 0);
        }
        if (!ordenados) {
            for (int i = n - 1; i > 0; i--) { // barajar los IDs para que no lleguen ordenados
                int j = r.nextInt(i + 1);
                Paciente t = datos[i];
                datos[i] = datos[j];
                datos[j] = t;
            }
        }
        return datos;
    }

    private static void calentar() {
        for (int k = 0; k < 3; k++) {
            ArbolBinarioBusqueda<Paciente> a = new ArbolBinarioBusqueda<>();
            for (Paciente p : generar(5000, false)) {
                a.insertar(p);
            }
            a.enOrden();
        }
    }
}
