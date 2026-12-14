package co.edu.unal.asignacion;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Random;

/** Benchmark comparativo reproducible: Entrega 2 (PriorityQueue) vs Entrega 3 (MonticuloIndexado). */
public final class EvaluacionRendimiento {
    private static final int OPERACIONES_MOD = 1000;
    private static final int TOP_K = 50;

    private EvaluacionRendimiento() { }

    public static void main(String[] args) throws IOException {
        Path destino = Path.of(args.length == 0 ? "rendimiento_v3.csv" : args[0]);
        StringBuilder csv = new StringBuilder(
                "n,mod_v2_ms,mod_v3_ms,elim_v2_ms,elim_v3_ms,asignar_completo_ms,topK_ms\n");

        for (int n : new int[] {1000, 10000, 50000}) {
            long[] modV2 = new long[5];
            long[] modV3 = new long[5];
            long[] elimV2 = new long[5];
            long[] elimV3 = new long[5];
            long[] completo = new long[5];
            long[] topK = new long[5];

            for (int intento = 0; intento < 8; intento++) {
                Random rng = new Random(262);
                int[] puntajes = rng.ints(n, 0, 101).toArray();
                int[] idsObjetivo = rng.ints(OPERACIONES_MOD, 1, n + 1).toArray();
                int[] nuevosPuntajes = rng.ints(OPERACIONES_MOD, 0, 101).toArray();

                // --- Baseline V2: HashMap + PriorityQueue ---
                Comparator<Candidato> cmp = Comparator.comparingInt(Candidato::getPuntaje)
                        .thenComparingInt(Candidato::getId);
                Map<Integer, Candidato> mapaV2 = new HashMap<>(n * 2);
                PriorityQueue<Candidato> pqV2 = new PriorityQueue<>(cmp);
                for (int i = 0; i < n; i++) {
                    Candidato c = new Candidato(i + 1, "C" + (i + 1), puntajes[i]);
                    mapaV2.put(c.getId(), c);
                    pqV2.offer(c);
                }

                long t0 = System.nanoTime();
                for (int i = 0; i < OPERACIONES_MOD; i++) {
                    Candidato anterior = mapaV2.get(idsObjetivo[i]);
                    pqV2.remove(anterior); // O(N)
                    Candidato actualizado = new Candidato(anterior.getId(), anterior.getNombre(), nuevosPuntajes[i]);
                    pqV2.offer(actualizado);
                    mapaV2.put(actualizado.getId(), actualizado);
                }
                long tModV2 = System.nanoTime() - t0;

                long t1 = System.nanoTime();
                for (int id = 1; id <= OPERACIONES_MOD; id++) {
                    Candidato elim = mapaV2.remove(id);
                    if (elim != null) pqV2.remove(elim); // O(N)
                }
                long tElimV2 = System.nanoTime() - t1;

                // --- Entrega 3: GestorAsignacion con MonticuloIndexado ---
                GestorAsignacion v3 = new GestorAsignacion();
                for (int i = 0; i < n; i++) {
                    v3.registrarCandidato(i + 1, "C" + (i + 1), puntajes[i]);
                }
                v3.definirCupos(TOP_K);

                long t2 = System.nanoTime();
                for (int i = 0; i < OPERACIONES_MOD; i++) {
                    v3.modificarPuntaje(idsObjetivo[i], nuevosPuntajes[i]); // O(log N)
                }
                long tModV3 = System.nanoTime() - t2;

                long t3 = System.nanoTime();
                v3.asignarCupos(); // O(N log N)
                long tCompleto = System.nanoTime() - t3;

                long t4 = System.nanoTime();
                v3.listarAsignadosRapido(); // O(K log K)
                long tTopK = System.nanoTime() - t4;

                long t5 = System.nanoTime();
                for (int id = 1; id <= OPERACIONES_MOD; id++) {
                    v3.eliminarCandidato(id); // O(log N)
                }
                long tElimV3 = System.nanoTime() - t5;

                if (intento >= 3) {
                    int k = intento - 3;
                    modV2[k] = tModV2;
                    modV3[k] = tModV3;
                    elimV2[k] = tElimV2;
                    elimV3[k] = tElimV3;
                    completo[k] = tCompleto;
                    topK[k] = tTopK;
                }
            }

            csv.append(String.format(Locale.ROOT, "%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f%n",
                    n, medianaMs(modV2), medianaMs(modV3), medianaMs(elimV2), medianaMs(elimV3),
                    medianaMs(completo), medianaMs(topK)));
        }

        Files.writeString(destino, csv.toString(), StandardCharsets.UTF_8);
        System.out.println(csv);
        System.out.println("JVM: " + System.getProperty("java.version") + " | "
                + System.getProperty("os.name") + " " + System.getProperty("os.arch"));
    }

    private static double medianaMs(long[] muestras) {
        Arrays.sort(muestras);
        return muestras[muestras.length / 2] / 1_000_000.0;
    }
}