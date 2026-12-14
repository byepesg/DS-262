package uci.ui;

import java.awt.Color;
import java.awt.Font;
import java.awt.GradientPaint;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import java.awt.Insets;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JWindow;
import javax.swing.Timer;

/** Pantalla de bienvenida con el logo; se cierra sola y luego abre la aplicacion. */
public class Presentacion extends JWindow {

    public Presentacion(int milisegundos, Runnable alTerminar) {
        JPanel fondo = new JPanel(new GridBagLayout()) {
            @Override
            protected void paintComponent(Graphics g) {
                Graphics2D g2 = (Graphics2D) g.create();
                g2.setPaint(new GradientPaint(0, 0, Estilo.AZUL_OSCURO, getWidth(), getHeight(), Estilo.AZUL_ACENTO));
                g2.fillRect(0, 0, getWidth(), getHeight());
                g2.dispose();
            }
        };
        fondo.setOpaque(false);
        GridBagConstraints c = new GridBagConstraints();
        c.gridx = 0;
        c.gridy = 0;
        c.insets = new Insets(36, 20, 14, 20);
        JLabel logo = new JLabel(new javax.swing.ImageIcon(Logo.imagen(150)));
        fondo.add(logo, c);
        c.gridy = 1;
        c.insets = new Insets(0, 20, 4, 20);
        fondo.add(Estilo.etiqueta(Estilo.HOSPITAL, Font.BOLD, 24, Color.WHITE), c);
        c.gridy = 2;
        fondo.add(Estilo.etiqueta(Estilo.UNIDAD, Font.PLAIN, 16, new Color(0xE3F2FD)), c);
        c.gridy = 3;
        c.insets = new Insets(18, 20, 30, 20);
        fondo.add(Estilo.etiqueta("Asignación prioritaria de camas — cargando...", Font.PLAIN, 13, new Color(0xD6EAFB)), c);
        setContentPane(fondo);
        setSize(560, 420);
        setLocationRelativeTo(null);
        setAlwaysOnTop(true);

        Timer t = new Timer(milisegundos, e -> {
            dispose();
            alTerminar.run();
        });
        t.setRepeats(false);
        t.start();
    }
}
