package vista.componentes;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.LayoutManager;
import java.awt.RenderingHints;
import java.awt.geom.RoundRectangle2D;
import javax.swing.BorderFactory;
import javax.swing.JPanel;

/** Panel con esquinas redondeadas, borde sutil y franja de color opcional a la izquierda. */
public class Tarjeta extends JPanel {

    private Color fondo;
    private Color borde;
    private Color franja;
    private final int radio;

    public Tarjeta(LayoutManager layout, Color fondo, Color borde, int radio, int relleno) {
        super(layout);
        this.fondo = fondo;
        this.borde = borde;
        this.radio = radio;
        setOpaque(false);
        setBorder(BorderFactory.createEmptyBorder(relleno, relleno, relleno, relleno));
    }

    public void setFondo(Color fondo) {
        this.fondo = fondo;
        repaint();
    }

    public void setColorBorde(Color borde) {
        this.borde = borde;
        repaint();
    }

    /** Franja vertical de color en el borde izquierdo (null para quitarla). */
    public void setFranja(Color franja) {
        this.franja = franja;
        repaint();
    }

    @Override
    protected void paintComponent(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        int w = getWidth();
        int h = getHeight();
        RoundRectangle2D forma = new RoundRectangle2D.Double(0.5, 0.5, w - 1, h - 1, radio, radio);

        if (fondo != null) {
            g2.setColor(fondo);
            g2.fill(forma);
        }
        if (franja != null) {
            g2.setClip(forma);
            g2.setColor(franja);
            g2.fillRect(0, 0, 4, h);
            g2.setClip(null);
        }
        if (borde != null) {
            g2.setColor(borde);
            g2.setStroke(new BasicStroke(1f));
            g2.draw(forma);
        }
        g2.dispose();
        super.paintComponent(g);
    }
}
