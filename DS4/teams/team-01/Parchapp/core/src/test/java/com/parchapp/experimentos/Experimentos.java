package com.parchapp.experimentos;

import com.parchapp.datos.Almacen;
import com.parchapp.datos.DatosDemo;
import com.parchapp.dominio.Categoria;
import com.parchapp.dominio.Etiqueta;
import com.parchapp.dominio.Lugar;
import com.parchapp.dominio.Parche;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.dominio.Usuario;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.estructuras.MonticuloMax;
import com.parchapp.estructuras.TablaHash;
import com.parchapp.servicio.CatalogoLugares;
import com.parchapp.servicio.GestorParches;
import com.parchapp.servicio.HistorialVistas;
import com.parchapp.servicio.Preferencias;
import com.parchapp.servicio.Recomendador;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.PrintWriter;
import java.io.StringReader;
import java.io.StringWriter;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.Comparator;
import java.util.Locale;
import java.util.Random;

// Experimentos de la Entrega 3. Miden las operaciones principales con entradas de distinto tamaño y
// escriben un CSV por experimento en la carpeta que se pasa como argumento (docs/resultados).
//
//   ./gradlew :core:experimentos
//
// Metodología: datos sintéticos con semilla fija (reproducibles), calentamiento previo para que el JIT
// compile el código, y para cada tamaño la MEDIANA de varias repeticiones (la mediana ignora pausas
// del recolector de basura). Además del tiempo se cuentan comparaciones, que no dependen de la máquina.
public final class Experimentos {

    private static final int REPETICIONES = 11;
    private static final int CALENTAMIENTO = 5;
    private static final long SEMILLA = 2026;
    private static final LocalDateTime AHORA = LocalDateTime.of(2026, 12, 1, 12, 0);
    private static final Ubicacion UNAL = new Ubicacion("Universidad Nacional", 4.6357, -74.0829);

    private static File carpeta;
    private static long sumidero; // evita que el JIT elimine trabajo cuyo resultado no se usa

    public static void main(String[] args) throws IOException {
        carpeta = new File(args.length > 0 ? args[0] : "docs/resultados");
        if (!carpeta.isDirectory() && !carpeta.mkdirs()) {
            throw new IOException("No se pudo crear " + carpeta);
        }
        long inicio = System.nanoTime();
        entorno();
        e1BusquedaPorId();
        e2TopK();
        e3Recomendador();
        e4InsertarAlInicio();
        e5MergeSort();
        e6Persistencia();
        e7CalidadDelHash();
        e8Memoria();
        System.out.printf(Locale.ROOT, "%nListo en %.1f s. Resultados en %s (sumidero %d)%n",
                (System.nanoTime() - inicio) / 1e9, carpeta.getPath(), sumidero % 10);
    }

    // ------------------------------------------------------------------ E1

    // Buscar por id: recorrido de ListaEnlazada (lo de la Entrega 2) contra TablaHash (Entrega 3)
    private static void e1BusquedaPorId() throws IOException {
        int consultas = 2000;
        try (PrintWriter csv = csv("e1_busqueda_por_id.csv",
                "n,ns_por_busqueda_lista,ns_por_busqueda_hash,comparaciones_lista_promedio,factor_carga,cadena_mas_larga")) {
            for (int n : new int[] {100, 300, 1000, 3000, 10000, 30000, 100000}) {
                ListaEnlazada<Lugar> lista = lugaresSinteticos(n);
                TablaHash<String, Lugar> tabla = new TablaHash<>();
                String[] ids = new String[n];
                int i = 0;
                for (Lugar lugar : lista) {
                    tabla.poner(lugar.getId(), lugar);
                    ids[i++] = lugar.getId();
                }
                Random azar = new Random(SEMILLA);
                String[] buscar = new String[consultas];
                long posiciones = 0;
                for (int q = 0; q < consultas; q++) {
                    int pos = azar.nextInt(n);
                    buscar[q] = ids[pos];
                    posiciones += pos + 1; // comparaciones de una búsqueda lineal exitosa
                }
                double lista_ns = medianaNs(() -> {
                    for (String id : buscar) {
                        for (Lugar l : lista) {
                            if (l.getId().equals(id)) {
                                sumidero += l.getPrecio();
                                break;
                            }
                        }
                    }
                }) / consultas;
                double hash_ns = medianaNs(() -> {
                    for (String id : buscar) {
                        sumidero += tabla.obtener(id).getPrecio();
                    }
                }) / consultas;
                fila(csv, n, lista_ns, hash_ns, (double) posiciones / consultas, tabla.factorCarga(), tabla.cadenaMasLarga());
            }
        }
    }

    // ------------------------------------------------------------------ E2

    // Los k = 5 mayores de n valores: ordenar todo vs. insertar uno por uno en el montículo vs. Floyd
    private static void e2TopK() throws IOException {
        int k = 5;
        try (PrintWriter csv = csv("e2_top_k.csv",
                "n,k,ns_ordenar_todo,ns_monticulo_insertando,ns_monticulo_floyd,"
                        + "comp_ordenar_todo,comp_monticulo_insertando,comp_monticulo_floyd")) {
            for (int n : new int[] {100, 300, 1000, 3000, 10000, 30000, 100000, 300000}) {
                Random azar = new Random(SEMILLA + n);
                Integer[] valores = new Integer[n];
                for (int i = 0; i < n; i++) {
                    valores[i] = azar.nextInt(1_000_000);
                }
                ListaEnlazada<Integer> fuente = new ListaEnlazada<>();
                for (Integer v : valores) {
                    fuente.agregarAlFinal(v);
                }
                Comparator<Integer> mayorPrimero = (a, b) -> Integer.compare(b, a);
                long[] comp = new long[3];

                double ordenar = medianaNs(() -> {
                    ListaEnlazada<Integer> copia = copiar(valores);
                    copia.ordenar(mayorPrimero);
                    int tomados = 0;
                    for (int v : copia) {
                        if (tomados++ == k) {
                            break;
                        }
                        sumidero += v;
                    }
                });
                double insertando = medianaNs(() -> {
                    MonticuloMax<Integer> m = new MonticuloMax<>(Integer::compare);
                    for (Integer v : valores) {
                        m.insertar(v);
                    }
                    for (int j = 0; j < k; j++) {
                        sumidero += m.extraerMax();
                    }
                });
                double floyd = medianaNs(() -> {
                    MonticuloMax<Integer> m = MonticuloMax.construir(fuente, Integer::compare);
                    for (int j = 0; j < k; j++) {
                        sumidero += m.extraerMax();
                    }
                });

                // Una pasada más contando comparaciones (independiente de la máquina)
                ListaEnlazada<Integer> copia = copiar(valores);
                copia.ordenar((a, b) -> { comp[0]++; return mayorPrimero.compare(a, b); });
                MonticuloMax<Integer> m1 = new MonticuloMax<>((a, b) -> { comp[1]++; return Integer.compare(a, b); });
                for (Integer v : valores) {
                    m1.insertar(v);
                }
                MonticuloMax<Integer> m2 = MonticuloMax.construir(fuente, (a, b) -> { comp[2]++; return Integer.compare(a, b); });
                for (int j = 0; j < k; j++) {
                    m1.extraerMax();
                    m2.extraerMax();
                }
                fila(csv, n, k, ordenar, insertando, floyd, comp[0], comp[1], comp[2]);
            }
        }
    }

    // ------------------------------------------------------------------ E3

    // "¿Qué hacemos hoy?" completo (filtrar con bits + puntuar + top-5) sobre catálogos sintéticos
    private static void e3Recomendador() throws IOException {
        Preferencias preferencias = new Preferencias().buscar(Etiqueta.SOCIAL, Etiqueta.COMIDA, Etiqueta.AIRE_LIBRE)
                .evitar(Etiqueta.NOCTURNO).presupuesto(2);
        try (PrintWriter csv = csv("e3_recomendador.csv", "n,ns_recomendar,candidatas")) {
            for (int n : new int[] {68, 300, 1000, 3000, 10000, 30000, 100000}) {
                ListaEnlazada<Lugar> lugares = lugaresSinteticos(n);
                int candidatas = 0;
                for (Lugar lugar : lugares) {
                    boolean sirve = (lugar.getEtiquetas() & preferencias.getEvitadas()) == 0
                            && lugar.getPrecio() <= preferencias.getPresupuestoMaximo()
                            && (lugar.getEtiquetas() & preferencias.getBuscadas()) != 0;
                    candidatas += sirve ? 1 : 0;
                }
                double ns = medianaNs(() -> sumidero += Recomendador.recomendar(lugares, preferencias, UNAL, 5).tamano());
                fila(csv, n, ns, candidatas);
            }
        }
    }

    // ------------------------------------------------------------------ E4

    // Por qué el historial es una lista enlazada: insertar al inicio en lista O(1) vs. arreglo O(n)
    private static void e4InsertarAlInicio() throws IOException {
        try (PrintWriter csv = csv("e4_insertar_al_inicio.csv", "n,ns_total_lista,ns_total_arreglo,movimientos_arreglo")) {
            for (int n : new int[] {100, 300, 1000, 3000, 10000, 30000}) {
                double lista = medianaNs(() -> {
                    ListaEnlazada<Integer> l = new ListaEnlazada<>();
                    for (int i = 0; i < n; i++) {
                        l.agregarAlInicio(i);
                    }
                    sumidero += l.tamano();
                });
                double arreglo = medianaNs(() -> {
                    Object[] a = new Object[n];
                    int tam = 0;
                    for (int i = 0; i < n; i++) {
                        for (int j = tam; j > 0; j--) { // correr todo un puesto a la derecha
                            a[j] = a[j - 1];
                        }
                        a[0] = i;
                        tam++;
                    }
                    sumidero += tam;
                });
                long movimientos = (long) n * (n - 1) / 2;
                fila(csv, n, lista, arreglo, movimientos);
            }
        }
    }

    // ------------------------------------------------------------------ E5

    // Merge sort sobre la lista: el tiempo dividido entre n log2 n debería ser casi constante
    private static void e5MergeSort() throws IOException {
        try (PrintWriter csv = csv("e5_merge_sort.csv", "n,ns_ordenar,comparaciones,comparaciones_sobre_nlog2n,ns_sobre_nlog2n")) {
            for (int n : new int[] {1000, 3000, 10000, 30000, 100000, 300000}) {
                Random azar = new Random(SEMILLA + 7 * n);
                Integer[] valores = new Integer[n];
                for (int i = 0; i < n; i++) {
                    valores[i] = azar.nextInt();
                }
                double ns = medianaNs(() -> {
                    ListaEnlazada<Integer> l = copiar(valores);
                    l.ordenar(Integer::compare);
                    sumidero += l.obtenerPrimero();
                });
                long[] comp = new long[1];
                copiar(valores).ordenar((a, b) -> { comp[0]++; return Integer.compare(a, b); });
                double nlogn = n * (Math.log(n) / Math.log(2));
                fila(csv, n, ns, comp[0], comp[0] / nlogn, ns / nlogn);
            }
        }
    }

    // ------------------------------------------------------------------ E6

    // Guardar y cargar todos los parches: debería crecer linealmente con el número de parches
    private static void e6Persistencia() throws IOException {
        CatalogoLugares catalogo = new CatalogoLugares(DatosDemo.lugares());
        ListaEnlazada<Usuario> usuarios = DatosDemo.usuarios();
        ListaEnlazada<Ubicacion> ubicaciones = DatosDemo.ubicaciones();
        Usuario[] gente = new Usuario[usuarios.tamano()];
        int g = 0;
        for (Usuario u : usuarios) {
            gente[g++] = u;
        }
        Lugar[] sitios = new Lugar[catalogo.cantidad()];
        int s = 0;
        for (Lugar l : catalogo.todos()) {
            sitios[s++] = l;
        }
        try (PrintWriter csv = csv("e6_persistencia.csv", "parches,personas,bytes,ns_guardar,ns_cargar,ns_cargar_por_parche")) {
            for (int p : new int[] {100, 300, 1000, 3000, 10000, 30000}) {
                Random azar = new Random(SEMILLA + p);
                GestorParches gestor = new GestorParches();
                int personas = 0;
                for (int i = 0; i < p; i++) {
                    int capacidad = 2 + azar.nextInt(14);
                    Parche parche = gestor.crear(gente[azar.nextInt(gente.length)], sitios[azar.nextInt(sitios.length)],
                            "Plan " + i, AHORA.plusDays(1 + azar.nextInt(30)), capacidad, AHORA);
                    int interesados = azar.nextInt(capacidad + 3);
                    for (int j = 0; j < interesados; j++) {
                        parche.unirse(gente[azar.nextInt(gente.length)]);
                    }
                    personas += parche.cantidadParticipantes() + parche.cantidadEnEspera();
                }
                HistorialVistas historial = new HistorialVistas(10);
                String[] texto = new String[1];
                double guardar = medianaNs(() -> {
                    try {
                        StringWriter salida = new StringWriter();
                        Almacen.guardar(salida, gestor, historial, gente[0], ubicaciones.obtenerPrimero());
                        texto[0] = salida.toString();
                    } catch (IOException e) {
                        throw new IllegalStateException(e);
                    }
                });
                double cargar = medianaNs(() -> {
                    try {
                        sumidero += Almacen.cargar(new StringReader(texto[0]), catalogo, usuarios, ubicaciones, 10, AHORA)
                                .gestor.cantidad();
                    } catch (IOException e) {
                        throw new IllegalStateException(e);
                    }
                });
                fila(csv, p, personas, texto[0].getBytes(StandardCharsets.UTF_8).length, guardar, cargar, cargar / p);
            }
        }
    }

    // ------------------------------------------------------------------ E7

    // Por qué importa la función hash: hashCode de String (polinomial, base 31) vs. sumar los caracteres
    private static final class ClaveSuma {
        static long comparaciones;
        final String texto;

        ClaveSuma(String texto) {
            this.texto = texto;
        }

        @Override
        public int hashCode() {
            int suma = 0;
            for (int i = 0; i < texto.length(); i++) {
                suma += texto.charAt(i);
            }
            return suma;
        }

        @Override
        public boolean equals(Object otro) {
            comparaciones++;
            return otro instanceof ClaveSuma && ((ClaveSuma) otro).texto.equals(texto);
        }
    }

    private static final class ClavePolinomial {
        static long comparaciones;
        final String texto;

        ClavePolinomial(String texto) {
            this.texto = texto;
        }

        @Override
        public int hashCode() {
            return texto.hashCode();
        }

        @Override
        public boolean equals(Object otro) {
            comparaciones++;
            return otro instanceof ClavePolinomial && ((ClavePolinomial) otro).texto.equals(texto);
        }
    }

    private static void e7CalidadDelHash() throws IOException {
        try (PrintWriter csv = csv("e7_calidad_hash.csv",
                "n,casillas,cadena_mas_larga_polinomial,cadena_mas_larga_suma,"
                        + "comparaciones_promedio_polinomial,comparaciones_promedio_suma")) {
            for (int n : new int[] {100, 1000, 10000, 50000}) {
                TablaHash<ClavePolinomial, Integer> buena = new TablaHash<>();
                TablaHash<ClaveSuma, Integer> mala = new TablaHash<>();
                for (int i = 0; i < n; i++) {
                    String id = String.format(Locale.ROOT, "PCH-%06d", i); // ids como los de la app
                    buena.poner(new ClavePolinomial(id), i);
                    mala.poner(new ClaveSuma(id), i);
                }
                ClavePolinomial.comparaciones = 0;
                ClaveSuma.comparaciones = 0;
                for (int i = 0; i < n; i++) {
                    String id = String.format(Locale.ROOT, "PCH-%06d", i);
                    sumidero += buena.obtener(new ClavePolinomial(id));
                    sumidero += mala.obtener(new ClaveSuma(id));
                }
                fila(csv, n, buena.capacidad(), buena.cadenaMasLarga(), mala.cadenaMasLarga(),
                        (double) ClavePolinomial.comparaciones / n, (double) ClaveSuma.comparaciones / n);
            }
        }
    }

    // ------------------------------------------------------------------ E8

    // Memoria aproximada por elemento: n enteros en un arreglo, una ListaEnlazada y una TablaHash.
    // Se mide la memoria ocupada del montón antes y después de construir cada estructura (los Integer
    // se crean antes, así solo se mide la estructura). Es una aproximación: depende de la JVM.
    private static void e8Memoria() throws IOException {
        int n = 200_000;
        Integer[] valores = new Integer[n];
        for (int i = 0; i < n; i++) {
            valores[i] = i + 1000; // fuera del caché de Integer
        }
        try (PrintWriter csv = csv("e8_memoria.csv", "estructura,n,bytes_por_elemento")) {
            fila(csv, "arreglo Object[]", n, bytesPorElemento(n, () -> {
                Object[] a = new Object[n];
                for (int i = 0; i < n; i++) {
                    a[i] = valores[i];
                }
                return a;
            }));
            fila(csv, "ListaEnlazada", n, bytesPorElemento(n, () -> {
                ListaEnlazada<Integer> l = new ListaEnlazada<>();
                for (Integer v : valores) {
                    l.agregarAlFinal(v);
                }
                return l;
            }));
            fila(csv, "TablaHash", n, bytesPorElemento(n, () -> {
                TablaHash<Integer, Integer> t = new TablaHash<>();
                for (Integer v : valores) {
                    t.poner(v, v);
                }
                return t;
            }));
        }
    }

    private interface Constructor {
        Object construir();
    }

    private static double bytesPorElemento(int n, Constructor constructor) {
        double[] medidas = new double[5];
        for (int r = 0; r < medidas.length; r++) {
            long antes = memoriaUsada();
            Object estructura = constructor.construir();
            long despues = memoriaUsada();
            sumidero += estructura.hashCode() & 1;
            medidas[r] = (double) (despues - antes) / n;
        }
        return mediana(medidas);
    }

    private static long memoriaUsada() {
        Runtime rt = Runtime.getRuntime();
        for (int i = 0; i < 4; i++) {
            System.gc();
            try {
                Thread.sleep(30);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
        return rt.totalMemory() - rt.freeMemory();
    }

    // ------------------------------------------------------------------ utilidades

    private static void entorno() throws IOException {
        try (PrintWriter csv = csv("entorno.csv", "clave,valor")) {
            fila(csv, "java", System.getProperty("java.vm.name") + " " + System.getProperty("java.version"));
            fila(csv, "sistema", System.getProperty("os.name") + " " + System.getProperty("os.arch"));
            fila(csv, "nucleos", Runtime.getRuntime().availableProcessors());
            fila(csv, "memoria_maxima_mb", Runtime.getRuntime().maxMemory() / (1024 * 1024));
            fila(csv, "repeticiones", REPETICIONES);
            fila(csv, "calentamiento", CALENTAMIENTO);
            fila(csv, "semilla", SEMILLA);
        }
    }

    // Lugares con id L000001…, categoría, precio, etiquetas y coordenadas al azar cerca de Bogotá
    private static ListaEnlazada<Lugar> lugaresSinteticos(int n) {
        Random azar = new Random(SEMILLA + n);
        Categoria[] categorias = Categoria.values();
        Etiqueta[] etiquetas = Etiqueta.values();
        ListaEnlazada<Lugar> lugares = new ListaEnlazada<>();
        for (int i = 0; i < n; i++) {
            int mascara = 0;
            for (int e = 0; e < 3; e++) {
                mascara |= Etiqueta.mascara(etiquetas[azar.nextInt(etiquetas.length)]);
            }
            lugares.agregarAlFinal(new Lugar(String.format(Locale.ROOT, "L%06d", i), "Lugar " + i,
                    categorias[azar.nextInt(categorias.length)], null, null,
                    4.45 + azar.nextDouble() * 0.4, -74.25 + azar.nextDouble() * 0.3,
                    azar.nextInt(Lugar.PRECIO_MAXIMO + 1), mascara, null));
        }
        return lugares;
    }

    private static ListaEnlazada<Integer> copiar(Integer[] valores) {
        ListaEnlazada<Integer> l = new ListaEnlazada<>();
        for (Integer v : valores) {
            l.agregarAlFinal(v);
        }
        return l;
    }

    // Calienta (CALENTAMIENTO corridas) y devuelve la mediana de REPETICIONES corridas, en nanosegundos
    private static double medianaNs(Runnable trabajo) {
        for (int i = 0; i < CALENTAMIENTO; i++) {
            trabajo.run();
        }
        double[] tiempos = new double[REPETICIONES];
        for (int r = 0; r < REPETICIONES; r++) {
            long t0 = System.nanoTime();
            trabajo.run();
            tiempos[r] = System.nanoTime() - t0;
        }
        return mediana(tiempos);
    }

    // Ordena por inserción (son 5 a 7 valores) y toma el del medio
    private static double mediana(double[] v) {
        double[] a = v.clone();
        for (int i = 1; i < a.length; i++) {
            double x = a[i];
            int j = i - 1;
            while (j >= 0 && a[j] > x) {
                a[j + 1] = a[j];
                j--;
            }
            a[j + 1] = x;
        }
        return a[a.length / 2];
    }

    private static PrintWriter csv(String nombre, String encabezado) throws IOException {
        System.out.println("-> " + nombre);
        PrintWriter salida = new PrintWriter(new OutputStreamWriter(
                new FileOutputStream(new File(carpeta, nombre)), StandardCharsets.UTF_8));
        salida.println(encabezado);
        return salida;
    }

    private static void fila(PrintWriter csv, Object... valores) {
        StringBuilder linea = new StringBuilder();
        for (Object v : valores) {
            if (linea.length() > 0) {
                linea.append(',');
            }
            if (v instanceof Double) {
                linea.append(String.format(Locale.ROOT, "%.3f", (Double) v));
            } else {
                linea.append(v);
            }
        }
        csv.println(linea);
        System.out.println("   " + linea);
    }
}
