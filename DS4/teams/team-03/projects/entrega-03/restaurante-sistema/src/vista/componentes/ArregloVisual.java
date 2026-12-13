package vista.componentes;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.event.MouseEvent;
import java.awt.geom.Path2D;
import java.awt.geom.RoundRectangle2D;
import javax.swing.JComponent;
import vista.Tema;

/**
 * Dibuja el arreglo interno de una estructura: una celda por posicion,
 * su indice y flechas que senalan punteros (frente, fin, tope).
 */
public class ArregloVisual extends JComponent {

    private static final int ALTO_CELDA = 38;
    private static final int ANCHO_MAX_CELDA = 54;
    private static final int ESPACIO = 4;
    private static final int ZONA_PUNTERO = 22;

    private String[] celdas = new String[0];
    private String[] detalles = new String[0];
    private int punteroArriba = -1;
    private String nombreArriba = "";
    private Color colorArriba = Tema.ACENTO;
    private int punteroAbajo = -1;
    private String nombreAbajo = "";
    private Color colorAbajo = Tema.EXITO_TEXTO;
    private Color colorOcupada = Tema.ACENTO;

    public ArregloVisual() {
        setOpaque(false);
        setToolTipText("");
    }

    /**
     * @param celdas   texto corto por posicion del arreglo (null = vacia)
     * @param detalles texto completo para el tooltip de cada posicion
     */
    public void setCeldas(String[] celdas, String[] detalles) {
        this.celdas = celdas;
        this.detalles = detalles;
        revalidate();
        repaint();
    }

    public void setPunteroArriba(int indice, String nombre, Color color) {
        this.punteroArriba = indice;
        this.nombreArriba = nombre;
        this.colorArriba = color;
        repaint();
    }

    public void setPunteroAbajo(int indice, String nombre, Color color) {
        this.punteroAbajo = indice;
        this.nombreAbajo = nombre;
        this.colorAbajo = color;
        repaint();
    }

    public void setColorOcupada(Color color) {
        this.colorOcupada = color;
        repaint();
    }

    private int anchoCelda() {
        int n = Math.max(1, celdas.length);
        int disponible = Math.max(1, getWidth() - ESPACIO * (n - 1));
        return Math.max(14, Math.min(ANCHO_MAX_CELDA, disponible / n));
    }

    @Override
    public Dimension getPreferredSize() {
        return new Dimension(200, ZONA_PUNTERO + ALTO_CELDA + 16 + ZONA_PUNTERO);
    }

    @Override
    public String getToolTipText(MouseEvent e) {
        int w = anchoCelda();
        int indice = e.getX() / (w + ESPACIO);
        if (indice < 0 || indice >= celdas.length) {
            return null;
        }
        String contenido = (detalles != null && indice < detalles.length && detalles[indice] != null)
                ? detalles[indice] : "vacía";
        return "Posición [" + indice + "]: " + contenido;
    }

    @Override
    protected void paintComponent(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g2.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);

        int w = anchoCelda();
        int yCelda = ZONA_PUNTERO;
        Font fuenteCelda = Tema.fuente(Font.BOLD, w < 30 ? 9 : 11);
        Font fuenteIndice = Tema.fuenteMono(Font.PLAIN, 10);

        for (int i = 0; i < celdas.length; i++) {
            int x = i * (w + ESPACIO);
            RoundRectangle2D caja = new RoundRectangle2D.Double(x + 0.5, yCelda + 0.5, w - 1, ALTO_CELDA - 1, 8, 8);
            boolean ocupada = celdas[i] != null;

            if (ocupada) {
                g2.setColor(mezclar(colorOcupada, Tema.SUPERFICIE, 0.22f));
                g2.fill(caja);
                g2.setColor(mezclar(colorOcupada, Tema.SUPERFICIE, 0.7f));
            } else {
                g2.setColor(Tema.FONDO);
                g2.fill(caja);
                g2.setColor(Tema.BORDE);
            }
            g2.setStroke(ocupada ? new BasicStroke(1.2f) : new BasicStroke(1f, BasicStroke.CAP_BUTT,
                    BasicStroke.JOIN_ROUND, 1f, new float[]{3f, 3f}, 0f));
            g2.draw(caja);

            if (ocupada && w >= 22) {
                g2.setFont(fuenteCelda);
                g2.setColor(Tema.TEXTO);
                String texto = recortar(celdas[i], g2.getFontMetrics(), w - 6);
                centrar(g2, texto, x, w, yCelda + ALTO_CELDA / 2);
            }

            g2.setFont(fuenteIndice);
            g2.setColor(Tema.TEXTO_TENUE);
            if (w >= 18 || i % 2 == 0) {
                centrar(g2, String.valueOf(i), x, w, yCelda + ALTO_CELDA + 9);
            }
        }

        if (punteroArriba >= 0 && punteroArriba < celdas.length) {
            dibujarPuntero(g2, punteroArriba, w, true, nombreArriba, colorArriba);
        }
        if (punteroAbajo >= 0 && punteroAbajo < celdas.length) {
            dibujarPuntero(g2, punteroAbajo, w, false, nombreAbajo, colorAbajo);
        }
        g2.dispose();
    }

    private void dibujarPuntero(Graphics2D g2, int indice, int w, boolean arriba, String nombre, Color color) {
        int cx = indice * (w + ESPACIO) + w / 2;
        Path2D flecha = new Path2D.Double();
        if (arriba) {
            int punta = ZONA_PUNTERO - 3;
            flecha.moveTo(cx - 4, punta - 5);
            flecha.lineTo(cx + 4, punta - 5);
            flecha.lineTo(cx, punta);
        } else {
            int punta = ZONA_PUNTERO + ALTO_CELDA + 16 + 2;
            flecha.moveTo(cx - 4, punta + 5);
            flecha.lineTo(cx + 4, punta + 5);
            flecha.lineTo(cx, punta);
        }
        flecha.closePath();
        g2.setColor(color);
        g2.fill(flecha);

        g2.setFont(Tema.fuenteMono(Font.BOLD, 10));
        FontMetrics fm = g2.getFontMetrics();
        int x = cx + 7;
        if (x + fm.stringWidth(nombre) > getWidth()) {
            x = cx - 7 - fm.stringWidth(nombre);
        }
        int y = arriba ? ZONA_PUNTERO - 8 : ZONA_PUNTERO + ALTO_CELDA + 16 + 11;
        g2.drawString(nombre, x, y + fm.getAscent() / 2 - 1);
    }

    private static void centrar(Graphics2D g2, String texto, int x, int w, int yCentro) {
        FontMetrics fm = g2.getFontMetrics();
        g2.drawString(texto, x + (w - fm.stringWidth(texto)) / 2, yCentro + (fm.getAscent() - fm.getDescent()) / 2);
    }

    private static String recortar(String texto, FontMetrics fm, int ancho) {
        if (fm.stringWidth(texto) <= ancho) {
            return texto;
        }
        String t = texto;
        while (t.length() > 1 && fm.stringWidth(t + "…") > ancho) {
            t = t.substring(0, t.length() - 1);
        }
        return t + "…";
    }

    private static Color mezclar(Color a, Color b, float proporcionA) {
        float p = Math.max(0f, Math.min(1f, proporcionA));
        return new Color(
                Math.round(a.getRed() * p + b.getRed() * (1 - p)),
                Math.round(a.getGreen() * p + b.getGreen() * (1 - p)),
                Math.round(a.getBlue() * p + b.getBlue() * (1 - p)));
    }
}
