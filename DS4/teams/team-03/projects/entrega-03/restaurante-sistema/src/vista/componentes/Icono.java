package vista.componentes;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Component;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.geom.Arc2D;
import java.awt.geom.Ellipse2D;
import java.awt.geom.Line2D;
import java.awt.geom.Path2D;
import java.awt.geom.RoundRectangle2D;
import javax.swing.Icon;

/**
 * Iconos de linea dibujados con Java2D (sin imagenes ni librerias externas).
 * Todos se disenan sobre una cuadricula de 24x24 y se escalan al tamano pedido.
 */
public class Icono implements Icon {

    public enum Tipo {
        RESTAURANTE, CUBIERTOS, COCINA, PILA, BASURA, CHECK, MAS,
        FACTURA, DESHACER, REINICIAR, MESA, USUARIO, RELOJ, ENVIAR
    }

    private final Tipo tipo;
    private final int tamano;
    private Color color;

    public Icono(Tipo tipo, int tamano, Color color) {
        this.tipo = tipo;
        this.tamano = tamano;
        this.color = color;
    }

    public void setColor(Color color) {
        this.color = color;
    }

    @Override
    public int getIconWidth() {
        return tamano;
    }

    @Override
    public int getIconHeight() {
        return tamano;
    }

    @Override
    public void paintIcon(Component c, Graphics g, int x, int y) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g2.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_PURE);
        g2.translate(x, y);
        double escala = tamano / 24.0;
        g2.scale(escala, escala);
        g2.setColor(color);
        g2.setStroke(new BasicStroke(2f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));

        switch (tipo) {
            case RESTAURANTE: dibujarRestaurante(g2); break;
            case CUBIERTOS:   dibujarCubiertos(g2); break;
            case COCINA:      dibujarCocina(g2); break;
            case PILA:        dibujarPila(g2); break;
            case BASURA:      dibujarBasura(g2); break;
            case CHECK:       dibujarCheck(g2); break;
            case MAS:         dibujarMas(g2); break;
            case FACTURA:     dibujarFactura(g2); break;
            case DESHACER:    dibujarDeshacer(g2); break;
            case REINICIAR:   dibujarReiniciar(g2); break;
            case MESA:        dibujarMesa(g2); break;
            case USUARIO:     dibujarUsuario(g2); break;
            case RELOJ:       dibujarReloj(g2); break;
            case ENVIAR:      dibujarEnviar(g2); break;
            default: break;
        }
        g2.dispose();
    }

    private void dibujarRestaurante(Graphics2D g2) {
        // Campana de servicio (cloche)
        g2.draw(new Arc2D.Double(4, 7, 16, 16, 0, 180, Arc2D.OPEN));
        g2.draw(new Line2D.Double(2.5, 15, 21.5, 15));
        g2.draw(new Line2D.Double(4, 19, 20, 19));
        g2.draw(new Line2D.Double(12, 4.5, 12, 7));
        g2.draw(new Line2D.Double(10.5, 4.5, 13.5, 4.5));
    }

    private void dibujarCubiertos(Graphics2D g2) {
        // Tenedor
        g2.draw(new Line2D.Double(5, 3, 5, 9));
        g2.draw(new Line2D.Double(9, 3, 9, 9));
        g2.draw(new Line2D.Double(7, 3, 7, 21));
        g2.draw(new Arc2D.Double(5, 5, 4, 6, 180, 180, Arc2D.OPEN));
        // Cuchillo
        Path2D cuchillo = new Path2D.Double();
        cuchillo.moveTo(17, 21);
        cuchillo.lineTo(17, 3);
        cuchillo.curveTo(14, 5, 14, 11, 17, 13);
        g2.draw(cuchillo);
    }

    private void dibujarCocina(Graphics2D g2) {
        // Gorro de chef
        Path2D gorro = new Path2D.Double();
        gorro.moveTo(7, 15);
        gorro.curveTo(2, 14, 2.5, 6.5, 8, 7.5);
        gorro.curveTo(9, 3, 15, 3, 16, 7.5);
        gorro.curveTo(21.5, 6.5, 22, 14, 17, 15);
        g2.draw(gorro);
        g2.draw(new RoundRectangle2D.Double(7, 15, 10, 5, 2, 2));
    }

    private void dibujarPila(Graphics2D g2) {
        g2.draw(new Ellipse2D.Double(4, 3, 16, 5));
        g2.draw(new Line2D.Double(4, 5.5, 4, 18.5));
        g2.draw(new Line2D.Double(20, 5.5, 20, 18.5));
        g2.draw(new Arc2D.Double(4, 9.5, 16, 5, 180, 180, Arc2D.OPEN));
        g2.draw(new Arc2D.Double(4, 16, 16, 5, 180, 180, Arc2D.OPEN));
    }

    private void dibujarBasura(Graphics2D g2) {
        g2.draw(new Line2D.Double(4, 6.5, 20, 6.5));
        g2.draw(new Line2D.Double(9.5, 6.5, 9.5, 4));
        g2.draw(new Line2D.Double(9.5, 4, 14.5, 4));
        g2.draw(new Line2D.Double(14.5, 4, 14.5, 6.5));
        Path2D cuerpo = new Path2D.Double();
        cuerpo.moveTo(6, 6.5);
        cuerpo.lineTo(7, 20);
        cuerpo.lineTo(17, 20);
        cuerpo.lineTo(18, 6.5);
        g2.draw(cuerpo);
        g2.draw(new Line2D.Double(10, 10.5, 10, 16));
        g2.draw(new Line2D.Double(14, 10.5, 14, 16));
    }

    private void dibujarCheck(Graphics2D g2) {
        g2.draw(new Ellipse2D.Double(3, 3, 18, 18));
        Path2D check = new Path2D.Double();
        check.moveTo(8, 12.5);
        check.lineTo(11, 15.5);
        check.lineTo(16.5, 9);
        g2.draw(check);
    }

    private void dibujarMas(Graphics2D g2) {
        g2.setStroke(new BasicStroke(2.5f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
        g2.draw(new Line2D.Double(12, 5, 12, 19));
        g2.draw(new Line2D.Double(5, 12, 19, 12));
    }

    private void dibujarFactura(Graphics2D g2) {
        Path2D recibo = new Path2D.Double();
        recibo.moveTo(5, 3);
        recibo.lineTo(19, 3);
        recibo.lineTo(19, 21);
        recibo.lineTo(16.5, 19.5);
        recibo.lineTo(14, 21);
        recibo.lineTo(12, 19.5);
        recibo.lineTo(10, 21);
        recibo.lineTo(7.5, 19.5);
        recibo.lineTo(5, 21);
        recibo.closePath();
        g2.draw(recibo);
        g2.draw(new Line2D.Double(9, 8, 15, 8));
        g2.draw(new Line2D.Double(9, 12, 15, 12));
        g2.draw(new Line2D.Double(9, 16, 12.5, 16));
    }

    private void dibujarDeshacer(Graphics2D g2) {
        g2.draw(new Arc2D.Double(4, 4, 16, 16, 150, -300, Arc2D.OPEN));
        Path2D punta = new Path2D.Double();
        punta.moveTo(4, 4.5);
        punta.lineTo(5.2, 9.5);
        punta.lineTo(10, 8.2);
        g2.draw(punta);
    }

    private void dibujarReiniciar(Graphics2D g2) {
        g2.draw(new Arc2D.Double(4, 4, 16, 16, 30, 140, Arc2D.OPEN));
        g2.draw(new Arc2D.Double(4, 4, 16, 16, 210, 140, Arc2D.OPEN));
        Path2D punta1 = new Path2D.Double();
        punta1.moveTo(19.5, 3.5);
        punta1.lineTo(19, 8.5);
        punta1.lineTo(14.2, 7.6);
        g2.draw(punta1);
        Path2D punta2 = new Path2D.Double();
        punta2.moveTo(4.5, 20.5);
        punta2.lineTo(5, 15.5);
        punta2.lineTo(9.8, 16.4);
        g2.draw(punta2);
    }

    private void dibujarMesa(Graphics2D g2) {
        g2.draw(new Line2D.Double(9.5, 3.5, 7.5, 20.5));
        g2.draw(new Line2D.Double(16.5, 3.5, 14.5, 20.5));
        g2.draw(new Line2D.Double(4, 9, 20.5, 9));
        g2.draw(new Line2D.Double(3.5, 15, 20, 15));
    }

    private void dibujarUsuario(Graphics2D g2) {
        g2.draw(new Ellipse2D.Double(8, 3.5, 8, 8));
        g2.draw(new Arc2D.Double(4.5, 14, 15, 13, 0, 180, Arc2D.OPEN));
    }

    private void dibujarReloj(Graphics2D g2) {
        g2.draw(new Ellipse2D.Double(3, 3, 18, 18));
        g2.draw(new Line2D.Double(12, 7, 12, 12));
        g2.draw(new Line2D.Double(12, 12, 15.5, 14));
    }

    private void dibujarEnviar(Graphics2D g2) {
        Path2D avion = new Path2D.Double();
        avion.moveTo(21, 3);
        avion.lineTo(3, 10.5);
        avion.lineTo(10.5, 13.5);
        avion.lineTo(13.5, 21);
        avion.closePath();
        g2.draw(avion);
        g2.draw(new Line2D.Double(10.5, 13.5, 21, 3));
    }
}
