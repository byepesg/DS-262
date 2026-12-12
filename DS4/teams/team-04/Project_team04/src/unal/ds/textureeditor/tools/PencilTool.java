package unal.ds.textureeditor.tools;

import unal.ds.textureeditor.EditorState;
import unal.ds.textureeditor.command.PixelChangeCommand;

/** Lápiz (o borrador si erase = true). Un trazo completo es UNA acción en el historial. */
public class PencilTool implements Tool {
    private final boolean erase;
    private PixelChangeCommand stroke;
    private int lastFace = -1, lastX, lastY;

    public PencilTool(boolean erase) { this.erase = erase; }

    @Override public void press(EditorState s, int face, int x, int y, boolean shift, boolean ctrl) {
        stroke = new PixelChangeCommand(s.block);
        if (!erase) s.rememberColor();
        stamp(s, face, x, y);
        lastFace = face; lastX = x; lastY = y;
    }

    @Override public void drag(EditorState s, int face, int x, int y) {
        if (stroke == null) return;
        if (face == lastFace) line(s, face, lastX, lastY, x, y);   // rellena huecos si el mouse va rápido
        else stamp(s, face, x, y);
        lastFace = face; lastX = x; lastY = y;
    }

    @Override public void release(EditorState s) {
        if (stroke != null && !stroke.isEmpty()) s.history.push(stroke);
        stroke = null;
        lastFace = -1;
    }

    private void stamp(EditorState s, int face, int x, int y) {
        int b = Math.max(1, s.brushSize), half = b / 2;
        int argb = erase ? 0 : s.colorArgb();
        for (int dy = 0; dy < b; dy++)
            for (int dx = 0; dx < b; dx++) {
                int px = x - half + dx, py = y - half + dy;
                if (!s.block.inside(px, py)) continue;
                int idx = s.block.index(face, px, py);
                if (s.canEdit(idx)) stroke.record(idx, argb);
            }
    }

    /** Bresenham: O(max(|dx|,|dy|)) estampas. */
    private void line(EditorState s, int f, int x0, int y0, int x1, int y1) {
        int dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0);
        int sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1, err = dx + dy;
        while (true) {
            stamp(s, f, x0, y0);
            if (x0 == x1 && y0 == y1) break;
            int e2 = 2 * err;
            if (e2 >= dy) { err += dy; x0 += sx; }
            if (e2 <= dx) { err += dx; y0 += sy; }
        }
    }
}
