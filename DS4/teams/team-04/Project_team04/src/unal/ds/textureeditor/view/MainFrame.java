package unal.ds.textureeditor.view;

import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Cursor;
import java.awt.FlowLayout;
import java.awt.GridLayout;
import java.awt.Component;
import java.awt.Insets;
import java.awt.KeyboardFocusManager;
import java.awt.Toolkit;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.awt.event.KeyEvent;
import java.io.File;
import java.io.IOException;
import java.util.EnumMap;
import java.util.Map;
import javax.swing.AbstractAction;
import javax.swing.BorderFactory;
import javax.swing.ButtonGroup;
import javax.swing.JButton;
import javax.swing.JCheckBox;
import javax.swing.JColorChooser;
import javax.swing.JComponent;
import javax.swing.JFileChooser;
import javax.swing.JFrame;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JSplitPane;
import javax.swing.JSpinner;
import javax.swing.JToggleButton;
import javax.swing.KeyStroke;
import javax.swing.SpinnerNumberModel;
import javax.swing.ToolTipManager;
import javax.swing.text.JTextComponent;
import javax.swing.filechooser.FileNameExtensionFilter;
import unal.ds.textureeditor.EditorState;
import unal.ds.textureeditor.io.TextureIO;
import unal.ds.textureeditor.model.Face;

/** Ventana principal: barras de herramientas, lienzo 2D y barra de estado. */
public class MainFrame extends JFrame {
    /** Modos de vista: solo 2D, solo 3D, o las dos lado a lado. */
    public enum ViewMode { V2D, V3D, SPLIT }

    private final EditorState state;
    private final Canvas2DPanel canvas;
    private final JLabel status = new JLabel(" ");
    private final View3DPanel view3d;
    private final JPanel center = new JPanel(new BorderLayout());
    private final Map<ViewMode, JToggleButton> viewButtons = new EnumMap<>(ViewMode.class);
    private ViewMode viewMode = ViewMode.V2D;
    private final JLabel hint = new JLabel(" ");
    private final Map<EditorState.Tool, JToggleButton> toolButtons = new EnumMap<>(EditorState.Tool.class);
    private JSpinner brushSpinner;

    /** Descripción corta de cada herramienta (tooltip + línea de ayuda inferior). */
    private static final Map<EditorState.Tool, String> TOOL_HELP = new EnumMap<>(EditorState.Tool.class);
    /** Tecla de acceso rápido de cada herramienta. */
    private static final Map<Integer, EditorState.Tool> HOTKEYS = new java.util.HashMap<>();
    static {
        TOOL_HELP.put(EditorState.Tool.PAINT, "Lápiz [P]: click o drag para pintar con el color actual. Ajustar grosor: 'Pincel'.");
        TOOL_HELP.put(EditorState.Tool.ERASER, "Borrador [E]: click o drag para dejar los píxeles transparentes.");
        TOOL_HELP.put(EditorState.Tool.BUCKET, "Bote floodfill [B]: rellena la región de color parecido. Usa Tolerancia, Contiguo y Todo el bloque.");
        TOOL_HELP.put(EditorState.Tool.WAND, "Varita [W]: selecciona la región de color parecido. Shift suma, Ctrl resta.");
        TOOL_HELP.put(EditorState.Tool.PICKER, "Gotero [I]: click en un píxel para copiar su color y su alfa (los vacíos se ignoran). Si luego editas el color en el panel, vuelve solo al Lápiz.");
        TOOL_HELP.put(EditorState.Tool.RECT_SELECT, "Selección rectangular RectSelect [R]: arrastra un rectángulo. Shift suma, Ctrl resta. Solo en la vista 2D.");
        TOOL_HELP.put(EditorState.Tool.BRUSH_SELECT, "Selección libre [S]: arrastra y se seleccionan los píxeles por donde pasas (grosor = Pincel). Shift suma, Ctrl resta.");
        HOTKEYS.put(KeyEvent.VK_P, EditorState.Tool.PAINT);
        HOTKEYS.put(KeyEvent.VK_E, EditorState.Tool.ERASER);
        HOTKEYS.put(KeyEvent.VK_B, EditorState.Tool.BUCKET);
        HOTKEYS.put(KeyEvent.VK_W, EditorState.Tool.WAND);
        HOTKEYS.put(KeyEvent.VK_I, EditorState.Tool.PICKER);
        HOTKEYS.put(KeyEvent.VK_R, EditorState.Tool.RECT_SELECT);
        HOTKEYS.put(KeyEvent.VK_S, EditorState.Tool.BRUSH_SELECT);
    }

    public MainFrame(EditorState state) {
        super("Minecraft Block Texture Editor");
        this.state = state;
        setDefaultCloseOperation(EXIT_ON_CLOSE);
        canvas = new Canvas2DPanel(state);
        view3d = new View3DPanel(state);

        // ---- fila 1: archivo, historial, color, vista ----
        JPanel row1 = new JPanel(new FlowLayout(FlowLayout.LEFT, 4, 4));
        row1.add(tip(button("Nuevo bloque...", e -> newBlock()), "Crea un bloque vacío con la resolución que elijas (descarta el actual)."));
        row1.add(tip(button("Importar PNG...", e -> importPng()), "Carga un PNG en cruz (4n x 3n) como bloque nuevo."));
        row1.add(tip(button("Exportar PNG...", e -> exportPng()), "Guarda el bloque como PNG en cruz (4n x 3n)."));
        row1.add(tip(button("Deshacer", e -> state.undo()), "Deshace la última acción (Ctrl+Z)."));
        row1.add(tip(button("Rehacer", e -> state.redo()), "Rehace la acción deshecha (Ctrl+Y o Ctrl+Shift+Z)."));
        row1.add(tip(button("Color...", e -> chooseColor()), "Abre el selector de colores del sistema. También puedes usar el panel de la derecha."));
        row1.add(tip(button("Filtros HSB...", e -> hsbDialog()), "Cambia matiz, saturación y brillo de la selección (o de la cara actual si no hay selección)."));
        row1.add(tip(button("Ajustar", e -> canvas.fit()), "Centra y ajusta el zoom para ver todo el bloque."));
        row1.add(tip(button("-", e -> canvas.zoomBy(1 / 1.25)), "Alejar (también: rueda del mouse)."));
        row1.add(tip(button("+", e -> canvas.zoomBy(1.25)), "Acercar (también: rueda del mouse)."));
        row1.add(tip(button("Deselect", e -> deselect()), "Quita toda la selección (Ctrl+D). Sin selección se puede editar todo."));
        row1.add(tip(button("Ayuda", e -> showHelp()), "Lista de atajos y modificadores (F1)."));

        // ---- fila 2: herramientas y parámetros ----
        JPanel row2 = new JPanel(new FlowLayout(FlowLayout.LEFT, 4, 4));
        ButtonGroup group = new ButtonGroup();
        addTool(row2, group, "Lápiz (P)", EditorState.Tool.PAINT);
        addTool(row2, group, "Borrador (E)", EditorState.Tool.ERASER);
        addTool(row2, group, "Bote (B)", EditorState.Tool.BUCKET);
        addTool(row2, group, "Varita (W)", EditorState.Tool.WAND);
        addTool(row2, group, "Cuentagotas (I)", EditorState.Tool.PICKER);
        addTool(row2, group, "Rect Select (R)", EditorState.Tool.RECT_SELECT);
        addTool(row2, group, "Sel. libre (S)", EditorState.Tool.BRUSH_SELECT);
        toolButtons.get(state.tool).setSelected(true);

        row2.add(new JLabel("  Pincel:"));
        brushSpinner = tip(spinner(state.brushSize, 1, 32, v -> state.brushSize = v),
                "Grosor en píxeles del lápiz, el borrador y la selección libre (teclas + y -).");
        row2.add(brushSpinner);
        row2.add(new JLabel("Tolerancia:"));
        row2.add(tip(spinner(state.tolerance, 0, 100, v -> state.tolerance = v),
                "0 = solo colores idénticos; más alto = incluye colores más parecidos. Afecta bote y varita."));
        JCheckBox contig = new JCheckBox("Contiguo", state.contiguous);
        contig.addActionListener(e -> state.contiguous = contig.isSelected());
        tip(contig, "Marcado: solo regiones conectadas (bote/varita). Desmarcado: todos los píxeles parecidos de la cara.");
        JCheckBox whole = new JCheckBox("Todo el bloque", state.wholeBlock);
        whole.addActionListener(e -> state.wholeBlock = whole.isSelected());
        tip(whole, "Si 'Contiguo' está desmarcado, busca en las 6 caras. También aplica los filtros HSB a todo el bloque.");
        row2.add(contig);
        row2.add(whole);

        // ---- fila 3: vista 2D / 3D ----
        JPanel row3 = new JPanel(new FlowLayout(FlowLayout.LEFT, 4, 4));
        row3.add(new JLabel("Vista:"));
        ButtonGroup views = new ButtonGroup();
        addView(row3, views, "2D", ViewMode.V2D, "Solo el lienzo 2D (las seis caras desplegadas). Tecla V cambia de vista.");
        addView(row3, views, "3D", ViewMode.V3D, "Solo el cubo 3D: click derecho/central o Alt+drag rota, la rueda hace zoom. Tecla V cambia de vista.");
        addView(row3, views, "2D + 3D", ViewMode.SPLIT, "Las dos vistas lado a lado: pintas en una y ves el resultado en la otra. Tecla V cambia de vista.");
        JCheckBox guides = new JCheckBox("Guías 3D", view3d.isGuides());
        guides.addActionListener(e -> view3d.setGuides(guides.isSelected()));
        tip(guides, "Cuadrícula de texels, borde amarillo en la cara activa, nombres de las caras y resaltado del texel bajo el mouse (las aristas del cubo siempre se ven).");
        row3.add(guides);
        row3.add(tip(button("Reiniciar cámara 3D", e -> view3d.resetCamera()), "Vuelve la cámara del cubo a su posición inicial."));

        JPanel top = new JPanel(new GridLayout(3, 1));
        top.add(row1);
        top.add(row2);
        top.add(row3);

        status.setBorder(BorderFactory.createEmptyBorder(3, 8, 3, 8));
        setLayout(new BorderLayout());
        add(top, BorderLayout.NORTH);
        add(center, BorderLayout.CENTER);
        add(new ColorPickerPanel(state, () -> { if (state.tool == EditorState.Tool.PICKER) selectTool(EditorState.Tool.PAINT); }),
                BorderLayout.EAST);
        hint.setBorder(BorderFactory.createEmptyBorder(3, 8, 0, 8));
        hint.setForeground(new Color(0x2A5DB0));
        JPanel south = new JPanel(new GridLayout(2, 1));
        south.add(hint);
        south.add(status);
        add(south, BorderLayout.SOUTH);
        ToolTipManager.sharedInstance().setInitialDelay(300);
        ToolTipManager.sharedInstance().setDismissDelay(12000);

        installShortcuts();
        installToolHotkeys();
        state.addListener(canvas::repaint);
        state.addListener(this::refreshStatus);
        setViewMode(ViewMode.V2D);
        refreshStatus();
        setSize(1150, 720);
        setLocationRelativeTo(null);
    }

    // ---- construcción de controles ----
    private static JButton button(String text, ActionListener l) {
        JButton b = new JButton(text);
        b.setMargin(new Insets(2, 8, 2, 8));
        b.addActionListener(l);
        return b;
    }

    private void addTool(JPanel row, ButtonGroup group, String text, EditorState.Tool t) {
        JToggleButton b = new JToggleButton(text);
        b.setMargin(new Insets(2, 8, 2, 8));
        b.addActionListener(e -> setTool(t));
        tip(b, TOOL_HELP.get(t));
        group.add(b);
        row.add(b);
        toolButtons.put(t, b);
    }

    private static <T extends JComponent> T tip(T c, String text) {
        c.setToolTipText(text);
        return c;
    }

    private void addView(JPanel row, ButtonGroup group, String text, ViewMode m, String help) {
        JToggleButton b = new JToggleButton(text);
        b.setMargin(new Insets(2, 8, 2, 8));
        b.addActionListener(e -> setViewMode(m));
        tip(b, help);
        group.add(b);
        row.add(b);
        viewButtons.put(m, b);
    }

    /** Cambia entre la vista 2D, la 3D o ambas lado a lado. */
    public void setViewMode(ViewMode m) {
        viewMode = m;
        center.removeAll();
        switch (m) {
            case V2D: center.add(canvas, BorderLayout.CENTER); break;
            case V3D: center.add(view3d, BorderLayout.CENTER); break;
            default: {
                JSplitPane sp = new JSplitPane(JSplitPane.HORIZONTAL_SPLIT, canvas, view3d);
                sp.setResizeWeight(0.5);
                sp.setContinuousLayout(true);
                center.add(sp, BorderLayout.CENTER);
                javax.swing.SwingUtilities.invokeLater(() -> sp.setDividerLocation(0.5));
            }
        }
        viewButtons.get(m).setSelected(true);
        center.revalidate();
        center.repaint();
        if (m != ViewMode.V3D) javax.swing.SwingUtilities.invokeLater(canvas::fit);
    }

    private void cycleView() {
        ViewMode[] all = ViewMode.values();
        setViewMode(all[(viewMode.ordinal() + 1) % all.length]);
    }

    private interface IntSetter { void set(int v); }

    private static JSpinner spinner(int value, int min, int max, IntSetter setter) {
        JSpinner sp = new JSpinner(new SpinnerNumberModel(value, min, max, 1));
        sp.addChangeListener(e -> setter.set((Integer) sp.getValue()));
        return sp;
    }

    private void installShortcuts() {
        int mask = Toolkit.getDefaultToolkit().getMenuShortcutKeyMaskEx();
        JComponent root = getRootPane();
        root.getInputMap(JComponent.WHEN_IN_FOCUSED_WINDOW).put(KeyStroke.getKeyStroke(KeyEvent.VK_Z, mask), "undo");
        root.getInputMap(JComponent.WHEN_IN_FOCUSED_WINDOW).put(KeyStroke.getKeyStroke(KeyEvent.VK_Y, mask), "redo");
        root.getInputMap(JComponent.WHEN_IN_FOCUSED_WINDOW)
                .put(KeyStroke.getKeyStroke(KeyEvent.VK_Z, mask | KeyEvent.SHIFT_DOWN_MASK), "redo");
        root.getInputMap(JComponent.WHEN_IN_FOCUSED_WINDOW).put(KeyStroke.getKeyStroke(KeyEvent.VK_D, mask), "deselect");
        root.getActionMap().put("deselect", new AbstractAction() {
            @Override public void actionPerformed(ActionEvent e) { deselect(); }
        });
        root.getActionMap().put("undo", new AbstractAction() {
            @Override public void actionPerformed(ActionEvent e) { state.undo(); }
        });
        root.getActionMap().put("redo", new AbstractAction() {
            @Override public void actionPerformed(ActionEvent e) { state.redo(); }
        });
    }

    /** Teclas P/E/B/W/I/R/S cambian de herramienta; + y - cambian el pincel. No actúan mientras escribes en un campo. */
    private void installToolHotkeys() {
        KeyboardFocusManager.getCurrentKeyboardFocusManager().addKeyEventDispatcher(ev -> {
            if (ev.getID() != KeyEvent.KEY_PRESSED || ev.getModifiersEx() != 0) return false;
            KeyboardFocusManager fm = KeyboardFocusManager.getCurrentKeyboardFocusManager();
            if (fm.getActiveWindow() != this) return false;
            Component owner = fm.getFocusOwner();
            if (owner instanceof JTextComponent) return false;
            int k = ev.getKeyCode();
            EditorState.Tool t = HOTKEYS.get(k);
            if (t != null) { toolButtons.get(t).setSelected(true); setTool(t); return true; }
            if (k == KeyEvent.VK_V) { cycleView(); return true; }
            if (k == KeyEvent.VK_F1) { showHelp(); return true; }
            if (k == KeyEvent.VK_PLUS || k == KeyEvent.VK_ADD || k == KeyEvent.VK_EQUALS) {
                brushSpinner.setValue(Math.min(32, state.brushSize + 1)); return true;
            }
            if (k == KeyEvent.VK_MINUS || k == KeyEvent.VK_SUBTRACT) {
                brushSpinner.setValue(Math.max(1, state.brushSize - 1)); return true;
            }
            return false;
        });
    }

    private void selectTool(EditorState.Tool t) {
        toolButtons.get(t).setSelected(true);
        setTool(t);
    }

    private void deselect() {
        state.selection.clear();
        state.fireChanged();
    }

    private void showHelp() {
        String msg = "HOTKEYS:\n\n HERRAMIENTAS\n"
                + "  [P] Lápiz; [E] Borrador; [B] Relleno; [W] Varita mágica; [I] Cuentagotas\n"
                + "  [R] Selección rectangular; [S] Selección libre\n\n"
                + "SELECCIÓN\n"
                + "  [Shift] Añadir a la selección; [Ctrl] Restar de la selección.\n"
                + "  Sin modificadores: reemplazar selección.\n"
                + "  La edición se limita al área seleccionada. [Ctrl+D] Deseleccionar.\n\n"
                + "VISTAS\n"
                + "  [V] Alternar entre vista 2D, 3D y combinada.\n"
                + "  En vista 3D: [Click derecho], [Click central] o [Alt]+[Drag] para rotar.\n"
                + "  [Rueda] Ajustar zoom.\n"
                + "  Las herramientas están disponibles en ambas vistas, excepto la selección rectangular.\n\n"
                + "OTROS HOTKEYS\n"
                + "  [Ctrl+Z] Deshacer; [Ctrl+Y] Rehacer.\n"
                + "  [+] Aumentar tamano de pincel; [-] Disminuir tamano de pincel.\n"
                + "  [Rueda] Ajustar zoom; [Click central] o [Alt]+[Drag] Desplazar lienzo.\n"
                + "  Sitúe el cursor sobre un botón para consultar su descripción.";
        JOptionPane.showMessageDialog(this, msg, "Ayuda", JOptionPane.INFORMATION_MESSAGE);
    }

    // ---- acciones ----
    private void setTool(EditorState.Tool t) {
        state.tool = t;
        boolean cross = t == EditorState.Tool.RECT_SELECT || t == EditorState.Tool.BRUSH_SELECT
                || t == EditorState.Tool.WAND || t == EditorState.Tool.PICKER;
        canvas.setCursor(Cursor.getPredefinedCursor(cross ? Cursor.CROSSHAIR_CURSOR : Cursor.DEFAULT_CURSOR));
        refreshStatus();
    }

    private void refreshStatus() {
        String h = TOOL_HELP.get(state.tool);
        if (state.selection.hasAny() && state.tool != EditorState.Tool.RECT_SELECT
                && state.tool != EditorState.Tool.BRUSH_SELECT && state.tool != EditorState.Tool.WAND)
            h += "   [Editando SOLO dentro de la selección]";
        hint.setText(h);
        status.setText(Face.NAMES[state.currentFace] + "   |   " + state.block.n + " x " + state.block.n
                + " px per face   |   color #" + String.format("%06X", state.rgb & 0xFFFFFF)
                + " a=" + state.alpha
                + "   |   " + state.tool + "   |   selected: " + state.selection.count()
                + "   |   undo: " + state.history.undoSize() + " redo: " + state.history.redoSize());
    }

    private void newBlock() {
        JSpinner sp = new JSpinner(new SpinnerNumberModel(state.block.n, 1, 512, 1));
        JPanel p = new JPanel(new FlowLayout(FlowLayout.LEFT, 6, 4));
        p.add(new JLabel("Resolución (N x N):"));
        p.add(sp);
        for (int r : new int[]{8, 16, 32, 64}) {
            JButton b = new JButton(String.valueOf(r));
            b.addActionListener(e -> sp.setValue(r));
            p.add(b);
        }
        if (JOptionPane.showConfirmDialog(this, p, "Nuevo bloque", JOptionPane.OK_CANCEL_OPTION,
                JOptionPane.PLAIN_MESSAGE) != JOptionPane.OK_OPTION) return;
        state.newBlock((Integer) sp.getValue());
        canvas.fit();
    }

    private void chooseColor() {
        Color c = JColorChooser.showDialog(this, "Color", new Color(state.rgb));
        if (c != null) {
            state.rgb = c.getRGB() & 0xFFFFFF;
            if (state.alpha == 0) state.alpha = 255;
            if (state.tool == EditorState.Tool.PICKER) selectTool(EditorState.Tool.PAINT);
            state.fireChanged();
        }
    }

    private void hsbDialog() {
        JSpinner hue = new JSpinner(new SpinnerNumberModel(0, -180, 180, 5));
        JSpinner sat = new JSpinner(new SpinnerNumberModel(0, -100, 100, 5));
        JSpinner bri = new JSpinner(new SpinnerNumberModel(0, -100, 100, 5));
        JPanel p = new JPanel(new GridLayout(0, 2, 6, 6));
        p.add(new JLabel("Matiz (grados):"));      p.add(hue);
        p.add(new JLabel("Saturación (%):"));      p.add(sat);
        p.add(new JLabel("Brillo (%):"));          p.add(bri);
        p.add(new JLabel("Se aplica a la selección o, si no hay, a la cara actual (o todo el bloque si está marcado)."));
        if (JOptionPane.showConfirmDialog(this, p, "Filtros HSB", JOptionPane.OK_CANCEL_OPTION,
                JOptionPane.PLAIN_MESSAGE) != JOptionPane.OK_OPTION) return;
        state.applyHsb(((Integer) hue.getValue()).floatValue(),
                ((Integer) sat.getValue()) / 100f, ((Integer) bri.getValue()) / 100f);
    }

    private void exportPng() {
        JFileChooser fc = new JFileChooser();
        fc.setFileFilter(new FileNameExtensionFilter("PNG", "png"));
        if (fc.showSaveDialog(this) != JFileChooser.APPROVE_OPTION) return;
        File f = fc.getSelectedFile();
        if (!f.getName().toLowerCase().endsWith(".png")) f = new File(f.getPath() + ".png");
        try {
            TextureIO.exportNet(state.block, f);
            status.setText("Exportado: " + f.getName());
        } catch (IOException ex) {
            JOptionPane.showMessageDialog(this, ex.getMessage(), "Error al exportar", JOptionPane.ERROR_MESSAGE);
        }
    }

    private void importPng() {
        JFileChooser fc = new JFileChooser();
        fc.setFileFilter(new FileNameExtensionFilter("PNG", "png"));
        if (fc.showOpenDialog(this) != JFileChooser.APPROVE_OPTION) return;
        try {
            state.setBlock(TextureIO.importNet(fc.getSelectedFile()));
            canvas.fit();
        } catch (IOException ex) {
            JOptionPane.showMessageDialog(this, ex.getMessage(), "Error al importar", JOptionPane.ERROR_MESSAGE);
        }
    }
}
