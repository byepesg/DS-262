package unal.ds.textureeditor;

import java.awt.Color;
import java.awt.Graphics2D;
import java.awt.event.InputEvent;
import java.awt.event.MouseEvent;
import java.awt.image.BufferedImage;
import javax.swing.SwingUtilities;
import unal.ds.textureeditor.view.Canvas2DPanel;
import unal.ds.textureeditor.view.ColorPickerPanel;
import unal.ds.textureeditor.view.MainFrame;

/** Prueba de humo de la interfaz (necesita pantalla; no usar con -Djava.awt.headless=true). */
public class GuiSmokeTest {
    private static int pass, fail;
    private static void check(String n, boolean ok) { if (ok) pass++; else fail++; System.out.println((ok ? "  OK    " : "  FALLA ") + n); }

    private static void mouse(Canvas2DPanel c, int id, int x, int y, int mods) {
        int btn = MouseEvent.BUTTON1;
        int ex = mods | (id == MouseEvent.MOUSE_RELEASED ? 0 : InputEvent.BUTTON1_DOWN_MASK);
        c.dispatchEvent(new MouseEvent(c, id, System.currentTimeMillis(), ex, x, y, 1, false, btn));
    }

    public static void main(String[] args) throws Exception {
        SwingUtilities.invokeAndWait(() -> {
            unal.ds.textureeditor.view.Theme.install();   // se prueba con el tema real de la aplicación
            EditorState s = new EditorState();
            MainFrame frame = new MainFrame(s);
            frame.setVisible(true);
            check("MainFrame se construye y se muestra", frame.isVisible());
            boolean views = true;
            try {
                for (MainFrame.ViewMode m : new MainFrame.ViewMode[]{MainFrame.ViewMode.V3D, MainFrame.ViewMode.SPLIT,
                        MainFrame.ViewMode.V2D, MainFrame.ViewMode.SPLIT, MainFrame.ViewMode.V3D}) {
                    frame.setViewMode(m);
                    frame.validate();
                }
            } catch (RuntimeException ex) { views = false; ex.printStackTrace(); }
            check("se puede cambiar entre vista 2D, 3D y 2D + 3D sin errores", views);
            frame.dispose();

            Canvas2DPanel c = new Canvas2DPanel(s);
            c.setFont(new java.awt.Font("SansSerif", java.awt.Font.PLAIN, 12));   // fuera de una ventana el lienzo no hereda fuente
            c.setSize(800, 600);
            c.fit();
            BufferedImage img = new BufferedImage(800, 600, BufferedImage.TYPE_INT_ARGB);
            Graphics2D g = img.createGraphics();
            c.paint(g);
            check("el lienzo se pinta sin excepciones", true);

            // zoom: n=16 en 800x600 -> cada texel mide z px; la cara Front está en columna 1, fila 1
            int n = s.block.n;
            double z = Math.floor(Math.min((800 - 30.0) / (4 * n), (600 - 30.0) / (3 * n)));
            double panX = (800 - 4 * n * z) / 2, panY = (600 - 3 * n * z) / 2;
            int fx = (int) (panX + (1 * n + 3.5) * z), fy = (int) (panY + (1 * n + 3.5) * z);   // texel (3,3) de Front

            s.tool = EditorState.Tool.PAINT;
            mouse(c, MouseEvent.MOUSE_PRESSED, fx, fy, 0);
            mouse(c, MouseEvent.MOUSE_RELEASED, fx, fy, 0);
            check("clic con el lápiz pinta el texel (3,3) de Front", s.block.get(0, 3, 3) == s.colorArgb());
            check("el clic quedó en el historial", s.history.undoSize() == 1);

            s.tool = EditorState.Tool.BRUSH_SELECT;
            int fx2 = (int) (panX + (1 * n + 8.5) * z);
            mouse(c, MouseEvent.MOUSE_PRESSED, fx, fy, 0);
            mouse(c, MouseEvent.MOUSE_DRAGGED, fx2, fy, 0);
            mouse(c, MouseEvent.MOUSE_RELEASED, fx2, fy, 0);
            check("selección libre con el mouse selecciona 6 texels (x=3..8)", s.selection.count() == 6);

            c.paint(g);   // reconstruye el caché
            int onSel = img.getRGB((int) (panX + (1 * n + 5.5) * z), (int) (panY + (1 * n + 3.5) * z));
            int blue = onSel & 0xFF, red = (onSel >> 16) & 0xFF;
            check("el overlay azul se dibuja sobre lo seleccionado", blue > red);
            int ver = s.selection.version();
            c.paint(g);
            check("repintar sin cambios no modifica la selección", ver == s.selection.version());

            s.tool = EditorState.Tool.PAINT;
            mouse(c, MouseEvent.MOUSE_PRESSED, (int) (panX + (1 * n + 12.5) * z), fy, 0);   // fuera de la selección
            mouse(c, MouseEvent.MOUSE_RELEASED, (int) (panX + (1 * n + 12.5) * z), fy, 0);
            check("con selección activa no se pinta fuera de ella", s.block.get(0, 12, 3) == 0);

            // bloque grande: repintar con selección grande no debe tardar
            s.newBlock(512);
            s.selection.selectRect(0, 512, 0, 0, 511, 511, true);
            c.fit();
            c.paint(g);
            long t0 = System.nanoTime();
            for (int i = 0; i < 10; i++) c.paint(g);
            double ms = (System.nanoTime() - t0) / 1e7;
            System.out.printf("  (info) repintado con n=512 y cara completa seleccionada: %.1f ms por cuadro%n", ms);
            check("repintado con n=512 por debajo de 100 ms/cuadro", ms < 100);
            g.dispose();

            EditorState cs = new EditorState();
            int[] edits = {0};
            ColorPickerPanel cp = new ColorPickerPanel(cs, () -> edits[0]++);
            cs.setColor(0x80FF8000);
            check("el panel de color muestra el hex del estado", cp.hexText().equals("#FF8000"));
            check("hex válido cambia el color y conserva el alfa", cp.applyHex("#00FF00") && cs.rgb == 0x00FF00 && cs.alpha == 0x80);
            check("hex inválido se rechaza", !cp.applyHex("zzz") && cs.rgb == 0x00FF00);
            int before = edits[0];
            cs.setColor(0x00000000);   // como tras elegir con el cuentagotas un píxel vacío
            cp.setChannel(2, 90);
            check("escribir un número cambia el canal (B = 90)", (cs.rgb & 0xFF) == 90);
            check("editar R/G/B de un color transparente lo vuelve visible (alfa 255)", cs.alpha == 255);
            check("editar el color avisa al MainFrame (para volver al lápiz)", edits[0] > before);
            cp.setChannel(3, 0);
            check("el slider de alfa sí permite llegar a 0", cs.alpha == 0);
        });
        System.out.println("Resultado GUI: " + pass + " pasaron, " + fail + " fallaron");
        System.exit(fail == 0 ? 0 : 1);
    }
}
