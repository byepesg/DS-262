package unal.ds.textureeditor.view;

import java.awt.Dimension;
import java.awt.Graphics;
import javax.swing.JButton;

/** Botón plano con esquinas redondeadas y estados hover/presionado. primary = relleno de color de acento. */
public class FlatButton extends JButton {
    private final boolean primary;

    public FlatButton(String text) { this(text, false); }

    public FlatButton(String text, boolean primary) {
        super(text);
        this.primary = primary;
        Theme.initFlat(this);
    }

    @Override protected void paintComponent(Graphics g) { Theme.paintFlat(g, this, primary); }

    @Override public Dimension getPreferredSize() {
        return isPreferredSizeSet() ? super.getPreferredSize() : Theme.flatSize(this);
    }
}
