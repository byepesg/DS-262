package unal.ds.textureeditor;

import java.awt.Point;
import java.awt.Graphics2D;
import java.awt.event.InputEvent;
import java.awt.event.MouseEvent;
import java.io.File;
import java.util.List;
import java.io.IOException;
import java.nio.file.Files;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import unal.ds.textureeditor.command.Command;
import unal.ds.textureeditor.command.PixelChangeCommand;
import unal.ds.textureeditor.command.UndoRedoManager;
import unal.ds.textureeditor.graph.IntQueue;
import unal.ds.textureeditor.graph.RegionFinder;
import unal.ds.textureeditor.io.TextureIO;
import unal.ds.textureeditor.model.BlockModel;
import unal.ds.textureeditor.model.ColorSpaceUtils;
import unal.ds.textureeditor.model.Face;
import unal.ds.textureeditor.model.Selection;
import unal.ds.textureeditor.tools.BrushSelectTool;
import unal.ds.textureeditor.tools.BucketTool;
import unal.ds.textureeditor.tools.PencilTool;
import unal.ds.textureeditor.tools.PickerTool;
import unal.ds.textureeditor.tools.WandTool;
import unal.ds.textureeditor.view.View3DPanel;

/** Pruebas sin dependencias externas (no necesita JUnit). Salida 0 si todo pasa, 1 si algo falla. */
public class TestRunner {
    private static int pass, fail;

    private static void check(String name, boolean ok) {
        if (ok) { pass++; System.out.println("  OK    " + name); }
        else    { fail++; System.out.println("  FALLA " + name); }
    }

    private static boolean throwsIAE(Runnable r) {
        try { r.run(); return false; } catch (IllegalArgumentException e) { return true; }
    }

    private static int countColor(BlockModel b, int face, int argb) {
        int c = 0;
        for (int v : b.pixels(face)) if (v == argb) c++;
        return c;
    }

    public static void main(String[] args) throws Exception {
        System.out.println("== Selection ==");           testSelection();
        System.out.println("== BlockModel ==");          testBlockModel();
        System.out.println("== IntQueue ==");            testQueue();
        System.out.println("== RegionFinder ==");        testRegionFinder();
        System.out.println("== UndoRedoManager ==");     testHistory();
        System.out.println("== Herramientas ==");        testTools();
        System.out.println("== Colores recientes ==");    testRecent();
        System.out.println("== Filtros HSB ==");         testHsb();
        System.out.println("== Entrada/salida PNG ==");  testIO();
        System.out.println("== Casos límite ==");        testEdgeCases();
        System.out.println("== Vista 3D ==");            testView3D();
        System.out.println("== Guías 3D ==");            testGuides3D();
        System.out.println();
        System.out.println("Resultado: " + pass + " pasaron, " + fail + " fallaron");
        System.exit(fail == 0 ? 0 : 1);
    }

    static void testSelection() {
        int n = 8;
        Selection s = new Selection(6 * n * n);
        s.selectRect(0, n, 3, 3, 3, 3, true);
        check("un solo píxel -> count 1", s.count() == 1);
        s.clear();
        s.selectRect(0, n, 0, 0, n - 1, n - 1, true);
        check("cara completa -> n*n", s.count() == n * n);
        s.clear();
        s.selectRect(0, n, 5, 5, 2, 2, true);
        check("esquinas invertidas -> 16", s.count() == 16);
        s.clear();
        s.selectRect(0, n, -5, -5, 100, 100, true);
        check("fuera de rango se recorta a la cara", s.count() == n * n);
        s.selectRect(0, n, -5, -5, 100, 100, true);
        check("repetir el mismo rectángulo no cambia count", s.count() == n * n);
        s.selectRect(0, n, 0, 0, n - 1, n - 1, false);
        check("restar -> count 0", s.count() == 0);
        s.selectRect(1, n, 0, 0, 3, 3, true);
        s.selectRect(1, n, 2, 2, 5, 5, true);
        check("rectángulos superpuestos -> unión (16+16-4=28)", s.count() == 28);
        s.clear();
        s.selectRect(2, n, 0, 0, n - 1, n - 1, true);
        boolean isolated = true;
        for (int i = 0; i < 6 * n * n; i++) if (s.isSelected(i) != (i >= 2 * n * n && i < 3 * n * n)) isolated = false;
        check("aislamiento de caras (solo 2n² a 3n²)", isolated);
        check("cara inválida lanza IllegalArgumentException", throwsIAE(() -> s.selectRect(6, n, 0, 0, 1, 1, true)));
        check("n inválido lanza IllegalArgumentException", throwsIAE(() -> s.selectRect(0, n + 1, 0, 0, 1, 1, true)));
        s.clear();
        s.apply(new int[]{0, 1, 2, 2}, true);
        check("apply(int[]) ignora duplicados", s.count() == 3);
    }

    static void testBlockModel() {
        BlockModel b = new BlockModel(16);
        int idx = b.index(3, 5, 7);
        check("index/faceOf/xOf/yOf son inversos", b.faceOf(idx) == 3 && b.xOf(idx) == 5 && b.yOf(idx) == 7);
        b.set(3, 5, 7, 0xFF112233);
        check("get(idx) y get(f,x,y) coinciden", b.get(idx) == 0xFF112233 && b.get(3, 5, 7) == 0xFF112233);
        check("la imagen comparte el arreglo", b.image(3).getRGB(5, 7) == 0xFF112233);
        check("n < 1 lanza IllegalArgumentException", throwsIAE(() -> new BlockModel(0)));
    }

    static void testQueue() {
        IntQueue q = new IntQueue(3);
        q.enqueue(1); q.enqueue(2); q.enqueue(3);
        boolean full = false;
        try { q.enqueue(4); } catch (IllegalStateException e) { full = true; }
        check("cola llena lanza excepción", full);
        check("orden FIFO", q.dequeue() == 1 && q.dequeue() == 2);
        q.enqueue(4);   // da la vuelta al arreglo circular
        check("circular: 3 y luego 4", q.dequeue() == 3 && q.dequeue() == 4 && q.isEmpty());
    }

    static void testRegionFinder() {
        int n = 16;
        BlockModel b = new BlockModel(n);
        int wall = 0xFF000000;
        for (int y = 0; y < n; y++) b.set(0, 5, y, wall);   // muro vertical en x = 5
        check("relleno contiguo a la izquierda del muro = 5*16",
                RegionFinder.find(b, b.index(0, 0, 0), 0, true, false).length == 80);
        check("relleno contiguo a la derecha del muro = 10*16",
                RegionFinder.find(b, b.index(0, 10, 0), 0, true, false).length == 160);
        check("el muro mismo = 16", RegionFinder.find(b, b.index(0, 5, 3), 0, true, false).length == 16);
        check("no contiguo ve ambos lados = 240",
                RegionFinder.find(b, b.index(0, 0, 0), 0, false, false).length == 240);
        check("no contiguo + todo el bloque = 240 + 5*256",
                RegionFinder.find(b, b.index(0, 0, 0), 0, false, true).length == 240 + 5 * 256);

        BlockModel d = new BlockModel(n);
        d.set(0, 1, 1, 0xFFFF0000);
        d.set(0, 2, 2, 0xFFFF0000);
        check("diagonales NO son vecinas (4-conectividad)", RegionFinder.find(d, d.index(0, 1, 1), 0, true, false).length == 1);

        BlockModel t = new BlockModel(n);
        t.set(0, 0, 0, 0xFF000000);
        t.set(0, 1, 0, 0xFF0A0A0A);
        check("tolerancia 5 incluye el color casi igual", RegionFinder.find(t, t.index(0, 0, 0), 5, true, false).length == 2);
        check("tolerancia 2 lo excluye", RegionFinder.find(t, t.index(0, 0, 0), 2, true, false).length == 1);

        BlockModel one = new BlockModel(1);
        check("bloque 1x1", RegionFinder.find(one, 0, 0, true, false).length == 1);
        check("índice inválido lanza IllegalArgumentException",
                throwsIAE(() -> RegionFinder.find(one, 6, 0, true, false)));
    }

    static void testHistory() {
        UndoRedoManager h = new UndoRedoManager(3);
        check("sin historial no se puede deshacer ni rehacer", !h.undo() && !h.redo());
        Command noop = new Command() { public void execute() { } public void undo() { } };
        for (int i = 0; i < 5; i++) h.push(noop);
        check("el límite descarta los más antiguos (queda 3)", h.undoSize() == 3);
        h.undo();
        check("undo mueve a la pila de rehacer", h.undoSize() == 2 && h.redoSize() == 1);
        h.push(noop);
        check("una acción nueva vacía el rehacer", h.redoSize() == 0);
    }

    static void testTools() {
        EditorState s = new EditorState();
        int color = s.colorArgb();

        // Bote: rellena toda la cara 0 y solo esa
        new BucketTool().press(s, 0, 3, 3, false, false);
        check("bote rellena la cara 0 completa", countColor(s.block, 0, color) == 256);
        check("bote contiguo no toca otras caras", countColor(s.block, 1, color) == 0);
        s.undo();
        check("deshacer restaura la cara", countColor(s.block, 0, color) == 0);
        s.redo();
        check("rehacer reaplica el relleno", countColor(s.block, 0, color) == 256);
        new BucketTool().press(s, 0, 0, 0, false, false);
        check("rellenar con el mismo color no agrega historial", s.history.undoSize() == 1);

        // Bote respetando la selección
        EditorState s2 = new EditorState();
        s2.selection.selectRect(0, 16, 0, 0, 3, 3, true);
        new BucketTool().press(s2, 0, 0, 0, false, false);
        check("bote respeta la selección (16 píxeles)", countColor(s2.block, 0, s2.colorArgb()) == 16);

        // Lápiz: trazo continuo = una sola acción
        EditorState s3 = new EditorState();
        PencilTool pen = new PencilTool(false);
        pen.press(s3, 0, 0, 0, false, false);
        pen.drag(s3, 0, 10, 0);
        pen.release(s3);
        check("lápiz rellena huecos del trazo (11 píxeles)", countColor(s3.block, 0, s3.colorArgb()) == 11);
        check("un trazo es una acción", s3.history.undoSize() == 1);
        s3.undo();
        check("deshacer borra el trazo completo", countColor(s3.block, 0, s3.colorArgb()) == 0);
        s3.brushSize = 3;
        pen.press(s3, 0, 5, 5, false, false);
        pen.release(s3);
        check("pincel 3x3 = 9 píxeles", countColor(s3.block, 0, s3.colorArgb()) == 9);
        check("acción nueva tras deshacer vacía el rehacer", !s3.history.canRedo());

        // Borrador
        new PencilTool(true).press(s3, 0, 5, 5, false, false);
        new PencilTool(true).release(s3);

        // Varita
        EditorState s4 = new EditorState();
        new WandTool().press(s4, 2, 0, 0, false, false);
        check("varita selecciona la cara vacía (256)", s4.selection.count() == 256);
        new WandTool().press(s4, 3, 0, 0, true, false);
        check("varita + Shift suma (512)", s4.selection.count() == 512);
        new WandTool().press(s4, 3, 0, 0, false, true);
        check("varita + Ctrl resta (256)", s4.selection.count() == 256);

        // Selección a mano alzada
        EditorState s6 = new EditorState();
        BrushSelectTool bs = new BrushSelectTool();
        bs.press(s6, 0, 0, 0, false, false);
        bs.drag(s6, 0, 10, 0);
        bs.release(s6);
        check("selección libre sigue el trazo (11 píxeles, sin huecos)", s6.selection.count() == 11);
        bs.press(s6, 0, 0, 5, false, false);
        bs.release(s6);
        check("sin tecla reemplaza la selección anterior (1)", s6.selection.count() == 1);
        bs.press(s6, 0, 0, 7, true, false);
        bs.drag(s6, 0, 3, 7);
        bs.release(s6);
        check("Shift suma al trazo (1 + 4 = 5)", s6.selection.count() == 5);
        bs.press(s6, 0, 0, 7, false, true);
        bs.drag(s6, 0, 1, 7);
        bs.release(s6);
        check("Ctrl resta del trazo (5 - 2 = 3)", s6.selection.count() == 3);
        s6.brushSize = 3;
        bs.press(s6, 1, 8, 8, false, false);
        bs.release(s6);
        check("selección libre con pincel 3x3 = 9", s6.selection.count() == 9);

        // Cuentagotas
        EditorState s5 = new EditorState();
        s5.block.set(0, 4, 4, 0x80123456);
        new PickerTool().press(s5, 0, 4, 4, false, false);
        check("cuentagotas copia color y alfa", s5.rgb == 0x123456 && s5.alpha == 0x80);
        new PickerTool().press(s5, 1, 0, 0, false, false);   // píxel vacío
        check("cuentagotas ignora un píxel totalmente transparente", s5.rgb == 0x123456 && s5.alpha == 0x80);
    }

    static void testRecent() {
        EditorState s = new EditorState();
        s.setColor(0xFFFF0000);
        check("setColor fija rgb y alfa", s.rgb == 0xFF0000 && s.alpha == 255);
        s.setColor(0x80123456);
        check("setColor conserva el alfa", s.rgb == 0x123456 && s.alpha == 0x80);
        s.setColor(0xFFFF0000); s.rememberColor();
        s.setColor(0xFF00FF00); s.rememberColor();
        s.setColor(0xFFFF0000); s.rememberColor();
        check("sin repetidos: el rojo sube al frente (2 colores)", s.recentColors.size() == 2 && s.recentColors.peekFirst() == 0xFFFF0000);
        for (int i = 0; i < 20; i++) { s.setColor(0xFF000000 | i); s.rememberColor(); }
        check("máximo 12 recientes", s.recentColors.size() == EditorState.RECENT_MAX);
        check("el más reciente va primero", s.recentColors.peekFirst() == (0xFF000000 | 19));
        EditorState t = new EditorState();
        new PencilTool(false).press(t, 0, 0, 0, false, false);
        new PencilTool(false).release(t);
        check("pintar registra el color como reciente", t.recentColors.size() == 1);
        new PencilTool(true).press(t, 0, 1, 1, false, false);
        check("borrar no registra color", t.recentColors.size() == 1);
    }

    static void testHsb() {
        EditorState s = new EditorState();
        s.block.set(0, 2, 2, 0xFFFF0000);
        s.selection.selectRect(0, 16, 2, 2, 2, 2, true);
        check("applyHsb devuelve true si cambió algo", s.applyHsb(120f, 0f, 0f));
        check("rojo + 120° = verde", s.block.get(0, 2, 2) == 0xFF00FF00);
        s.undo();
        check("deshacer HSB restaura el rojo", s.block.get(0, 2, 2) == 0xFFFF0000);
        check("sin cambios no agrega historial", !s.applyHsb(0f, 0f, 0f));
        EditorState s2 = new EditorState();
        s2.block.set(0, 0, 0, 0x80FF0000);
        s2.applyHsb(120f, 0f, 0f);
        check("HSB conserva la transparencia", (s2.block.get(0, 0, 0) >>> 24) == 0x80);
    }

    static void testEdgeCases() throws IOException {
        // Comando: un píxel escrito dos veces en el mismo trazo se revierte al valor ORIGINAL
        BlockModel m = new BlockModel(4);
        PixelChangeCommand c = new PixelChangeCommand(m);
        c.record(5, 0xFF111111);
        c.record(5, 0xFF222222);
        c.undo();
        check("undo de un píxel escrito dos veces vuelve al original", m.get(5) == 0);
        c.execute();
        check("execute reaplica el último valor", m.get(5) == 0xFF222222);
        check("record con el mismo color no registra", !c.record(5, 0xFF222222) && c.size() == 2);

        // Lápiz: diagonal, línea inclinada y pincel recortado en la esquina
        EditorState s = new EditorState();
        PencilTool pen = new PencilTool(false);
        pen.press(s, 0, 0, 0, false, false); pen.drag(s, 0, 5, 5); pen.release(s);
        check("diagonal (0,0)-(5,5) = 6 píxeles", countColor(s.block, 0, s.colorArgb()) == 6);
        EditorState s2 = new EditorState();
        pen.press(s2, 0, 0, 0, false, false); pen.drag(s2, 0, 10, 3); pen.release(s2);
        check("línea (0,0)-(10,3) = 11 píxeles (max(dx,dy)+1)", countColor(s2.block, 0, s2.colorArgb()) == 11);
        EditorState s3 = new EditorState();
        s3.brushSize = 3;
        pen.press(s3, 0, 0, 0, false, false); pen.release(s3);
        check("pincel 3x3 en la esquina se recorta (4 píxeles)", countColor(s3.block, 0, s3.colorArgb()) == 4);
        EditorState s4 = new EditorState();
        pen.press(s4, 0, 15, 15, false, false); pen.drag(s4, 1, 0, 0); pen.release(s4);
        check("arrastrar a otra cara no rompe y deja 2 píxeles", countColor(s4.block, 0, s4.colorArgb()) + countColor(s4.block, 1, s4.colorArgb()) == 2);

        // Historial largo: el límite de 100 descarta los más antiguos
        EditorState h = new EditorState();
        for (int i = 0; i < 150; i++) {
            h.setColor(0xFF000000 | (i + 1));
            pen.press(h, 0, i % 16, (i / 16) % 16, false, false); pen.release(h);
        }
        check("150 trazos -> 100 acciones guardadas", h.history.undoSize() == 100);
        int undone = 0;
        while (h.history.undo()) undone++;
        check("se pueden deshacer exactamente 100", undone == 100);
        int redone = 0;
        while (h.history.redo()) redone++;
        check("y rehacer exactamente 100", redone == 100);

        // Tamaños extremos
        BlockModel one = new BlockModel(1);
        EditorState e1 = new EditorState();
        e1.setBlock(one);
        new BucketTool().press(e1, 5, 0, 0, false, false);
        check("bote en bloque 1x1 pinta solo ese píxel", one.get(5, 0, 0) == e1.colorArgb() && countColor(one, 4, e1.colorArgb()) == 0);
        BlockModel big = new BlockModel(512);
        check("n = 512: BFS contiguo encuentra 512*512 píxeles",
                RegionFinder.find(big, big.index(2, 0, 0), 0, true, false).length == 512 * 512);
        check("n = 512: no contiguo + todo el bloque = 6*512*512",
                RegionFinder.find(big, 0, 0, false, true).length == 6 * 512 * 512);
        check("tolerancia 100 incluye cualquier color",
                regionAllWithTol100());

        // Selección: la versión solo sube con cambios reales
        Selection sel = new Selection(6 * 4 * 4);
        int v0 = sel.version();
        sel.clear();
        check("clear sobre selección vacía no cambia la versión", sel.version() == v0);
        sel.set(3, true);
        int v1 = sel.version();
        sel.set(3, true);
        check("set repetido no cambia la versión", sel.version() == v1 && v1 > v0);

        // Filtros HSB: todo el bloque, saturación, entradas inválidas
        EditorState f = new EditorState();
        f.wholeBlock = true;
        for (int face = 0; face < Face.COUNT; face++) f.block.set(face, 0, 0, 0xFFFF0000);
        f.applyHsb(120f, 0f, 0f);
        boolean all = true;
        for (int face = 0; face < Face.COUNT; face++) if (f.block.get(face, 0, 0) != 0xFF00FF00) all = false;
        check("HSB con 'todo el bloque' cambia las 6 caras", all);
        f.undo();
        boolean back = true;
        for (int face = 0; face < Face.COUNT; face++) if (f.block.get(face, 0, 0) != 0xFFFF0000) back = false;
        check("un solo undo restaura las 6 caras", back);
        EditorState g = new EditorState();
        g.block.set(0, 0, 0, 0xFFFF0000);
        g.selection.selectRect(0, 16, 0, 0, 0, 0, true);
        g.applyHsb(0f, -1f, 0f);
        check("saturación -100% vuelve el rojo blanco", g.block.get(0, 0, 0) == 0xFFFFFFFF);
        BlockModel hb = new BlockModel(2);
        check("ColorSpaceUtils rechaza NaN con IllegalArgumentException",
                throwsIAE(() -> ColorSpaceUtils.hueShift(hb.image(0), List.of(new Point(0, 0)), Float.NaN)));
        boolean oob = false;
        try { ColorSpaceUtils.hueShift(hb.image(0), List.of(new Point(5, 5)), 10f); }
        catch (IndexOutOfBoundsException ex) { oob = true; }
        check("ColorSpaceUtils rechaza píxeles fuera de la imagen", oob);

        // PNG: bordes
        BlockModel tiny = new BlockModel(1);
        for (int face = 0; face < Face.COUNT; face++) tiny.set(face, 0, 0, 0xFF000000 | (face + 1) * 0x101010);
        File t1 = File.createTempFile("tiny", ".png");
        t1.deleteOnExit();
        TextureIO.exportNet(tiny, t1);
        BlockModel back1 = TextureIO.importNet(t1);
        boolean same1 = back1.n == 1;
        for (int i = 0; same1 && i < 6; i++) if (back1.get(i) != tiny.get(i)) same1 = false;
        check("PNG de bloque 1x1 (cruz 4x3) ida y vuelta", same1);
        File t2 = File.createTempFile("raro", ".png");
        t2.deleteOnExit();
        ImageIO.write(new BufferedImage(12, 8, BufferedImage.TYPE_INT_ARGB), "png", t2);
        boolean rej = false;
        try { TextureIO.importNet(t2); } catch (IOException ex) { rej = true; }
        check("PNG 12x8 (no es 4n x 3n) se rechaza", rej);
        check("archivo inexistente lanza IOException", importFails(new File("no_existe_nunca.png")));
    }

    private static void mouse3d(View3DPanel p, int id, int x, int y, int button) {
        int down = button == MouseEvent.BUTTON3 ? InputEvent.BUTTON3_DOWN_MASK : InputEvent.BUTTON1_DOWN_MASK;
        int ex = id == MouseEvent.MOUSE_RELEASED ? 0 : down;
        p.dispatchEvent(new MouseEvent(p, id, System.currentTimeMillis(), ex, x, y, 1, false, button));
    }

    static void testView3D() {
        EditorState s = new EditorState();
        View3DPanel p = new View3DPanel(s);
        p.setSize(400, 400);
        int n = s.block.n;

        // cada vista canónica ve la cara esperada y la textura mantiene su orientación (derecha -> x crece, abajo -> y crece)
        double[][] views = {{0, 0}, {90, 0}, {180, 0}, {-90, 0}, {0, 89}, {0, -89}};
        int[] expected = {Face.FRONT, Face.RIGHT, Face.BACK, Face.LEFT, Face.TOP, Face.BOTTOM};
        for (int i = 0; i < views.length; i++) {
            p.setCamera(views[i][0], views[i][1], 5);
            int[] c = p.pick(200, 200), l = p.pick(150, 200), r = p.pick(250, 200), u = p.pick(200, 150), d = p.pick(200, 250);
            String name = Face.SHORT[expected[i]];
            check(name + ": el centro de la vista cae en esa cara", c != null && c[0] == expected[i]);
            boolean horiz = l != null && r != null && l[0] == expected[i] && r[0] == expected[i] && l[1] < r[1];
            boolean vert = u != null && d != null && u[0] == expected[i] && d[0] == expected[i] && u[2] < d[2];
            check(name + ": a la derecha x crece y hacia abajo y crece", horiz && vert);
        }
        p.setCamera(0, 0, 5);
        int[] c = p.pick(200, 200);
        check("vista frontal: el centro es el texel (n/2, n/2)", c[1] == n / 2 && c[2] == n / 2);
        check("fuera del cubo no hay impacto (esquina de la vista)", p.pick(2, 2) == null);

        // cámara: límites y reinicio
        p.setCamera(0, 200, 0.5);
        check("el pitch se limita a ±89° y la distancia al rango válido", p.pitchDeg() <= 89.0001 && p.distance() >= 2.2);
        p.resetCamera();
        check("resetCamera vuelve a la vista inicial", Math.abs(p.yawDeg() - 30) < 1e-9 && Math.abs(p.pitchDeg() - 25) < 1e-9);

        // dibujo: color y sombreado de la cara frontal, fondo y selección
        p.setCamera(0, 0, 5);
        s.block.set(Face.FRONT, n / 2, n / 2, 0xFFFF0000);
        java.awt.image.BufferedImage img = new java.awt.image.BufferedImage(400, 400, java.awt.image.BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = img.createGraphics();
        p.setGuides(false);   // el centro de la vista cae en una esquina de la cuadrícula; aquí solo se mide color y sombreado
        p.paint(g);
        int center = img.getRGB(200, 200);
        check("el texel rojo de la cara frontal se dibuja con su sombreado (≈204)",
                Math.abs(((center >> 16) & 0xFF) - 204) <= 2 && ((center >> 8) & 0xFF) < 5);
        check("fuera del cubo se ve el fondo", (img.getRGB(2, 2) & 0xFFFFFF) == (unal.ds.textureeditor.view.Theme.BG.getRGB() & 0xFFFFFF));
        int blueBefore = center & 0xFF;
        s.selection.selectRect(Face.FRONT, n, n / 2, n / 2, n / 2, n / 2, true);
        s.fireChanged();
        p.paint(g);
        check("la selección se tiñe de azul en 3D", (img.getRGB(200, 200) & 0xFF) > blueBefore);
        g.dispose();
        s.selection.clear();

        // edición con el mouse en 3D (mismas herramientas que en 2D)
        EditorState e = new EditorState();
        View3DPanel q = new View3DPanel(e);
        q.setSize(400, 400);
        q.setCamera(0, 0, 5);
        e.tool = EditorState.Tool.PAINT;
        mouse3d(q, MouseEvent.MOUSE_PRESSED, 200, 200, MouseEvent.BUTTON1);
        mouse3d(q, MouseEvent.MOUSE_RELEASED, 200, 200, MouseEvent.BUTTON1);
        check("clic con el lápiz en 3D pinta el texel central de Front", e.block.get(Face.FRONT, n / 2, n / 2) == e.colorArgb());
        check("el trazo 3D queda en el historial y se puede deshacer", e.history.undoSize() == 1 && e.history.undo()
                && e.block.get(Face.FRONT, n / 2, n / 2) == 0);
        e.tool = EditorState.Tool.BUCKET;
        mouse3d(q, MouseEvent.MOUSE_PRESSED, 200, 200, MouseEvent.BUTTON1);
        mouse3d(q, MouseEvent.MOUSE_RELEASED, 200, 200, MouseEvent.BUTTON1);
        check("el bote en 3D rellena la cara tocada", countColor(e.block, Face.FRONT, e.colorArgb()) == n * n
                && countColor(e.block, Face.RIGHT, e.colorArgb()) == 0);
        e.tool = EditorState.Tool.RECT_SELECT;
        mouse3d(q, MouseEvent.MOUSE_PRESSED, 200, 200, MouseEvent.BUTTON1);
        mouse3d(q, MouseEvent.MOUSE_RELEASED, 200, 200, MouseEvent.BUTTON1);
        check("la selección rectangular no hace nada en 3D", e.selection.count() == 0 && e.history.undoSize() == 1);
        e.tool = EditorState.Tool.PAINT;
        double yaw0 = q.yawDeg();
        mouse3d(q, MouseEvent.MOUSE_PRESSED, 200, 200, MouseEvent.BUTTON3);
        mouse3d(q, MouseEvent.MOUSE_DRAGGED, 240, 200, MouseEvent.BUTTON3);
        mouse3d(q, MouseEvent.MOUSE_RELEASED, 240, 200, MouseEvent.BUTTON3);
        check("arrastrar con el botón derecho rota la cámara y no pinta", q.yawDeg() < yaw0 - 1 && e.history.undoSize() == 1
                && countColor(e.block, Face.FRONT, e.colorArgb()) == n * n);
    }

    static void testGuides3D() {
        EditorState s = new EditorState();
        int n = s.block.n;
        for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) s.block.set(Face.FRONT, x, y, 0xFF808080);   // cara frontal gris uniforme
        s.currentFace = Face.RIGHT;                                  // que la frontal NO sea la activa (sin borde amarillo)
        View3DPanel p = new View3DPanel(s);
        p.setSize(400, 400);
        p.setCamera(0, 0, 5);
        java.awt.image.BufferedImage img = new java.awt.image.BufferedImage(400, 400, java.awt.image.BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = img.createGraphics();

        // primer píxel de la fila 200 que cae sobre el cubo y primer cambio de texel (borde entre dos texels)
        int first = 0;
        while (first < 400 && p.pick(first, 208) == null) first++;
        int boundary = first + 1;
        while (boundary < 400 && p.pick(boundary, 208)[1] == p.pick(boundary - 1, 208)[1]) boundary++;
        int mid = (boundary + boundary + (boundary - first) / 1) / 2;   // dentro del segundo texel, lejos de las líneas

        p.setGuides(true);
        p.paint(g);
        int interior = (img.getRGB(mid, 208) >> 16) & 0xFF;
        int line = Math.min((img.getRGB(boundary - 1, 208) >> 16) & 0xFF, (img.getRGB(boundary, 208) >> 16) & 0xFF);   // la línea cae en uno de los dos píxeles
        check("guías: la cuadrícula oscurece los bordes entre texels", line < interior - 15);
        check("guías: las aristas del cubo se dibujan casi negras", ((img.getRGB(first, 208) >> 16) & 0xFF) < 40);

        p.setGuides(false);
        p.paint(g);
        int lineOff = Math.min((img.getRGB(boundary - 1, 208) >> 16) & 0xFF, (img.getRGB(boundary, 208) >> 16) & 0xFF), interiorOff = (img.getRGB(mid, 208) >> 16) & 0xFF;
        check("sin guías no hay cuadrícula (borde = interior)", Math.abs(lineOff - interiorOff) <= 1);
        check("sin guías las aristas del cubo siguen visibles", ((img.getRGB(first, 208) >> 16) & 0xFF) < 40);

        // borde amarillo de la cara activa
        s.currentFace = Face.FRONT;
        p.setGuides(true);
        p.paint(g);
        int yellow = img.getRGB(first + 3, 208);
        check("guías: la cara activa tiene borde amarillo", ((yellow >> 16) & 0xFF) > 200 && (yellow & 0xFF) < 120);

        // texel bajo el mouse
        s.currentFace = Face.RIGHT;
        p.paint(g);
        int before = (img.getRGB(mid, 208) >> 16) & 0xFF;
        p.dispatchEvent(new MouseEvent(p, MouseEvent.MOUSE_MOVED, 0, 0, mid, 208, 0, false));
        p.paint(g);
        int after = (img.getRGB(mid, 208) >> 16) & 0xFF;
        check("el texel bajo el mouse se resalta", after > before + 20);
        p.dispatchEvent(new MouseEvent(p, MouseEvent.MOUSE_EXITED, 0, 0, mid, 208, 0, false));
        p.paint(g);
        check("al salir el mouse el resaltado desaparece", Math.abs(((img.getRGB(mid, 208) >> 16) & 0xFF) - before) <= 1);
        g.dispose();
    }

    static boolean regionAllWithTol100() {
        BlockModel b = new BlockModel(8);
        b.set(0, 0, 0, 0xFF000000);
        b.set(0, 7, 7, 0xFFFFFFFF);
        b.set(0, 3, 3, 0x00FF00FF);
        return RegionFinder.find(b, b.index(0, 4, 4), 100, true, false).length == 64;
    }

    static boolean importFails(File f) {
        try { TextureIO.importNet(f); return false; } catch (IOException e) { return true; }
    }

    static void testIO() throws IOException {
        BlockModel b = new BlockModel(8);
        for (int f = 0; f < Face.COUNT; f++)
            for (int i = 0; i < 64; i++) b.set(f * 64 + i, (i % 3 == 0 ? 0xFF000000 : 0x80000000) | (f * 40 + i) * 997 % 0xFFFFFF);
        File tmp = File.createTempFile("bloque", ".png");
        tmp.deleteOnExit();
        TextureIO.exportNet(b, tmp);
        BlockModel c = TextureIO.importNet(tmp);
        boolean same = c.n == 8;
        for (int i = 0; same && i < b.totalPixels; i++) if (b.get(i) != c.get(i)) same = false;
        check("exportar e importar PNG conserva todos los píxeles", same);

        File bad = File.createTempFile("malo", ".png");
        bad.deleteOnExit();
        ImageIO.write(new BufferedImage(10, 10, BufferedImage.TYPE_INT_ARGB), "png", bad);
        boolean rejected = false;
        try { TextureIO.importNet(bad); } catch (IOException e) { rejected = true; }
        check("importar una imagen que no es 4n x 3n falla con IOException", rejected);

        File txt = File.createTempFile("texto", ".png");
        txt.deleteOnExit();
        Files.writeString(txt.toPath(), "no soy una imagen");
        rejected = false;
        try { TextureIO.importNet(txt); } catch (IOException e) { rejected = true; }
        check("importar un archivo que no es imagen falla con IOException", rejected);
    }
}
