package vista.componentes;

import java.awt.Color;
import java.awt.Font;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.geom.RoundRectangle2D;
import javax.swing.BorderFactory;
import javax.swing.JLabel;
import vista.Tema;

/** Etiqueta pequena con fondo redondeado: "Activo", "SIGUIENTE", "Mesa 3", etc. */
public class Insignia extends JLabel {

    private Color fondo;
    private Color borde;

    public Insignia(String texto, Color fondo, Color colorTexto, Color borde) {
        super(texto);
        this.fondo = fondo;
        this.borde = borde;
        setForeground(colorTexto);
        setFont(Tema.fuente(Font.BOLD, 11));
        setBorder(BorderFactory.createEmptyBorder(3, 9, 3, 9));
        setOpaque(false);
    }

    public void setColores(Color fondo, Color colorTexto, Color borde) {
        this.fondo = fondo;
        this.borde = borde;
        setForeground(colorTexto);
        repaint();
    }

    @Override
    protected void paintComponent(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        int arco = Math.min(getHeight(), 14);
        if (fondo != null) {
            g2.setColor(fondo);
            g2.fill(new RoundRectangle2D.Double(0, 0, getWidth(), getHeight(), arco, arco));
        }
        if (borde != null) {
            g2.setColor(borde);
            g2.draw(new RoundRectangle2D.Double(0.5, 0.5, getWidth() - 1, getHeight() - 1, arco, arco));
        }
        g2.dispose();
        super.paintComponent(g);
    }
}
