package unal.ds.textureeditor.view;

import java.awt.Color;
import java.awt.Cursor;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.GraphicsEnvironment;
import java.awt.RenderingHints;
import java.util.Arrays;
import javax.swing.AbstractButton;
import javax.swing.BorderFactory;
import javax.swing.ButtonModel;
import javax.swing.Icon;
import javax.swing.JLabel;
import javax.swing.UIManager;
import javax.swing.UnsupportedLookAndFeelException;

/** Tema oscuro del editor: paleta, tipografía, instalación del Look & Feel y pintado de botones planos. Solo Swing, sin dependencias. */
public final class Theme {
    private Theme() { }

    public static final Color BG = new Color(0x17181B);        // fondo de los lienzos
    public static final Color PANEL = new Color(0x212326);     // barras y paneles
    public static final Color PANEL_DARK = new Color(0x1B1C1F);
    public static final Color SURFACE = new Color(0x2C2F34);   // botones
    public static final Color HOVER = new Color(0x383C42);
    public static final Color PRESSED = new Color(0x23262A);
    public static final Color BORDER = new Color(0x373A40);
    public static final Color TEXT = new Color(0xE8EAED);
    public static final Color DIM = new Color(0x9AA0A8);
    public static final Color ACCENT = new Color(0x3DBE6B);    // verde "Minecraft"
    public static final Color ACCENT_DARK = new Color(0x2C8F50);

    private static String family;

    /** Fuente de la interfaz: Segoe UI / Inter / Helvetica Neue si existen; si no, SansSerif. */
    public static Font font(float size, int style) {
        if (family == null) {
            family = Font.SANS_SERIF;
            try {
                java.util.List<String> have = Arrays.asList(GraphicsEnvironment.getLocalGraphicsEnvironment().getAvailableFontFamilyNames());
                for (String f : new String[]{"Segoe UI", "Inter", "SF Pro Text", "Helvetica Neue", "Ubuntu", "Noto Sans"})
                    if (have.contains(f)) { family = f; break; }
            } catch (RuntimeException ignored) { }
        }
        return new Font(family, style, Math.round(size)).deriveFont(size);
    }

    /** Instala Nimbus con la paleta oscura. Llamar antes de crear cualquier componente. */
    public static void install() {
        UIManager.put("control", PANEL);
        UIManager.put("nimbusBase", new Color(0x2C2F34));
        UIManager.put("nimbusBlueGrey", new Color(0x3A3E44));
        UIManager.put("nimbusLightBackground", new Color(0x2C2F34));
        UIManager.put("nimbusSelectionBackground", ACCENT_DARK);
        UIManager.put("nimbusFocus", ACCENT);
        UIManager.put("nimbusBorder", BORDER);
        UIManager.put("nimbusDisabledText", new Color(0x6B7078));
        UIManager.put("text", TEXT);
        UIManager.put("info", new Color(0x2C2F34));
        UIManager.put("defaultFont", font(13f, Font.PLAIN));
        UIManager.put("ToolTip.background", new Color(0x2C2F34));
        UIManager.put("ToolTip.foreground", TEXT);
        UIManager.put("ToolTip.border", BorderFactory.createLineBorder(BORDER));
        UIManager.put("SplitPane.dividerSize", 6);
        try {
            for (UIManager.LookAndFeelInfo i : UIManager.getInstalledLookAndFeels())
                if ("Nimbus".equals(i.getName())) { UIManager.setLookAndFeel(i.getClassName()); return; }
            UIManager.setLookAndFeel(UIManager.getSystemLookAndFeelClassName());
        } catch (ClassNotFoundException | InstantiationException | IllegalAccessException | UnsupportedLookAndFeelException ignored) { }
    }

    /** Título de sección pequeño en mayúsculas para los paneles. */
    public static JLabel section(String text) {
        JLabel l = new JLabel(text.toUpperCase());
        l.setFont(font(10.5f, Font.BOLD));
        l.setForeground(DIM);
        l.setBorder(BorderFactory.createEmptyBorder(10, 0, 5, 0));
        l.setAlignmentX(0f);
        return l;
    }

    // ---- botones planos ----
    static void initFlat(AbstractButton b) {
        b.setContentAreaFilled(false);
        b.setBorderPainted(false);
        b.setBorder(BorderFactory.createEmptyBorder());
        b.setFocusPainted(false);
        b.setFocusable(false);               // no roba el foco al lienzo: los atajos siguen funcionando
        b.setOpaque(false);
        b.setRolloverEnabled(true);
        b.setCursor(Cursor.getPredefinedCursor(Cursor.HAND_CURSOR));
        b.setFont(font(12.5f, Font.PLAIN));
        b.setForeground(TEXT);
    }

    static Dimension flatSize(AbstractButton b) {
        FontMetrics fm = b.getFontMetrics(b.getFont());
        String t = b.getText();
        Icon ic = b.getIcon();
        int tw = t == null || t.isEmpty() ? 0 : fm.stringWidth(t);
        int iw = ic == null ? 0 : ic.getIconWidth(), ih = ic == null ? 0 : ic.getIconHeight();
        int gap = tw > 0 && iw > 0 ? 6 : 0;
        return new Dimension(iw + gap + tw + 24, Math.max(ih, fm.getHeight()) + 14);
    }

    static void paintFlat(Graphics g0, AbstractButton b, boolean primary) {
        Graphics2D g = (Graphics2D) g0.create();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        ButtonModel m = b.getModel();
        int w = b.getWidth(), h = b.getHeight(), arc = 10;
        boolean on = b.isSelected(), enabled = b.isEnabled();

        Color fill, line = null, text = enabled ? TEXT : DIM;
        if (primary && enabled) {
            fill = m.isPressed() ? ACCENT_DARK : ACCENT;
            text = new Color(0x08140D);
        } else if (on) {
            fill = new Color(ACCENT.getRed(), ACCENT.getGreen(), ACCENT.getBlue(), m.isRollover() ? 70 : 52);
            line = new Color(ACCENT.getRed(), ACCENT.getGreen(), ACCENT.getBlue(), 190);
        } else if (m.isPressed()) fill = PRESSED;
        else if (m.isRollover() && enabled) fill = HOVER;
        else fill = SURFACE;

        g.setColor(fill);
        g.fillRoundRect(0, 0, w - 1, h - 1, arc, arc);
        g.setColor(line != null ? line : (primary ? fill : BORDER));
        g.drawRoundRect(0, 0, w - 1, h - 1, arc, arc);

        Icon ic = b.getIcon();
        String t = b.getText();
        FontMetrics fm = g.getFontMetrics(b.getFont());
        int tw = t == null || t.isEmpty() ? 0 : fm.stringWidth(t);
        int iw = ic == null ? 0 : ic.getIconWidth();
        int gap = tw > 0 && iw > 0 ? 6 : 0;
        int x = (w - (iw + gap + tw)) / 2;
        if (ic != null) {
            ic.paintIcon(b, g, x, (h - ic.getIconHeight()) / 2);
            x += iw + gap;
        }
        if (tw > 0) {
            g.setFont(b.getFont());
            g.setColor(text);
            g.drawString(t, x, (h - fm.getHeight()) / 2 + fm.getAscent());
        }
        g.dispose();
    }
}
