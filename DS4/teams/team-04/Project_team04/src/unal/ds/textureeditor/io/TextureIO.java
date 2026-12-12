package unal.ds.textureeditor.io;

import java.awt.image.BufferedImage;
import java.io.File;
import java.io.IOException;
import javax.imageio.ImageIO;
import unal.ds.textureeditor.model.BlockModel;
import unal.ds.textureeditor.model.Face;

/** Exporta/importa el bloque como PNG con el despliegue en cruz (4n x 3n). O(6 n^2). */
public final class TextureIO {
    private TextureIO() { }

    public static void exportNet(BlockModel b, File file) throws IOException {
        int n = b.n;
        BufferedImage out = new BufferedImage(4 * n, 3 * n, BufferedImage.TYPE_INT_ARGB);
        for (int f = 0; f < Face.COUNT; f++)
            out.setRGB(Face.NET_COL[f] * n, Face.NET_ROW[f] * n, n, n, b.pixels(f), 0, n);
        if (!ImageIO.write(out, "png", file)) throw new IOException("No se pudo escribir el PNG");
    }

    public static BlockModel importNet(File file) throws IOException {
        BufferedImage img = ImageIO.read(file);
        if (img == null) throw new IOException("El archivo no es una imagen válida");
        int w = img.getWidth(), h = img.getHeight();
        if (w % 4 != 0 || h != 3 * (w / 4))
            throw new IOException("Se esperaba una cruz 4n x 3n, pero la imagen es " + w + " x " + h);
        int n = w / 4;
        BlockModel m = new BlockModel(n);
        int[] buf = new int[n * n];
        for (int f = 0; f < Face.COUNT; f++) {
            img.getRGB(Face.NET_COL[f] * n, Face.NET_ROW[f] * n, n, n, buf, 0, n);
            m.setFace(f, buf);
        }
        return m;
    }
}
