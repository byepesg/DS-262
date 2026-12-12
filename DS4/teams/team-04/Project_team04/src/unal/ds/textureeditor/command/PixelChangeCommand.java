package unal.ds.textureeditor.command;

import java.util.Arrays;
import unal.ds.textureeditor.model.BlockModel;

/**
 * Cambio de píxeles registrado como tres arreglos paralelos (índice, color antes, color después).
 * record() escribe en el modelo y guarda el cambio en O(1) amortizado (arreglos que duplican su tamaño).
 * undo() recorre en orden inverso, así que varias escrituras sobre el mismo píxel (un trazo que pasa dos veces)
 * se revierten correctamente.
 */
public class PixelChangeCommand implements Command {
    private final BlockModel model;
    private int[] idx = new int[64];
    private int[] before = new int[64];
    private int[] after = new int[64];
    private int size;

    public PixelChangeCommand(BlockModel model) { this.model = model; }

    /** Escribe argb en el píxel y lo registra. Devuelve false (sin registrar) si el color ya era ese. */
    public boolean record(int pixelIdx, int argb) {
        int old = model.get(pixelIdx);
        if (old == argb) return false;
        if (size == idx.length) {
            int cap = size * 2;
            idx = Arrays.copyOf(idx, cap);
            before = Arrays.copyOf(before, cap);
            after = Arrays.copyOf(after, cap);
        }
        idx[size] = pixelIdx;
        before[size] = old;
        after[size] = argb;
        size++;
        model.set(pixelIdx, argb);
        return true;
    }

    public boolean isEmpty() { return size == 0; }
    public int size() { return size; }
    /** Memoria aproximada de los tres arreglos (3 enteros por cambio). */
    public long memoryBytes() { return 12L * idx.length; }

    @Override public void execute() {
        for (int i = 0; i < size; i++) model.set(idx[i], after[i]);
    }

    @Override public void undo() {
        for (int i = size - 1; i >= 0; i--) model.set(idx[i], before[i]);
    }
}
