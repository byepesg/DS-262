package unal.ds.textureeditor.view;

import java.awt.HeadlessException;
import java.awt.Toolkit;
import java.awt.event.InputEvent;
import java.awt.event.MouseEvent;

/** Utilidades de entrada compartidas por las vistas. */
final class Inputs {
    private Inputs() { }

    private static int shortcutMask() {
        try { return Toolkit.getDefaultToolkit().getMenuShortcutKeyMaskEx(); }
        catch (HeadlessException ex) { return InputEvent.CTRL_DOWN_MASK; }   // sin pantalla (pruebas)
    }

    /** Ctrl en Windows/Linux, Cmd en macOS (allí Ctrl+click se interpreta como click derecho). */
    static boolean subtractKey(MouseEvent e) {
        return (e.getModifiersEx() & shortcutMask()) != 0;
    }
}
