package unal.ds.textureeditor;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import unal.ds.textureeditor.command.Command;
import unal.ds.textureeditor.command.UndoRedoManager;
import unal.ds.textureeditor.graph.IntQueue;
import unal.ds.textureeditor.graph.RegionFinder;
import unal.ds.textureeditor.io.TextureIO;
import unal.ds.textureeditor.model.BlockModel;
import unal.ds.textureeditor.model.Face;
import unal.ds.textureeditor.model.Selection;
import unal.ds.textureeditor.tools.BrushSelectTool;
import unal.ds.textureeditor.tools.BucketTool;
import unal.ds.textureeditor.tools.PencilTool;
import unal.ds.textureeditor.tools.PickerTool;
import unal.ds.textureeditor.tools.WandTool;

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
        System.out.println("== Filtros HSB ==");         testHsb();
        System.out.println("== Entrada/salida PNG ==");  testIO();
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
