package pathlab;

import java.nio.file.*;
import java.util.*;
import java.io.*;

/** Experimento reproducible: mismas entradas, rotación del orden y muestras individuales. */
public final class Experiment {
    private static final int[] SIZES = {20, 50, 100, 200};
    private static final String[] FAMILIES = {"abierto", "obstaculos15", "obstaculos30", "ponderado", "desconectado"};
    private static final long SEED = 2622026L;
    private static final int SEEDS = 10, WARMUP = 8, REPETITIONS = 15;
    private Experiment() {}

    public static void main(String[] args) throws IOException {
        Path output = Path.of(args.length == 0 ? "resultados" : args[0]);
        Files.createDirectories(output);
        Path maps = output.resolve("mapas_experimento");
        Files.createDirectories(maps);
        try (PrintWriter csv = new PrintWriter(Files.newBufferedWriter(output.resolve("muestras.csv")))) {
            csv.println("familia,lado,semilla,algoritmo,repeticion,ruta,pasos,costo,explorados,frontera_maxima,capacidad_frontera,tiempo_ns");
            // Warm up the JVM before the first measured workload.
            Path warm = maps.resolve("calentamiento.txt");
            Files.writeString(warm, generate("obstaculos15", 100, SEED));
            GridMap wm = GridMap.load(warm);
            for (int i=0; i<25; i++) for (String a : List.of("BFS","Dijkstra","A*")) run(wm,a);
            Files.delete(warm);
            for (int n : SIZES) for (String family : FAMILIES) for (int s=0; s<SEEDS; s++) {
                long seed = SEED + s;
                Path file = maps.resolve(family + "_" + n + "_" + seed + ".txt");
                Files.writeString(file, generate(family,n,seed));
                GridMap map = GridMap.load(file);
                List<String> algorithms = family.equals("ponderado") ? List.of("Dijkstra","A*") : List.of("BFS","Dijkstra","A*");
                for (int i=0; i<WARMUP; i++) for (String a:algorithms) run(map,a);
                for (int rep=0; rep<REPETITIONS; rep++) {
                    Long expected = null;
                    for (int j=0; j<algorithms.size(); j++) {
                        String a = algorithms.get((rep+j)%algorithms.size());
                        SearchResult r = run(map,a);
                        if (expected != null && expected != r.totalCost()) throw new AssertionError("Costos distintos: " + file);
                        expected = r.totalCost();
                        if (r.found() == family.equals("desconectado")) throw new AssertionError("Conectividad inesperada: " + file);
                        csv.printf(Locale.ROOT,"%s,%d,%d,%s,%d,%s,%d,%d,%d,%d,%d,%d%n",family,n,seed,a,rep,r.found(),r.steps(),r.totalCost(),r.explored(),r.peakFrontier(),r.frontierCapacity(),r.elapsedNanos());
                    }
                }
            }
            if (csv.checkError()) throw new IOException("No se pudo escribir CSV");
        }
        System.out.println("Experimento completo: 200 casos, 8400 mediciones. " + output.resolve("muestras.csv"));
    }

    static SearchResult run(GridMap map, String name) {
        return switch(name) { case "BFS" -> PathFinder.bfs(map); case "Dijkstra" -> PathFinder.dijkstra(map); case "A*" -> PathFinder.astar(map); default -> throw new IllegalArgumentException(name); };
    }

    static String generate(String family,int n,long seed) {
        Random random = new Random(seed);
        char[][] cells = new char[n][n];
        double p = switch(family) { case "obstaculos15", "ponderado" -> .15; case "obstaculos30" -> .30; default -> 0; };
        for(int r=0;r<n;r++) for(int c=0;c<n;c++) {
            boolean corridor = r==0 || c==n-1;
            cells[r][c] = !corridor && random.nextDouble()<p ? '#' : family.equals("ponderado") ? (char)('1'+random.nextInt(9)) : '.';
        }
        if (family.equals("desconectado")) {
            int barrierRow = 1 + random.nextInt(n - 2);
            Arrays.fill(cells[barrierRow], '#');
            cells[0][random.nextInt(n)] = 'S';
            cells[n - 1][random.nextInt(n)] = 'E';
        } else {
            cells[0][random.nextInt(n - 1)] = 'S';
            cells[1 + random.nextInt(n - 1)][n - 1] = 'E';
        }
        StringBuilder b = new StringBuilder();
        for(char[] row:cells) b.append(row).append('\n');
        return b.toString();
    }
}
