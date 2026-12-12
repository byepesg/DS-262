package unal.ds.textureeditor;

import java.util.Arrays;
import unal.ds.textureeditor.graph.RegionFinder;
import unal.ds.textureeditor.model.BlockModel;
import unal.ds.textureeditor.model.Selection;
import unal.ds.textureeditor.tools.BucketTool;
import unal.ds.textureeditor.view.View3DPanel;

/** Mide tiempos (mediana de varias repeticiones, tras calentar la JVM) y los imprime como tabla. */
public class Benchmark {
    private static final int WARMUP = 3, REPS = 9;

    public static void main(String[] args) {
        int[] sizes = {16, 32, 64, 128, 256, 512};
        System.out.println("Mediana de " + REPS + " repeticiones, tiempos en ms (peor caso: cara vacía de un solo color)");
        System.out.printf("%-5s %-9s %-12s %-14s %-12s %-10s %-10s %-10s %-12s%n",
                "n", "6n^2", "BFS cara", "scan 6 caras", "selectRect", "bote", "undo", "redo", "mem undo (KB)");
        for (int n : sizes) {
            BlockModel b = new BlockModel(n);
            double bfs = time(() -> RegionFinder.find(b, 0, 10, true, false));
            double scan = time(() -> RegionFinder.find(b, 0, 10, false, true));
            Selection sel = new Selection(6 * n * n);
            double rect = time(() -> { sel.clear(); sel.selectRect(0, n, 0, 0, n - 1, n - 1, true); });

            double[] bucket = new double[REPS], undo = new double[REPS], redo = new double[REPS];
            long mem = 0;
            for (int i = 0; i < WARMUP + REPS; i++) {
                EditorState s = new EditorState();
                s.newBlock(n);
                long t0 = System.nanoTime();
                new BucketTool().press(s, 0, 0, 0, false, false);
                long t1 = System.nanoTime();
                s.undo();
                long t2 = System.nanoTime();
                s.redo();
                long t3 = System.nanoTime();
                if (i >= WARMUP) {
                    bucket[i - WARMUP] = (t1 - t0) / 1e6;
                    undo[i - WARMUP] = (t2 - t1) / 1e6;
                    redo[i - WARMUP] = (t3 - t2) / 1e6;
                }
                mem = 12L * n * n;   // 3 enteros por píxel cambiado (índice, antes, después)
            }
            System.out.printf("%-5d %-9d %-12.3f %-14.3f %-12.3f %-10.3f %-10.3f %-10.3f %-12d%n",
                    n, 6 * n * n, bfs, scan, rect, median(bucket), median(undo), median(redo), mem / 1024);
        }
        render3d(sizes);
    }

    /** Render 3D por ray casting: O(W*H) por cuadro, sin depender de n. Se mide a 800x600. */
    private static void render3d(int[] sizes) {
        System.out.println();
        System.out.println("Vista 3D (ray casting, 800x600, mediana de " + REPS + " cuadros, ms por cuadro)");
        System.out.printf("%-5s %-12s%n", "n", "render 3D");
        for (int n : sizes) {
            EditorState s = new EditorState();
            s.newBlock(n);
            View3DPanel p = new View3DPanel(s);
            p.setSize(800, 600);
            java.awt.image.BufferedImage img = new java.awt.image.BufferedImage(800, 600, java.awt.image.BufferedImage.TYPE_INT_ARGB);
            java.awt.Graphics2D g = img.createGraphics();
            int[] k = {0};
            double ms = time(() -> { p.setCamera(9 * k[0]++, 25, 5); p.paint(g); });   // cámara distinta = cuadro nuevo
            g.dispose();
            System.out.printf("%-5d %-12.3f%n", n, ms);
        }
    }

    private static double time(Runnable r) {
        for (int i = 0; i < WARMUP; i++) r.run();
        double[] t = new double[REPS];
        for (int i = 0; i < REPS; i++) {
            long t0 = System.nanoTime();
            r.run();
            t[i] = (System.nanoTime() - t0) / 1e6;
        }
        return median(t);
    }

    private static double median(double[] v) {
        double[] c = v.clone();
        Arrays.sort(c);
        return c[c.length / 2];
    }
}
