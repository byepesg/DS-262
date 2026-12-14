package unal.ds.textureeditor.tools;

import unal.ds.textureeditor.EditorState;

/** Cuentagotas: copia el color (y alfa) del texel al color actual. Ignora los píxeles totalmente transparentes. */
public class PickerTool implements Tool {
    @Override public void press(EditorState s, int face, int x, int y, boolean shift, boolean ctrl) {
        int argb = s.block.get(face, x, y);
        if ((argb >>> 24) == 0) return;   // un píxel vacío no tiene color que copiar
        s.rgb = argb & 0xFFFFFF;
        s.alpha = argb >>> 24;
    }
}
