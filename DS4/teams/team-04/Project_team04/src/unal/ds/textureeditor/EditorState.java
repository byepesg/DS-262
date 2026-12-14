package unal.ds.textureeditor;

import java.awt.Point;
import java.awt.image.BufferedImage;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import unal.ds.textureeditor.command.PixelChangeCommand;
import unal.ds.textureeditor.command.UndoRedoManager;
import unal.ds.textureeditor.model.BlockModel;
import unal.ds.textureeditor.model.ColorSpaceUtils;
import unal.ds.textureeditor.model.Face;
import unal.ds.textureeditor.model.Selection;

/** Estado compartido del editor: bloque, selección, herramienta activa, parámetros e historial. */
public class EditorState {
    public BlockModel block;
    public int currentFace = 0;        // índice de la cara (0 = Front)
    public int rgb = 0x5D8A3A;         // color actual sin alfa
    public int alpha = 255;
    public int tolerance = 10;         // 0..100
    public boolean contiguous = true;
    public boolean wholeBlock = false; // false = solo la cara actual (aplica a filtros y a relleno no contiguo)
    public int brushSize = 1;
    public enum Tool { PAINT, ERASER, BUCKET, WAND, PICKER, RECT_SELECT, BRUSH_SELECT }
    public Tool tool = Tool.PAINT;
    public Selection selection;
    public final UndoRedoManager history = new UndoRedoManager(100);

    /** Colores usados recientemente: el más nuevo primero, sin repetidos, máximo RECENT_MAX. */
    public static final int RECENT_MAX = 12;
    public final ArrayDeque<Integer> recentColors = new ArrayDeque<>();

    private final List<Runnable> listeners = new ArrayList<>();

    public EditorState() { newBlock(16); }

    public void newBlock(int n) { setBlock(new BlockModel(n)); }

    /** Reemplaza el bloque (nuevo o importado): reinicia selección, cara actual e historial. */
    public void setBlock(BlockModel m) {
        block = m;
        selection = new Selection(m.totalPixels);
        currentFace = 0;
        history.clear();
        fireChanged();
    }

    /** Fija el color actual (ARGB). */
    public void setColor(int argb) {
        rgb = argb & 0xFFFFFF;
        alpha = argb >>> 24;
        fireChanged();
    }

    /** Mueve el color actual al frente de la lista de recientes. O(RECENT_MAX) por la búsqueda del repetido. */
    public void rememberColor() {
        int c = colorArgb();
        if (!recentColors.isEmpty() && recentColors.peekFirst() == c) return;
        recentColors.remove(Integer.valueOf(c));
        recentColors.addFirst(c);
        while (recentColors.size() > RECENT_MAX) recentColors.removeLast();
    }

    public int colorArgb() { return (alpha << 24) | (rgb & 0xFFFFFF); }

    /** Un píxel se puede editar si no hay selección o si está seleccionado. */
    public boolean canEdit(int idx) { return !selection.hasAny() || selection.isSelected(idx); }

    public void undo() { if (history.undo()) fireChanged(); }
    public void redo() { if (history.redo()) fireChanged(); }

    /**
     * Aplica matiz (grados), saturación y brillo (fracciones -1..1) con ColorSpaceUtils.
     * Alcance: la selección si existe; si no, la cara actual (o todo el bloque si wholeBlock).
     * Es una sola acción en el historial. Devuelve false si no cambió nada.
     */
    public boolean applyHsb(float hueDeg, float sat, float bri) {
        if (hueDeg == 0 && sat == 0 && bri == 0) return false;
        PixelChangeCommand cmd = new PixelChangeCommand(block);
        int n = block.n, per = block.pixelsPerFace;
        boolean sel = selection.hasAny();
        for (int f = 0; f < Face.COUNT; f++) {
            if (!sel && !wholeBlock && f != currentFace) continue;
            int base = f * per;
            List<Point> pts = new ArrayList<>();
            for (int i = 0; i < per; i++)
                if (!sel || selection.isSelected(base + i)) pts.add(new Point(i % n, i / n));
            if (pts.isEmpty()) continue;

            int[] px = block.pixels(f);
            int[] before = px.clone();
            BufferedImage img = block.image(f);
            if (hueDeg != 0) ColorSpaceUtils.hueShift(img, pts, hueDeg);
            if (sat != 0) ColorSpaceUtils.saturationShift(img, pts, sat);
            if (bri != 0) ColorSpaceUtils.brightnessShift(img, pts, bri);
            int[] after = px.clone();
            System.arraycopy(before, 0, px, 0, per);          // se restaura y se registra vía record()
            for (int i = 0; i < per; i++)
                if (after[i] != before[i]) cmd.record(base + i, after[i]);
        }
        if (cmd.isEmpty()) return false;
        history.push(cmd);
        fireChanged();
        return true;
    }

    public void addListener(Runnable r) { listeners.add(r); }
    public void fireChanged() { for (Runnable r : listeners) r.run(); }
}
