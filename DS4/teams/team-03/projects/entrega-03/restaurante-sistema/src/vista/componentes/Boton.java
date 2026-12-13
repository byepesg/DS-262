package vista.componentes;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Cursor;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.awt.geom.RoundRectangle2D;
import javax.swing.BorderFactory;
import javax.swing.Icon;
import javax.swing.JButton;
import vista.Tema;

/**
 * Boton redondeado con efecto hover. Las variantes definen sus colores;
 * tambien puede mostrar un contador (por ejemplo, pedidos en cocina).
 */
public class Boton extends JButton {

    public enum Variante { PRIMARIO, EXITO, PELIGRO, SECUNDARIO, FANTASMA, PASTILLA, ICONO_PELIGRO }

    private Variante variante;
    private boolean hover;
    private boolean seleccionado;
    private int radio = 12;
    private String contador;

    public Boton(String texto, Icon icono, Variante variante) {
        super(texto, icono);
        this.variante = variante;
        setFocusPainted(false);
        setContentAreaFilled(false);
        setBorderPainted(false);
        setOpaque(false);
        setRolloverEnabled(true);
        setCursor(Cursor.getPredefinedCursor(Cursor.HAND_CURSOR));
        setFont(Tema.fuente(Font.BOLD, 14));
        setIconTextGap(8);
        setBorder(BorderFactory.createEmptyBorder(10, 18, 10, 18));
        actualizarColorTexto();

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
    }

    public void setVariante(Variante variante) {
        this.variante = variante;
        actualizarColorTexto();
        repaint();
    }

    public void setRadio(int radio) {
        this.radio = radio;
        repaint();
    }

    /** Para botones de navegacion o selectores: marca el boton como activo. */
    public void setSeleccionado(boolean seleccionado) {
        this.seleccionado = seleccionado;
        actualizarColorTexto();
        repaint();
    }

    public boolean isSeleccionado() {
        return seleccionado;
    }

    /** Muestra un numero en una pastilla a la derecha del texto (null o "0" lo oculta). */
    public void setContador(String contador) {
        this.contador = (contador == null || contador.equals("0")) ? null : contador;
        revalidate();
        repaint();
    }

    @Override
    public java.awt.Dimension getPreferredSize() {
        java.awt.Dimension d = super.getPreferredSize();
        if (contador != null) {
            d.width += anchoContador() + 8;
        }
        return d;
    }

    @Override
    public void setEnabled(boolean habilitado) {
        super.setEnabled(habilitado);
        setCursor(Cursor.getPredefinedCursor(habilitado ? Cursor.HAND_CURSOR : Cursor.DEFAULT_CURSOR));
        actualizarColorTexto();
    }

    private void actualizarColorTexto() {
        Color texto;
        if (!isEnabled()) {
            texto = Tema.TEXTO_TENUE;
        } else {
            switch (variante) {
                case PRIMARIO:   texto = new Color(0x1C1203); break;
                case EXITO:
                case PELIGRO:    texto = Color.WHITE; break;
                case ICONO_PELIGRO: texto = Tema.PELIGRO_TEXTO; break;
                case PASTILLA:
                case FANTASMA:   texto = seleccionado ? new Color(0x1C1203) : Tema.TEXTO_SECUNDARIO; break;
                default:         texto = Tema.TEXTO; break;
            }
        }
        setForeground(texto);
        if (getIcon() instanceof Icono) {
            ((Icono) getIcon()).setColor(texto);
        }
    }

    private Color colorFondo() {
        if (!isEnabled()) {
            return (variante == Variante.FANTASMA || variante == Variante.ICONO_PELIGRO) ? null : Tema.SUPERFICIE_ALTA;
        }
        switch (variante) {
            case PRIMARIO:   return hover ? Tema.ACENTO_HOVER : Tema.ACENTO;
            case EXITO:      return hover ? Tema.EXITO_HOVER : Tema.EXITO;
            case PELIGRO:    return hover ? Tema.PELIGRO_HOVER : Tema.PELIGRO;
            case SECUNDARIO: return hover ? Tema.SUPERFICIE_HOVER : Tema.SUPERFICIE_ALTA;
            case PASTILLA:
                if (seleccionado) return hover ? Tema.ACENTO_HOVER : Tema.ACENTO;
                return hover ? Tema.SUPERFICIE_HOVER : Tema.SUPERFICIE_ALTA;
            case ICONO_PELIGRO: return hover ? new Color(0x3B1322) : null;
            case FANTASMA:
                if (seleccionado) return hover ? Tema.ACENTO_HOVER : Tema.ACENTO;
                return hover ? Tema.SUPERFICIE_HOVER : null;
            default:         return Tema.SUPERFICIE_ALTA;
        }
    }

    private int anchoContador() {
        FontMetrics fm = getFontMetrics(Tema.fuente(Font.BOLD, 11));
        return Math.max(20, fm.stringWidth(contador) + 12);
    }

    @Override
    protected void paintComponent(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g2.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        int w = getWidth();
        int h = getHeight();

        Color fondo = colorFondo();
        if (fondo != null) {
            g2.setColor(fondo);
            g2.fill(new RoundRectangle2D.Double(0, 0, w, h, radio, radio));
        }
        if (variante == Variante.SECUNDARIO && isEnabled()) {
            g2.setColor(Tema.BORDE);
            g2.setStroke(new BasicStroke(1f));
            g2.draw(new RoundRectangle2D.Double(0.5, 0.5, w - 1, h - 1, radio, radio));
        }
        g2.dispose();

        if (contador != null) {
            // Deja espacio a la derecha para la pastilla del contador
            Graphics2D gt = (Graphics2D) g.create();
            gt.translate(-(anchoContador() + 8) / 2, 0);
            super.paintComponent(gt);
            gt.dispose();
            pintarContador(g);
        } else {
            super.paintComponent(g);
        }
    }

    private void pintarContador(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g2.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        Font f = Tema.fuente(Font.BOLD, 11);
        g2.setFont(f);
        FontMetrics fm = g2.getFontMetrics();
        int ancho = anchoContador();
        int alto = 20;
        int x = getWidth() - getInsets().right - ancho + 4;
        int y = (getHeight() - alto) / 2;
        boolean activo = seleccionado || variante == Variante.PRIMARIO;
        g2.setColor(activo ? new Color(0x1C1203) : Tema.ACENTO);
        g2.fill(new RoundRectangle2D.Double(x, y, ancho, alto, alto, alto));
        g2.setColor(activo ? Tema.ACENTO : new Color(0x1C1203));
        g2.drawString(contador, x + (ancho - fm.stringWidth(contador)) / 2, y + (alto + fm.getAscent() - fm.getDescent()) / 2);
        g2.dispose();
    }
}
