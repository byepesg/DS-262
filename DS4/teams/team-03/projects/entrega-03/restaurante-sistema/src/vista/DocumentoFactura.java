package vista;

import java.time.format.DateTimeFormatter;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import modelo.entidades.DatosNegocio;
import modelo.entidades.Factura;
import modelo.entidades.Pedido;

/**
 * Construye la factura como documento HTML.
 * Usa HTML sencillo (tablas y estilos basicos) para que se vea igual en el
 * navegador y en la vista previa de Swing (JEditorPane), que tambien la imprime.
 */
public final class DocumentoFactura {

    private DocumentoFactura() { }

    private static final DateTimeFormatter FORMATO_FECHA =
            DateTimeFormatter.ofPattern("dd/MM/yyyy", new Locale("es", "CO"));
    private static final DateTimeFormatter FORMATO_HORA =
            DateTimeFormatter.ofPattern("hh:mm a", new Locale("es", "CO"));

    private static final String COLOR_ACENTO = "#B45309";
    private static final String COLOR_TEXTO = "#1F2937";
    private static final String COLOR_SUAVE = "#6B7280";
    private static final String COLOR_LINEA = "#E5E7EB";
    private static final String COLOR_FONDO_TABLA = "#F9FAFB";

    public static String generarHTML(Factura factura) {
        StringBuilder html = new StringBuilder();
        html.append("<html><head><meta charset=\"UTF-8\">")
            .append("<title>Factura ").append(escapar(factura.getCodigo())).append("</title>")
            .append("<style>")
            .append("body { font-family: Arial, Helvetica, sans-serif; color: ").append(COLOR_TEXTO)
            .append("; background-color: #FFFFFF; margin: 24px; }")
            .append("td { font-family: Arial, Helvetica, sans-serif; font-size: 12pt; }")
            .append(".suave { color: ").append(COLOR_SUAVE).append("; }")
            .append(".titulo { font-size: 20pt; font-weight: bold; color: ").append(COLOR_ACENTO).append("; }")
            .append(".numero { font-size: 15pt; font-weight: bold; }")
            .append(".cabecera { font-size: 10pt; font-weight: bold; color: ").append(COLOR_SUAVE).append("; }")
            .append(".total { font-size: 16pt; font-weight: bold; color: ").append(COLOR_ACENTO).append("; }")
            .append(".anulada { color: #B91C1C; font-size: 16pt; font-weight: bold; }")
            .append("</style></head><body>");

        html.append("<table width=\"640\" align=\"center\" cellpadding=\"0\" cellspacing=\"0\"><tr><td>");

        // ---- Aviso de anulacion ----
        if (factura.isRevertida()) {
            html.append("<table width=\"100%\" cellpadding=\"10\" cellspacing=\"0\" bgcolor=\"#FEE2E2\">")
                .append("<tr><td align=\"center\"><span class=\"anulada\">FACTURA ANULADA</span><br>")
                .append("<span class=\"suave\">Esta factura fue revertida y no tiene validez.</span>")
                .append("</td></tr></table><br>");
        }

        // ---- Encabezado: negocio y numero ----
        html.append("<table width=\"100%\" cellpadding=\"0\" cellspacing=\"0\"><tr>")
            .append("<td valign=\"top\">")
            .append("<span class=\"titulo\">").append(escapar(DatosNegocio.NOMBRE)).append("</span><br>")
            .append("NIT ").append(escapar(DatosNegocio.NIT)).append("<br>")
            .append("<span class=\"suave\">").append(escapar(DatosNegocio.DIRECCION)).append(" &middot; ")
            .append(escapar(DatosNegocio.CIUDAD)).append("<br>")
            .append("Tel. ").append(escapar(DatosNegocio.TELEFONO)).append(" &middot; ")
            .append(escapar(DatosNegocio.REGIMEN)).append("</span>")
            .append("</td>")
            .append("<td valign=\"top\" align=\"right\">")
            .append("<span class=\"cabecera\">FACTURA DE VENTA</span><br>")
            .append("<span class=\"numero\">No. ").append(escapar(factura.getCodigo())).append("</span><br>")
            .append("<span class=\"suave\">").append(factura.getFechaHora().format(FORMATO_FECHA))
            .append(" &middot; ").append(factura.getFechaHora().format(FORMATO_HORA)).append("</span>")
            .append("</td></tr></table>");

        html.append(separador());

        // ---- Datos de la atencion ----
        html.append("<table width=\"100%\" cellpadding=\"4\" cellspacing=\"0\"><tr>")
            .append("<td><span class=\"cabecera\">MESA</span><br><b>").append(factura.getNumeroMesa()).append("</b></td>")
            .append("<td><span class=\"cabecera\">ATENDIDO POR</span><br><b>").append(escapar(factura.getMesero())).append("</b></td>")
            .append("<td><span class=\"cabecera\">CLIENTE</span><br><b>Consumidor final</b></td>")
            .append("<td align=\"right\"><span class=\"cabecera\">FORMA DE PAGO</span><br><b>Contado</b></td>")
            .append("</tr></table><br>");

        // ---- Detalle de platos (los repetidos se agrupan con su cantidad) ----
        html.append("<table width=\"100%\" cellpadding=\"8\" cellspacing=\"0\">")
            .append("<tr bgcolor=\"").append(COLOR_FONDO_TABLA).append("\">")
            .append("<td class=\"cabecera\">DESCRIPCI&Oacute;N</td>")
            .append("<td class=\"cabecera\" align=\"center\">CANT.</td>")
            .append("<td class=\"cabecera\" align=\"right\">V. UNITARIO</td>")
            .append("<td class=\"cabecera\" align=\"right\">V. TOTAL</td></tr>");

        Map<String, int[]> cantidades = new LinkedHashMap<>();
        Map<String, Double> precios = new LinkedHashMap<>();
        for (Pedido pedido : factura.getOrden()) {
            String nombre = pedido.getPlato().getNombre();
            double precio = pedido.getPlato().getPrecio();
            String clave = nombre + "|" + precio;
            cantidades.computeIfAbsent(clave, k -> new int[1])[0]++;
            precios.put(clave, precio);
        }
        for (Map.Entry<String, int[]> entrada : cantidades.entrySet()) {
            String clave = entrada.getKey();
            String nombre = clave.substring(0, clave.lastIndexOf('|'));
            int cantidad = entrada.getValue()[0];
            double precio = precios.get(clave);
            html.append("<tr>")
                .append("<td style=\"border-bottom: 1px solid ").append(COLOR_LINEA).append(";\">")
                .append(escapar(nombre)).append("</td>")
                .append("<td align=\"center\" style=\"border-bottom: 1px solid ").append(COLOR_LINEA).append(";\">")
                .append(cantidad).append("</td>")
                .append("<td align=\"right\" style=\"border-bottom: 1px solid ").append(COLOR_LINEA).append(";\">")
                .append(Tema.formatearPrecio(precio)).append("</td>")
                .append("<td align=\"right\" style=\"border-bottom: 1px solid ").append(COLOR_LINEA).append(";\">")
                .append(Tema.formatearPrecio(precio * cantidad)).append("</td>")
                .append("</tr>");
        }
        html.append("</table><br>");

        // ---- Totales ----
        String nombreImpuesto = DatosNegocio.etiquetaImpuesto();
        html.append("<table width=\"100%\" cellpadding=\"5\" cellspacing=\"0\">")
            .append(filaTotal("Subtotal", Tema.formatearPrecio(factura.getSubtotal()), false))
            .append(filaTotal(escapar(nombreImpuesto), Tema.formatearPrecio(factura.getImpuesto()), false))
            .append(filaTotal("TOTAL A PAGAR", Tema.formatearPrecio(factura.getTotalPagado()), true))
            .append("</table>");

        html.append(separador());

        // ---- Pie ----
        int cantidadPlatos = factura.getOrden().size();
        html.append("<p align=\"center\"><b>&iexcl;Gracias por su visita!</b><br>")
            .append("<span class=\"suave\">").append(cantidadPlatos)
            .append(cantidadPlatos == 1 ? " plato" : " platos")
            .append(" &middot; La propina es voluntaria y no est&aacute; incluida.</span></p>")
            .append("<p align=\"center\" class=\"suave\"><font size=\"2\">")
            .append(escapar(DatosNegocio.NOTA_LEGAL)).append("</font></p>");

        html.append("</td></tr></table></body></html>");
        return html.toString();
    }

    private static String filaTotal(String etiqueta, String valor, boolean destacado) {
        if (destacado) {
            return "<tr><td width=\"60%\"></td>"
                    + "<td style=\"border-top: 2px solid " + COLOR_TEXTO + ";\"><b>" + etiqueta + "</b></td>"
                    + "<td align=\"right\" style=\"border-top: 2px solid " + COLOR_TEXTO + ";\">"
                    + "<span class=\"total\">" + valor + "</span></td></tr>";
        }
        return "<tr><td width=\"60%\"></td><td class=\"suave\">" + etiqueta + "</td>"
                + "<td align=\"right\">" + valor + "</td></tr>";
    }

    private static String separador() {
        return "<table width=\"100%\" cellpadding=\"0\" cellspacing=\"0\"><tr>"
                + "<td style=\"border-bottom: 1px solid " + COLOR_LINEA + "; font-size: 6pt;\">&nbsp;</td>"
                + "</tr></table><br>";
    }

    /** Evita que un nombre con < > & rompa el HTML; convierte tildes en entidades. */
    private static String escapar(String texto) {
        if (texto == null) {
            return "";
        }
        StringBuilder sb = new StringBuilder();
        for (char c : texto.toCharArray()) {
            switch (c) {
                case '<': sb.append("&lt;"); break;
                case '>': sb.append("&gt;"); break;
                case '&': sb.append("&amp;"); break;
                case '"': sb.append("&quot;"); break;
                default:
                    if (c > 127) {
                        sb.append("&#").append((int) c).append(';');
                    } else {
                        sb.append(c);
                    }
            }
        }
        return sb.toString();
    }
}
