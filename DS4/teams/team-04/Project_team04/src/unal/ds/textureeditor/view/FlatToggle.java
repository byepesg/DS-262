package unal.ds.textureeditor.view;

import java.awt.Dimension;
import java.awt.Graphics;
import javax.swing.Icon;
import javax.swing.JToggleButton;

/** Botón de dos estados con el mismo estilo plano; seleccionado = tinte y borde de acento. */
public class FlatToggle extends JToggleButton {
    public FlatToggle(String text) {
        super(text);
        Theme.initFlat(this);
    }

    public FlatToggle(Icon icon, int size) {
        super(icon);
        Theme.initFlat(this);
        setPreferredSize(new Dimension(size, size));
    }

    @Override protected void paintComponent(Graphics g) { Theme.paintFlat(g, this, false); }

    @Override public Dimension getPreferredSize() {
        return isPreferredSizeSet() ? super.getPreferredSize() : Theme.flatSize(this);
    }
}
