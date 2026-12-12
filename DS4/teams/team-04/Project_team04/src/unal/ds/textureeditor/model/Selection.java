package unal.ds.textureeditor.model;

import java.util.Arrays;

/** Conjunto de píxeles seleccionados (índice plano sobre las 6 caras). Mantiene su tamaño al día en O(1). */
public class Selection {
    private final boolean[] sel;
    private int count;
    private int version;   // sube con cada cambio real: permite cachear el dibujo de la selección

    public Selection(int totalPixels) { sel = new boolean[totalPixels]; }

    public boolean isSelected(int idx) { return sel[idx]; }
    public boolean hasAny() { return count > 0; }
    public int count() { return count; }
    public int version() { return version; }

    public void set(int idx, boolean value) {
        if (sel[idx] == value) return;
        sel[idx] = value;
        count += value ? 1 : -1;
        version++;
    }

    /** Aplica una región como máscara booleana: la agrega o la quita de la selección. */
    public void apply(boolean[] region, boolean add) {
        for (int i = 0; i < region.length; i++) if (region[i]) set(i, add);
    }

    /** Aplica el resultado de RegionFinder (lista de índices planos): O(k) con k = tamaño de la región. */
    public void apply(int[] indices, boolean add) {
        for (int idx : indices) set(idx, add);
    }

    public void selectRange(int from, int toExclusive) {
        for (int i = from; i < toExclusive; i++) set(i, true);
    }

    public void clear() {
        if (count == 0) return;
        Arrays.fill(sel, false);
        count = 0;
        version++;
    }

    public void selectRect(int face, int n, int x0, int y0, int x1, int y1, boolean add) {
        if (face < 0 || face >= Face.COUNT)
            throw new IllegalArgumentException("Cara inválida: " + face);
        if (n < 1 || Face.COUNT * n * n != sel.length)
            throw new IllegalArgumentException("n no coincide con el tamaño de la selección: " + n);
        int xa = Math.max(0, Math.min(x0, x1)), xb = Math.min(n - 1, Math.max(x0, x1));
        int ya = Math.max(0, Math.min(y0, y1)), yb = Math.min(n - 1, Math.max(y0, y1));
        int base = face * n * n;
        for (int y = ya; y <= yb; y++)
            for (int x = xa; x <= xb; x++)
                set(base + y * n + x, add);
    }
}
