package unal.ds.textureeditor.view;

import java.awt.BasicStroke;
import java.awt.Component;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.geom.Arc2D;
import java.awt.geom.Ellipse2D;
import java.awt.geom.Path2D;
import java.awt.geom.RoundRectangle2D;
import javax.swing.AbstractButton;
import javax.swing.Icon;
import unal.ds.textureeditor.EditorState;

/** Íconos de las herramientas dibujados con Java2D sobre una cuadrícula de 24x24 (escalan a cualquier tamaño). */
final class ToolIcons {
    private ToolIcons() { }

    static Icon of(EditorState.Tool tool, int size) {
        return new Icon() {
            @Override public int getIconWidth() { return size; }
            @Override public int getIconHeight() { return size; }
            @Override public void paintIcon(Component c, Graphics g0, int x, int y) {
                Graphics2D g = (Graphics2D) g0.create();
                g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
                g.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_PURE);
                g.translate(x, y);
                g.scale(size / 24.0, size / 24.0);
                boolean on = c instanceof AbstractButton && ((AbstractButton) c).isSelected();
                g.setColor(on ? Theme.ACCENT : Theme.TEXT);
                g.setStroke(new BasicStroke(1.7f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
                draw(g, tool);
                g.dispose();
            }
        };
    }

    private static void draw(Graphics2D g, EditorState.Tool tool) {
        switch (tool) {
            case PAINT: {                                   // lápiz
                java.awt.geom.AffineTransform t = g.getTransform();
                g.translate(12, 12);
                g.rotate(Math.toRadians(45));
                g.draw(new RoundRectangle2D.Double(-2.7, -10, 5.4, 14, 1.6, 1.6));
                Path2D tip = new Path2D.Double();
                tip.moveTo(-2.7, 4); tip.lineTo(0, 9.5); tip.lineTo(2.7, 4); tip.closePath();
                g.fill(tip);
                g.drawLine(-3, -6, 3, -6);
                g.setTransform(t);
                break;
            }
            case ERASER: {                                  // borrador
                java.awt.geom.AffineTransform t = g.getTransform();
                g.translate(12, 11);
                g.rotate(Math.toRadians(-45));
                g.draw(new RoundRectangle2D.Double(-4.5, -6, 9, 12, 2, 2));
                g.drawLine(-4, 1, 4, 1);
                g.setTransform(t);
                g.drawLine(4, 20, 20, 20);
                break;
            }
            case BUCKET: {                                  // bote de pintura
                java.awt.geom.AffineTransform t = g.getTransform();
                g.translate(11, 13);
                g.rotate(Math.toRadians(-18));
                Path2D body = new Path2D.Double();
                body.moveTo(-6.5, -3); body.lineTo(6.5, -3); body.lineTo(4.5, 7); body.lineTo(-4.5, 7); body.closePath();
                g.draw(body);
                g.draw(new Arc2D.Double(-6.5, -10, 13, 11, 0, 180, Arc2D.OPEN));
                g.setTransform(t);
                g.fill(new Ellipse2D.Double(18, 14.5, 3.6, 3.6));
                g.fill(new Ellipse2D.Double(18.8, 12.3, 2, 3));
                break;
            }
            case WAND: {                                    // varita mágica
                g.setStroke(new BasicStroke(2.4f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
                g.drawLine(5, 19, 14, 10);
                g.setStroke(new BasicStroke(1.5f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
                g.drawLine(17, 3, 17, 10); g.drawLine(14, 6, 20, 6);
                g.drawLine(15, 4, 19, 8); g.drawLine(19, 4, 15, 8);
                g.drawLine(6, 5, 6, 8); g.drawLine(4, 6, 8, 6);
                break;
            }
            case PICKER: {                                  // cuentagotas
                java.awt.geom.AffineTransform t = g.getTransform();
                g.translate(12, 12);
                g.rotate(Math.toRadians(45));
                g.draw(new RoundRectangle2D.Double(-2.2, -2, 4.4, 9, 1.4, 1.4));
                g.drawLine(0, 7, 0, 10);
                g.draw(new RoundRectangle2D.Double(-3.8, -5, 7.6, 3, 1.4, 1.4));
                g.draw(new Ellipse2D.Double(-2, -9.5, 4, 4.5));
                g.setTransform(t);
                break;
            }
            case RECT_SELECT: {                             // selección rectangular
                g.setStroke(new BasicStroke(1.8f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER, 10f, new float[]{3f, 2.6f}, 0f));
                g.draw(new RoundRectangle2D.Double(4.5, 5.5, 15, 13, 1, 1));
                break;
            }
            case BRUSH_SELECT: {                            // selección a mano alzada (lazo)
                g.setStroke(new BasicStroke(1.8f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_ROUND, 10f, new float[]{3f, 2.6f}, 0f));
                Path2D p = new Path2D.Double();
                p.moveTo(7, 15); p.curveTo(2, 11, 6, 4.5, 12, 5); p.curveTo(19, 5.5, 21.5, 11, 17, 14.5);
                p.curveTo(14, 17, 10, 18.5, 7, 15);
                g.draw(p);
                g.setStroke(new BasicStroke(1.7f, BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
                g.drawLine(7, 15, 5, 20);
                break;
            }
            default: break;
        }
    }
}
