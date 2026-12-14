package unal.ds.textureeditor.graph;

import unal.ds.textureeditor.model.BlockModel;

/**
 * Encuentra regiones de color similar. Cada cara se trata como un grafo implícito (píxel = vértice,
 * 4 vecinos = aristas), así que "contiguo" es un BFS iterativo con cola, sin recursión.
 * Complejidad: contiguo O(k) tiempo con k = píxeles de la región (k <= n^2) y O(n^2) espacio (visitados + cola);
 * no contiguo O(n^2) o O(6 n^2) si es todo el bloque.
 * Devuelve índices planos del BlockModel.
 */
public final class RegionFinder {
    private RegionFinder() { }

    public static int[] find(BlockModel b, int startIdx, int tolerance, boolean contiguous, boolean wholeBlock) {
        if (startIdx < 0 || startIdx >= b.totalPixels)
            throw new IllegalArgumentException("Índice fuera de rango: " + startIdx);
        int ref = b.get(startIdx);
        return contiguous ? bfs(b, startIdx, ref, tolerance)
                          : scan(b, b.faceOf(startIdx), ref, tolerance, wholeBlock);
    }

    private static int[] bfs(BlockModel b, int start, int ref, int tol) {
        int n = b.n, per = b.pixelsPerFace;
        int base = b.faceOf(start) * per;
        boolean[] seen = new boolean[per];
        IntQueue q = new IntQueue(per);
        int[] out = new int[per];
        int count = 0;

        int s = start - base;
        seen[s] = true;
        q.enqueue(s);
        while (!q.isEmpty()) {
            int li = q.dequeue();
            out[count++] = base + li;
            int x = li % n, y = li / n;
            if (x > 0)     visit(b, base, li - 1, ref, tol, seen, q);
            if (x < n - 1) visit(b, base, li + 1, ref, tol, seen, q);
            if (y > 0)     visit(b, base, li - n, ref, tol, seen, q);
            if (y < n - 1) visit(b, base, li + n, ref, tol, seen, q);
        }
        return java.util.Arrays.copyOf(out, count);
    }

    private static void visit(BlockModel b, int base, int li, int ref, int tol, boolean[] seen, IntQueue q) {
        if (seen[li]) return;
        if (!similar(ref, b.get(base + li), tol)) return;
        seen[li] = true;
        q.enqueue(li);
    }

    private static int[] scan(BlockModel b, int face, int ref, int tol, boolean wholeBlock) {
        int per = b.pixelsPerFace;
        int from = wholeBlock ? 0 : face * per;
        int to = wholeBlock ? b.totalPixels : (face + 1) * per;
        int[] out = new int[to - from];
        int count = 0;
        for (int i = from; i < to; i++)
            if (similar(ref, b.get(i), tol)) out[count++] = i;
        return java.util.Arrays.copyOf(out, count);
    }

    /**
     * Distancia de color en 0..100: raíz de la media de los cuadrados de las diferencias ARGB, normalizada.
     * Dos píxeles totalmente transparentes se consideran iguales sin importar su RGB.
     */
    public static boolean similar(int a, int c, int tolerance) {
        if (a == c) return true;
        if (tolerance <= 0) return false;
        int aa = a >>> 24, ca = c >>> 24;
        if (aa == 0 && ca == 0) return true;
        int da = aa - ca;
        int dr = ((a >> 16) & 0xFF) - ((c >> 16) & 0xFF);
        int dg = ((a >> 8) & 0xFF) - ((c >> 8) & 0xFF);
        int db = (a & 0xFF) - (c & 0xFF);
        double dist = Math.sqrt((da * da + dr * dr + dg * dg + db * db) / 4.0) / 255.0 * 100.0;
        return dist <= tolerance;
    }
}
