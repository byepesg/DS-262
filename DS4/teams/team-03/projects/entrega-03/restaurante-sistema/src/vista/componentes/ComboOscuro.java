package vista.componentes;

import java.awt.BasicStroke;
import java.awt.Component;
import java.awt.Cursor;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.Rectangle;
import java.awt.RenderingHints;
import java.awt.event.FocusAdapter;
import java.awt.event.FocusEvent;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.awt.geom.Path2D;
import java.awt.geom.RoundRectangle2D;
import javax.swing.BorderFactory;
import javax.swing.DefaultListCellRenderer;
import javax.swing.JButton;
import javax.swing.JComboBox;
import javax.swing.JComponent;
import javax.swing.JLabel;
import javax.swing.JList;
import javax.swing.plaf.basic.BasicComboBoxUI;
import javax.swing.plaf.basic.BasicComboPopup;
import javax.swing.plaf.basic.ComboPopup;
import vista.Tema;

/** Desplegable con estilo oscuro y redondeado, usando solo Swing. */
public class ComboOscuro<T> extends JComboBox<T> {

    private boolean hover;
    private boolean conFoco;

    public ComboOscuro(T[] elementos) {
        super(elementos);
        setUI(new UIOscura());
        setFont(Tema.fuente(Font.PLAIN, 14));
        setForeground(Tema.TEXTO);
        setBackground(Tema.FONDO);
        setOpaque(false);
        setBorder(BorderFactory.createEmptyBorder(8, 12, 8, 6));
        setCursor(Cursor.getPredefinedCursor(Cursor.HAND_CURSOR));
        setMaximumRowCount(10);

        setRenderer(new DefaultListCellRenderer() {
            @Override
            public Component getListCellRendererComponent(JList<?> lista, Object valor, int indice,
                                                          boolean seleccionado, boolean foco) {
                JLabel etiqueta = (JLabel) super.getListCellRendererComponent(lista, valor, indice, seleccionado, false);
                etiqueta.setFont(Tema.fuente(Font.PLAIN, 14));
                etiqueta.setBorder(BorderFactory.createEmptyBorder(8, 12, 8, 12));
                if (indice == -1) {                     // valor mostrado en la caja cerrada
                    etiqueta.setOpaque(false);
                    etiqueta.setForeground(Tema.TEXTO);
                    etiqueta.setBorder(BorderFactory.createEmptyBorder());
                } else {
                    etiqueta.setOpaque(true);
                    etiqueta.setBackground(seleccionado ? Tema.SUPERFICIE_HOVER : Tema.SUPERFICIE_ALTA);
                    etiqueta.setForeground(seleccionado ? Tema.ACENTO_HOVER : Tema.TEXTO);
                }
                return etiqueta;
            }
        });

        addMouseListener(new MouseAdapter() {
            @Override
            public void mouseEntered(MouseEvent e) {
                hover = true;
                repaint();
            }

            @Override
            public void mouseExited(MouseEvent e) {
                hover = false;
                repaint();
            }
        });
        addFocusListener(new FocusAdapter() {
            @Override
            public void focusGained(FocusEvent e) {
                conFoco = true;
                repaint();
            }

            @Override
            public void focusLost(FocusEvent e) {
                conFoco = false;
                repaint();
            }
        });
    }

    @Override
    public Dimension getPreferredSize() {
        Dimension d = super.getPreferredSize();
        d.height = Math.max(d.height, 40);
        return d;
    }

    @Override
    protected void paintComponent(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        RoundRectangle2D forma = new RoundRectangle2D.Double(0.5, 0.5, getWidth() - 1, getHeight() - 1, 10, 10);
        g2.setColor(Tema.FONDO);
        g2.fill(forma);
        g2.setColor(conFoco ? Tema.ACENTO : (hover ? Tema.TEXTO_TENUE : Tema.BORDE));
        g2.setStroke(new BasicStroke(conFoco ? 1.5f : 1f));
        g2.draw(forma);
        g2.dispose();
        super.paintComponent(g);
    }

    /** Interfaz personalizada: flecha propia y fondo transparente. */
    private static class UIOscura extends BasicComboBoxUI {

        @Override
        protected JButton createArrowButton() {
            JButton flecha = new JButton() {
                @Override
                protected void paintComponent(Graphics g) {
                    Graphics2D g2 = (Graphics2D) g.create();
                    g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
                    g2.setColor(Tema.TEXTO_SECUNDARIO);
                    g2.setStroke(new BasicStroke(1.8f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
                    int cx = getWidth() / 2;
                    int cy = getHeight() / 2;
                    Path2D v = new Path2D.Double();
                    v.moveTo(cx - 5, cy - 2);
                    v.lineTo(cx, cy + 3);
                    v.lineTo(cx + 5, cy - 2);
                    g2.draw(v);
                    g2.dispose();
                }
            };
            flecha.setOpaque(false);
            flecha.setContentAreaFilled(false);
            flecha.setBorderPainted(false);
            flecha.setFocusable(false);
            flecha.setBorder(BorderFactory.createEmptyBorder());
            flecha.setPreferredSize(new Dimension(30, 30));
            return flecha;
        }

        @Override
        public void paintCurrentValueBackground(Graphics g, Rectangle limites, boolean tieneFoco) {
            // Sin fondo: lo pinta el propio ComboOscuro
        }

        @Override
        protected ComboPopup createPopup() {
            BasicComboPopup popup = new BasicComboPopup(comboBox);
            popup.setBorder(BorderFactory.createLineBorder(Tema.BORDE, 1));
            popup.getList().setBackground(Tema.SUPERFICIE_ALTA);
            ((JComponent) popup.getList().getParent().getParent()).setBorder(BorderFactory.createEmptyBorder());
            return popup;
        }
    }
}
