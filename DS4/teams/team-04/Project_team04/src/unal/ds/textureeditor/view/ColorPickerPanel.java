package unal.ds.textureeditor.view;

import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Dimension;
import java.awt.Graphics;
import java.awt.GridLayout;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.util.ArrayList;
import java.util.List;
import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JComponent;
import javax.swing.JFormattedTextField;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JSlider;
import javax.swing.JSpinner;
import javax.swing.JTextField;
import javax.swing.SpinnerNumberModel;
import javax.swing.text.DefaultFormatter;
import unal.ds.textureeditor.EditorState;

/**
 * Panel de color: muestra, R/G/B/A (slider + número editable), campo hexadecimal y los últimos colores usados.
 * Cada vez que el usuario cambia el color aquí se llama a onUserEdit (MainFrame lo usa para volver al Lápiz
 * si estaba activo el Cuentagotas). Si el color era totalmente transparente y se edita R/G/B/hex, el alfa
 * pasa a 255 para que el cambio se vea.
 */
public class ColorPickerPanel extends JPanel {
    private static final String[] NAMES = {"R", "G", "B", "A"};
    private final EditorState state;
    private final Runnable onUserEdit;
    private final JSlider[] sliders = new JSlider[4];
    private final JSpinner[] spinners = new JSpinner[4];
    private final JTextField hex = new JTextField(7);
    private final Swatch swatch = new Swatch();
    private final Swatch[] recent = new Swatch[EditorState.RECENT_MAX];
    private boolean updating;   // evita que sync() dispare otra vez los listeners

    public ColorPickerPanel(EditorState state) { this(state, () -> { }); }

    public ColorPickerPanel(EditorState state, Runnable onUserEdit) {
        this.state = state;
        this.onUserEdit = onUserEdit;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBackground(Theme.PANEL);
        setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(0, 1, 0, 0, Theme.BORDER), BorderFactory.createEmptyBorder(4, 14, 14, 14)));
        setPreferredSize(new Dimension(250, 300));
        add(Theme.section("Color actual"));

        swatch.setPreferredSize(new Dimension(180, 40));
        swatch.setMaximumSize(new Dimension(Integer.MAX_VALUE, 40));
        swatch.setToolTipText("Color actual (el cuadriculado se ve a través de la transparencia).");
        add(swatch);

        for (int i = 0; i < 4; i++) {
            final int ch = i;
            JSlider sl = new JSlider(0, 255, 0);
            JSpinner sp = new JSpinner(new SpinnerNumberModel(0, 0, 255, 1));
            String tip = i < 3 ? "Canal " + NAMES[i] + " del color actual (0-255)."
                               : "Opacidad del color actual (0-255): 255 = opaco, 0 = transparente.";
            sl.setToolTipText(tip);
            sp.setToolTipText(tip);
            // el número se aplica mientras escribes (sin tener que presionar Enter)
            JFormattedTextField tf = ((JSpinner.DefaultEditor) sp.getEditor()).getTextField();
            tf.setColumns(3);
            if (tf.getFormatter() instanceof DefaultFormatter) ((DefaultFormatter) tf.getFormatter()).setCommitsOnValidEdit(true);

            sl.addChangeListener(e -> { if (!updating) applySliders(ch); });
            sp.addChangeListener(e -> {
                if (updating) return;
                int v = (Integer) sp.getValue();
                if (sl.getValue() != v) sl.setValue(v);   // dispara el listener del slider
            });

            JPanel row = new JPanel(new BorderLayout(6, 0));
            row.setOpaque(false);
            JLabel nm = new JLabel(NAMES[i]);
            nm.setForeground(Theme.DIM);
            row.add(nm, BorderLayout.WEST);
            row.add(sl, BorderLayout.CENTER);
            row.add(sp, BorderLayout.EAST);
            row.setMaximumSize(new Dimension(Integer.MAX_VALUE, 30));
            sliders[i] = sl;
            spinners[i] = sp;
            add(row);
        }

        JPanel hexRow = new JPanel(new BorderLayout(6, 0));
        hexRow.setOpaque(false);
        JLabel hexLbl = new JLabel("Hex");
        hexLbl.setForeground(Theme.DIM);
        hexRow.add(hexLbl, BorderLayout.WEST);
        hex.setToolTipText("Color en hexadecimal (#RRGGBB). Enter para aplicar.");
        hex.addActionListener(e -> { if (!applyHex(hex.getText())) sync(); });
        hexRow.add(hex, BorderLayout.CENTER);
        hexRow.setMaximumSize(new Dimension(Integer.MAX_VALUE, 28));
        add(hexRow);

        add(Box.createVerticalStrut(6));
        add(Theme.section("Recientes"));
        JPanel grid = new JPanel(new GridLayout(2, 6, 4, 4));
        grid.setOpaque(false);
        grid.setMaximumSize(new Dimension(Integer.MAX_VALUE, 64));
        for (int i = 0; i < recent.length; i++) {
            Swatch c = new Swatch();
            c.setPreferredSize(new Dimension(24, 24));
            c.addMouseListener(new MouseAdapter() {
                @Override public void mousePressed(MouseEvent e) {
                    if (c.argb == null) return;
                    state.setColor(c.argb);
                    onUserEdit.run();
                }
            });
            recent[i] = c;
            grid.add(c);
        }
        add(grid);
        add(Box.createVerticalGlue());
        for (java.awt.Component c : getComponents()) if (c instanceof JComponent) ((JComponent) c).setAlignmentX(LEFT_ALIGNMENT);

        state.addListener(this::sync);
        sync();
    }

    /** Aplica "#RRGGBB" (o "RRGGBB"). Devuelve false si el texto no es válido. */
    public boolean applyHex(String text) {
        String t = text.trim();
        if (t.startsWith("#")) t = t.substring(1);
        if (!t.matches("[0-9a-fA-F]{6}")) return false;
        state.rgb = Integer.parseInt(t, 16);
        if (state.alpha == 0) state.alpha = 255;
        state.fireChanged();
        onUserEdit.run();
        return true;
    }

    /** Fija un canal (0=R, 1=G, 2=B, 3=A) como si el usuario escribiera el número. */
    public void setChannel(int channel, int value) {
        spinners[channel].setValue(Math.max(0, Math.min(255, value)));
    }

    public String hexText() { return hex.getText(); }

    private void applySliders(int edited) {
        int a = sliders[3].getValue();
        if (edited != 3 && a == 0) a = 255;   // editar el color de algo transparente lo hace visible
        state.rgb = (sliders[0].getValue() << 16) | (sliders[1].getValue() << 8) | sliders[2].getValue();
        state.alpha = a;
        state.fireChanged();
        onUserEdit.run();
    }

    /** Refleja el estado del editor en los controles (el cuentagotas o el diálogo también cambian el color). */
    private void sync() {
        updating = true;
        int[] v = {(state.rgb >> 16) & 0xFF, (state.rgb >> 8) & 0xFF, state.rgb & 0xFF, state.alpha};
        for (int i = 0; i < 4; i++) {
            if (sliders[i].getValue() != v[i]) sliders[i].setValue(v[i]);
            if ((Integer) spinners[i].getValue() != v[i]) spinners[i].setValue(v[i]);
        }
        if (!hex.hasFocus()) hex.setText(String.format("#%06X", state.rgb & 0xFFFFFF));
        swatch.argb = state.colorArgb();
        swatch.repaint();
        List<Integer> list = new ArrayList<>(state.recentColors);
        for (int i = 0; i < recent.length; i++) {
            Integer c = i < list.size() ? list.get(i) : null;
            recent[i].argb = c;
            recent[i].setToolTipText(c == null ? null : String.format("#%06X  alfa %d", c & 0xFFFFFF, c >>> 24));
            recent[i].repaint();
        }
        updating = false;
    }

    /** Cuadrito de color sobre tablero de transparencia. */
    private static final class Swatch extends JComponent {
        Integer argb;
        @Override protected void paintComponent(Graphics g) {
            int w = getWidth(), h = getHeight();
            for (int y = 0; y < h; y += 6)
                for (int x = 0; x < w; x += 6) {
                    g.setColor(((x / 6) + (y / 6)) % 2 == 0 ? new Color(0xCCCCCC) : new Color(0x999999));
                    g.fillRect(x, y, Math.min(6, w - x), Math.min(6, h - y));
                }
            if (argb != null) {
                g.setColor(new Color(argb, true));
                g.fillRect(0, 0, w, h);
            }
            g.setColor(Theme.BORDER);
            g.drawRect(0, 0, w - 1, h - 1);
        }
    }
}
