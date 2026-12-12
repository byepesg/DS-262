package unal.ds.textureeditor.tools;

import unal.ds.textureeditor.EditorState;

/** Cuentagotas: copia el color (y alfa) del texel al color actual. */
public class PickerTool implements Tool {
    @Override public void press(EditorState s, int face, int x, int y, boolean shift, boolean ctrl) {
        int argb = s.block.get(face, x, y);
        s.rgb = argb & 0xFFFFFF;
        s.alpha = argb >>> 24;
    }
}
