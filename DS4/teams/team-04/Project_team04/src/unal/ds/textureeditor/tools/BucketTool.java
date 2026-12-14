package unal.ds.textureeditor.tools;

import unal.ds.textureeditor.EditorState;
import unal.ds.textureeditor.command.PixelChangeCommand;
import unal.ds.textureeditor.graph.RegionFinder;

/** Bote de pintura: RegionFinder (BFS) + una sola acción en el historial. Respeta la selección. */
public class BucketTool implements Tool {
    @Override public void press(EditorState s, int face, int x, int y, boolean shift, boolean ctrl) {
        int start = s.block.index(face, x, y);
        int[] region = RegionFinder.find(s.block, start, s.tolerance, s.contiguous, s.wholeBlock);
        PixelChangeCommand cmd = new PixelChangeCommand(s.block);
        int argb = s.colorArgb();
        for (int idx : region) if (s.canEdit(idx)) cmd.record(idx, argb);
        if (!cmd.isEmpty()) { s.history.push(cmd); s.rememberColor(); }
    }
}
