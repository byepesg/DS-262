package controlador;

import bd.FacturasBD;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import modelo.entidades.DatosNegocio;
import modelo.entidades.Factura;
import vista.DocumentoFactura;

/**
 * Emite y anula facturas:
 *  - Calcula subtotal, impuesto y total.
 *  - Guarda la factura en Neon (la BD asigna el consecutivo).
 *  - Escribe el documento HTML en la carpeta facturas/.
 * Si no hay conexion con la BD, la factura se genera igual con un numero temporal (TMP-...).
 */
public class FacturaControlador {

    private final FacturasBD facturasBD = new FacturasBD();

    public void emitir(Factura factura) {
        factura.calcularTotales();

        int id = facturasBD.guardarFactura(factura);
        if (id > 0) {
            factura.setIdBaseDatos(id);
            factura.setCodigo(String.format("%s-%06d", DatosNegocio.PREFIJO_FACTURA, id));
        } else {
            factura.setCodigo(String.format("%s-%06d", DatosNegocio.PREFIJO_TEMPORAL, siguienteNumeroTemporal()));
        }
        escribirArchivo(factura);
    }

    /** Marca la factura como anulada en la BD y regenera su archivo con el aviso. */
    public void anular(Factura factura) {
        factura.setRevertida(true);
        if (factura.estaGuardadaEnBD()) {
            facturasBD.anularFactura(factura.getIdBaseDatos());
        }
        escribirArchivo(factura);
    }

    public String generarHTML(Factura factura) {
        return DocumentoFactura.generarHTML(factura);
    }

    private void escribirArchivo(Factura factura) {
        try {
            Path carpeta = Paths.get(DatosNegocio.CARPETA_FACTURAS);
            Files.createDirectories(carpeta);
            Path archivo = carpeta.resolve(factura.getCodigo() + ".html");
            Files.writeString(archivo, DocumentoFactura.generarHTML(factura), StandardCharsets.UTF_8);
            factura.setRutaArchivo(archivo.toAbsolutePath().toString());
        } catch (IOException e) {
            System.err.println("No se pudo guardar el archivo de la factura: " + e.getMessage());
            factura.setRutaArchivo("");
        }
    }

    /** Busca el mayor TMP-xxxxxx.html en la carpeta y devuelve el siguiente numero. */
    private int siguienteNumeroTemporal() {
        Pattern patron = Pattern.compile(DatosNegocio.PREFIJO_TEMPORAL + "-(\\d+)\\.html");
        int mayor = 0;
        Path carpeta = Paths.get(DatosNegocio.CARPETA_FACTURAS);
        if (Files.isDirectory(carpeta)) {
            try (DirectoryStream<Path> archivos = Files.newDirectoryStream(carpeta)) {
                for (Path p : archivos) {
                    Matcher m = patron.matcher(p.getFileName().toString());
                    if (m.matches()) {
                        mayor = Math.max(mayor, Integer.parseInt(m.group(1)));
                    }
                }
            } catch (IOException e) {
                System.err.println("No se pudo leer la carpeta de facturas: " + e.getMessage());
            }
        }
        return mayor + 1;
    }
}
