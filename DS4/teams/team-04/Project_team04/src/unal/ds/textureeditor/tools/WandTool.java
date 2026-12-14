package unal.ds.textureeditor.tools;

import unal.ds.textureeditor.EditorState;
import unal.ds.textureeditor.graph.RegionFinder;

/** Varita mágica: convierte la región similar en selección. Shift suma, Ctrl resta, sin tecla reemplaza. */
public class WandTool implements Tool {
    @Override public void press(EditorState s, int face, int x, int y, boolean shift, boolean ctrl) {
        int start = s.block.index(face, x, y);
        int[] region = RegionFinder.find(s.block, start, s.tolerance, s.contiguous, s.wholeBlock);
        if (!shift && !ctrl) s.selection.clear();
        s.selection.apply(region, !ctrl);
    }
}
