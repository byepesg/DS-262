package vista.componentes;

import java.awt.Color;
import java.awt.Dimension;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.RenderingHints;
import javax.swing.BorderFactory;
import javax.swing.JButton;
import javax.swing.JComponent;
import javax.swing.JScrollPane;
import javax.swing.plaf.basic.BasicScrollBarUI;
import vista.Tema;

/** Barra de desplazamiento delgada y oscura para los JScrollPane. */
public final class EstiloScroll {

    private EstiloScroll() { }

    public static void aplicar(JScrollPane scroll) {
        scroll.setBorder(BorderFactory.createEmptyBorder());
        scroll.setOpaque(false);
        scroll.getViewport().setOpaque(false);
        scroll.getVerticalScrollBar().setUI(new BarraDelgada());
        scroll.getVerticalScrollBar().setPreferredSize(new Dimension(10, 0));
        scroll.getVerticalScrollBar().setOpaque(false);
        scroll.getVerticalScrollBar().setUnitIncrement(16);
        scroll.getHorizontalScrollBar().setUI(new BarraDelgada());
        scroll.getHorizontalScrollBar().setPreferredSize(new Dimension(0, 10));
    }

    private static class BarraDelgada extends BasicScrollBarUI {

        @Override
        protected void configureScrollBarColors() {
            thumbColor = Tema.BORDE;
            trackColor = new Color(0, 0, 0, 0);
        }

        @Override
        protected JButton createDecreaseButton(int orientacion) {
            return botonVacio();
        }

        @Override
        protected JButton createIncreaseButton(int orientacion) {
            return botonVacio();
        }

        private JButton botonVacio() {
            JButton b = new JButton();
            b.setPreferredSize(new Dimension(0, 0));
            b.setMinimumSize(new Dimension(0, 0));
            b.setMaximumSize(new Dimension(0, 0));
            return b;
        }

        @Override
        protected void paintTrack(Graphics g, JComponent c, Rectangle limites) {
            // Pista invisible
        }

        @Override
        protected void paintThumb(Graphics g, JComponent c, Rectangle limites) {
            if (limites.isEmpty() || !scrollbar.isEnabled()) {
                return;
            }
            Graphics2D g2 = (Graphics2D) g.create();
            g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
            g2.setColor(isThumbRollover() ? Tema.TEXTO_TENUE : Tema.BORDE);
            g2.fillRoundRect(limites.x + 2, limites.y + 2, limites.width - 4, limites.height - 4, 6, 6);
            g2.dispose();
        }
    }
}
