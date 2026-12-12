package unal.ds.textureeditor.view;

import java.awt.Color;
import java.awt.Font;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.awt.event.MouseWheelEvent;
import java.awt.image.BufferedImage;
import java.awt.image.DataBufferInt;
import java.util.EnumMap;
import javax.swing.JComponent;
import javax.swing.SwingUtilities;
import unal.ds.textureeditor.EditorState;
import unal.ds.textureeditor.model.BlockModel;
import unal.ds.textureeditor.model.Face;
import unal.ds.textureeditor.model.Selection;
import unal.ds.textureeditor.tools.Tool;
import unal.ds.textureeditor.tools.ToolRegistry;

/**
 * Vista 3D del bloque: un cubo que se rota con el mouse y se pinta con las mismas herramientas que la vista 2D.
 * <p>
 * Render por trazado de rayos (ray casting) en software: para cada píxel de pantalla se lanza un rayo, se intersecta
 * con el cubo [-1,1]^3 (método de las losas, O(1)) y se obtiene la cara y el texel golpeado con las tablas de Face.
 * El mismo cálculo sirve para dibujar y para saber sobre qué texel está el mouse (pick), así que dibujo y edición
 * nunca se desincronizan. Costo por cuadro: O(W*H) sin depender de la resolución n de la textura.
 * <p>
 * Cámara orbital: botón derecho, botón central o Alt+arrastrar rotan; la rueda hace zoom.
 */
public class View3DPanel extends JComponent {
    private static final double FOV = Math.toRadians(40);
    private static final double MAX_PITCH = Math.toRadians(89);
    private static final double MIN_DIST = 2.2, MAX_DIST = 15;
    private static final int BACKGROUND = 0x3C3F41;
    private static final double DEF_YAW = Math.toRadians(30), DEF_PITCH = Math.toRadians(25), DEF_DIST = 5.0;

    private final EditorState state;
    private final EnumMap<EditorState.Tool, Tool> tools = ToolRegistry.create();
    private Tool activeTool;
    private boolean rotating, rectNotice;
    private int lastMx, lastMy;

    private double yaw = DEF_YAW, pitch = DEF_PITCH, dist = DEF_DIST;

    // imagen del cuadro y su caché
    private BufferedImage frame;
    private int[] frameData;
    private boolean dirty = true;

    // base de la cámara (se recalcula en setupCamera)
    private double ox, oy, oz, fx, fy, fz, rx, ry, rz, ux, uy, uz;
    // resultado del último trace()
    private int hitFace, hitX, hitY;

    public View3DPanel(EditorState state) {
        this.state = state;
        setPreferredSize(new java.awt.Dimension(640, 520));
        state.addListener(() -> { dirty = true; repaint(); });

        MouseAdapter ma = new MouseAdapter() {
            @Override public void mousePressed(MouseEvent e) {
                requestFocusInWindow();
                lastMx = e.getX();
                lastMy = e.getY();
                rectNotice = false;
                rotating = SwingUtilities.isRightMouseButton(e) || SwingUtilities.isMiddleMouseButton(e) || e.isAltDown();
                if (rotating || !SwingUtilities.isLeftMouseButton(e)) return;
                if (state.tool == EditorState.Tool.RECT_SELECT) { rectNotice = true; repaint(); return; }
                pressTool(e);
            }

            @Override public void mouseDragged(MouseEvent e) {
                if (rotating) {
                    yaw -= (e.getX() - lastMx) * 0.01;
                    pitch = Math.max(-MAX_PITCH, Math.min(MAX_PITCH, pitch + (e.getY() - lastMy) * 0.01));
                    lastMx = e.getX();
                    lastMy = e.getY();
                    dirty = true;
                    repaint();
                } else {
                    dragTool(e);
                }
            }

            @Override public void mouseReleased(MouseEvent e) {
                if (activeTool != null) {
                    activeTool.release(state);
                    activeTool = null;
                    state.fireChanged();
                }
                rotating = false;
                if (rectNotice) { rectNotice = false; repaint(); }
            }

            @Override public void mouseWheelMoved(MouseWheelEvent e) {
                dist = Math.max(MIN_DIST, Math.min(MAX_DIST, dist * Math.pow(1.1, e.getPreciseWheelRotation())));
                dirty = true;
                repaint();
            }
        };
        addMouseListener(ma);
        addMouseMotionListener(ma);
        addMouseWheelListener(ma);
    }

    // ---- cámara ----
    public void resetCamera() {
        yaw = DEF_YAW; pitch = DEF_PITCH; dist = DEF_DIST;
        dirty = true;
        repaint();
    }

    /** Fija la cámara (grados). Útil para pruebas y para atajos de vista. */
    public void setCamera(double yawDeg, double pitchDeg, double distance) {
        yaw = Math.toRadians(yawDeg);
        pitch = Math.max(-MAX_PITCH, Math.min(MAX_PITCH, Math.toRadians(pitchDeg)));
        dist = Math.max(MIN_DIST, Math.min(MAX_DIST, distance));
        dirty = true;
        repaint();
    }

    public double yawDeg() { return Math.toDegrees(yaw); }
    public double pitchDeg() { return Math.toDegrees(pitch); }
    public double distance() { return dist; }

    private void setupCamera() {
        double cp = Math.cos(pitch), sp = Math.sin(pitch), cy = Math.cos(yaw), sy = Math.sin(yaw);
        ox = dist * cp * sy; oy = dist * sp; oz = dist * cp * cy;
        fx = -ox / dist; fy = -oy / dist; fz = -oz / dist;           // hacia el origen
        double len = Math.sqrt(fz * fz + fx * fx);                    // = cos(pitch) > 0
        rx = -fz / len; ry = 0; rz = fx / len;                        // derecha = f x arriba(0,1,0)
        ux = ry * fz - rz * fy; uy = rz * fx - rx * fz; uz = rx * fy - ry * fx;   // arriba = r x f
    }

    // ---- ray casting ----
    /** Lanza el rayo del píxel (px,py) de una vista w x h. Si golpea el cubo deja cara y texel en hitFace/hitX/hitY. */
    private boolean trace(int px, int py, int w, int h) {
        double tanH = Math.tan(FOV / 2), m = Math.min(w, h);   // el campo de visión abarca la dimensión menor: el cubo nunca se corta
        double sx = (2 * (px + 0.5) - w) / m * tanH, sy = (h - 2 * (py + 0.5)) / m * tanH;
        double dx = fx + sx * rx + sy * ux, dy = fy + sx * ry + sy * uy, dz = fz + sx * rz + sy * uz;

        double tmin = Double.NEGATIVE_INFINITY, tmax = Double.POSITIVE_INFINITY;
        int axis = -1;
        boolean positive = false;                                     // la normal de la cara golpeada apunta a +eje
        for (int a = 0; a < 3; a++) {
            double o = a == 0 ? ox : a == 1 ? oy : oz;
            double d = a == 0 ? dx : a == 1 ? dy : dz;
            if (Math.abs(d) < 1e-12) {
                if (Math.abs(o) > 1) return false;                    // rayo paralelo a las losas y fuera de ellas
                continue;
            }
            double t1 = (-1 - o) / d, t2 = (1 - o) / d;
            double tn = Math.min(t1, t2), tf = Math.max(t1, t2);
            if (tn > tmin) { tmin = tn; axis = a; positive = d < 0; }
            if (tf < tmax) tmax = tf;
        }
        if (axis < 0 || tmin > tmax || tmax < 0) return false;

        int face = axis == 0 ? (positive ? Face.RIGHT : Face.LEFT)
                 : axis == 1 ? (positive ? Face.TOP : Face.BOTTOM)
                             : (positive ? Face.FRONT : Face.BACK);
        // punto de impacto en coordenadas de cubo [0,1]^3
        double c0 = (ox + tmin * dx + 1) / 2, c1 = (oy + tmin * dy + 1) / 2, c2 = (oz + tmin * dz + 1) / 2;
        int[] org = Face.ORIG[face], ud = Face.UDIR[face], vd = Face.VDIR[face];
        double u = (c0 - org[0]) * ud[0] + (c1 - org[1]) * ud[1] + (c2 - org[2]) * ud[2];
        double v = (c0 - org[0]) * vd[0] + (c1 - org[1]) * vd[1] + (c2 - org[2]) * vd[2];
        int n = state.block.n;
        hitFace = face;
        hitX = Math.max(0, Math.min(n - 1, (int) Math.floor(u * n)));
        hitY = Math.max(0, Math.min(n - 1, (int) Math.floor(v * n)));
        return true;
    }

    /** Cara y texel {cara, x, y} bajo el píxel (mx,my) de la vista, o null si no hay cubo allí. */
    public int[] pick(int mx, int my) {
        if (getWidth() <= 0 || getHeight() <= 0) return null;
        setupCamera();
        return trace(mx, my, getWidth(), getHeight()) ? new int[]{hitFace, hitX, hitY} : null;
    }

    // ---- herramientas ----
    private void pressTool(MouseEvent e) {
        int[] h = pick(e.getX(), e.getY());
        Tool t = tools.get(state.tool);
        if (h == null || t == null) return;
        state.currentFace = h[0];
        activeTool = t;
        t.press(state, h[0], h[1], h[2], e.isShiftDown(), Inputs.subtractKey(e));
        state.fireChanged();
    }

    private void dragTool(MouseEvent e) {
        if (activeTool == null) return;
        int[] h = pick(e.getX(), e.getY());
        if (h == null) return;
        state.currentFace = h[0];
        activeTool.drag(state, h[0], h[1], h[2]);
        state.fireChanged();
    }

    // ---- dibujo ----
    private void render(int w, int h) {
        if (frame == null || frame.getWidth() != w || frame.getHeight() != h) {
            frame = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
            frameData = ((DataBufferInt) frame.getRaster().getDataBuffer()).getData();
        }
        setupCamera();
        BlockModel b = state.block;
        Selection sel = state.selection;
        boolean anySel = sel.hasAny();
        for (int py = 0; py < h; py++) {
            for (int px = 0; px < w; px++) {
                int rgb = BACKGROUND;
                if (trace(px, py, w, h)) {
                    int argb = b.get(hitFace, hitX, hitY);
                    double shade = Face.SHADE[hitFace];
                    int a = argb >>> 24;
                    int bg = (((px >> 3) + (py >> 3)) & 1) == 0 ? 0xCC : 0x99;   // tablero de transparencia
                    double r = ((argb >> 16) & 0xFF) * shade, g = ((argb >> 8) & 0xFF) * shade, bl = (argb & 0xFF) * shade;
                    r = (r * a + bg * (255 - a)) / 255.0;
                    g = (g * a + bg * (255 - a)) / 255.0;
                    bl = (bl * a + bg * (255 - a)) / 255.0;
                    if (anySel && sel.isSelected(b.index(hitFace, hitX, hitY))) {
                        r = r * 0.65 + 60 * 0.35;
                        g = g * 0.65 + 120 * 0.35;
                        bl = bl * 0.65 + 255 * 0.35;
                    }
                    rgb = ((int) r << 16) | ((int) g << 8) | (int) bl;
                }
                frameData[py * w + px] = rgb;
            }
        }
        dirty = false;
    }

    @Override protected void paintComponent(Graphics gr) {
        int w = getWidth(), h = getHeight();
        if (w <= 0 || h <= 0) return;
        if (dirty || frame == null || frame.getWidth() != w || frame.getHeight() != h) render(w, h);
        Graphics2D g = (Graphics2D) gr.create();
        g.drawImage(frame, 0, 0, null);
        g.setFont(new Font(Font.SANS_SERIF, Font.PLAIN, 11));
        g.setColor(new Color(255, 255, 255, 140));
        g.drawString("Vista 3D   |   Clic derecho/central o Alt+arrastrar: rotar   Rueda: zoom", 10, h - 10);
        if (rectNotice || state.tool == EditorState.Tool.RECT_SELECT) {
            g.setColor(new Color(255, 211, 61));
            g.drawString("La selección rectangular solo funciona en la vista 2D (usa la varita o la selección libre).", 10, 20);
        }
        g.dispose();
    }
}
