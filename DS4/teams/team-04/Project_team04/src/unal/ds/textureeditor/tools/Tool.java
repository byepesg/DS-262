package unal.ds.textureeditor.tools;

import unal.ds.textureeditor.EditorState;

/** Comportamiento de una herramienta del lienzo. Recibe coordenadas de texel, sin depender de Swing. */
public interface Tool {
    void press(EditorState s, int face, int x, int y, boolean shift, boolean ctrl);
    default void drag(EditorState s, int face, int x, int y) { }
    default void release(EditorState s) { }
}
