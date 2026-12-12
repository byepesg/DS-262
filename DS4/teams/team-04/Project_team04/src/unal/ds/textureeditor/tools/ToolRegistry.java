package unal.ds.textureeditor.tools;

import java.util.EnumMap;
import unal.ds.textureeditor.EditorState;

/** Crea el conjunto de herramientas de edición (las comparten las vistas 2D y 3D, cada una con sus propias instancias). */
public final class ToolRegistry {
    private ToolRegistry() { }

    public static EnumMap<EditorState.Tool, Tool> create() {
        EnumMap<EditorState.Tool, Tool> m = new EnumMap<>(EditorState.Tool.class);
        m.put(EditorState.Tool.PAINT, new PencilTool(false));
        m.put(EditorState.Tool.ERASER, new PencilTool(true));
        m.put(EditorState.Tool.BUCKET, new BucketTool());
        m.put(EditorState.Tool.WAND, new WandTool());
        m.put(EditorState.Tool.PICKER, new PickerTool());
        m.put(EditorState.Tool.BRUSH_SELECT, new BrushSelectTool());
        return m;
    }
}
