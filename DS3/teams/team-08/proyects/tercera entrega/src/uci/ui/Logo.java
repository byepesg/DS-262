package uci.ui;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.GradientPaint;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.geom.Path2D;
import java.awt.image.BufferedImage;
import java.util.List;

/**
 * Logo de la aplicacion, dibujado con codigo (sin archivos de imagen): una insignia azul con una
 * cruz blanca de salud y una linea de pulso cardiaco. Diseno propio del proyecto.
 */
public final class Logo {

    private Logo() { }

    /** Dibuja el logo en el cuadrado (x, y, lado, lado). */
    public static void dibujar(Graphics2D g0, int x, int y, int lado) {
        Graphics2D g = (Graphics2D) g0.create();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_PURE);
        g.translate(x, y);
        double s = lado / 100.0;
        g.scale(s, s);

        // insignia: circulo con degradado azul
        g.setPaint(new GradientPaint(0, 0, Estilo.AZUL_OSCURO, 100, 100, Estilo.AZUL_ACENTO));
        g.fillOval(2, 2, 96, 96);
        g.setColor(new Color(255, 255, 255, 70));
        g.setStroke(new BasicStroke(2.5f));
        g.drawOval(7, 7, 86, 86);

        // cruz blanca
        g.setColor(Color.WHITE);
        g.fillRoundRect(40, 20, 20, 60, 8, 8);
        g.fillRoundRect(20, 40, 60, 20, 8, 8);

        // linea de pulso (electrocardiograma) cruzando la cruz
        if (lado >= 40) {
            Path2D pulso = new Path2D.Double();
            pulso.moveTo(14, 52);
            pulso.lineTo(34, 52);
            pulso.lineTo(41, 38);
            pulso.lineTo(50, 68);
            pulso.lineTo(58, 30);
            pulso.lineTo(64, 52);
            pulso.lineTo(86, 52);
            g.setColor(Estilo.AZUL);
            g.setStroke(new BasicStroke(4.2f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
            g.draw(pulso);
        }
        g.dispose();
    }

    /** Imagen cuadrada del logo con fondo transparente. */
    public static BufferedImage imagen(int lado) {
        BufferedImage im = new BufferedImage(lado, lado, BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = im.createGraphics();
        dibujar(g, 0, 0, lado);
        g.dispose();
        return im;
    }

    /** Tamanos para el icono de la ventana y de la barra de tareas. */
    public static List<java.awt.Image> iconosVentana() {
        return List.of(imagen(16), imagen(32), imagen(48), imagen(64), imagen(128), imagen(256));
    }
}
