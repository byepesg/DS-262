package modelo.entidades;

/**
 * Datos del restaurante que aparecen en la factura y reglas del impuesto.
 * Cambiar un valor aqui cambia todas las facturas que se generen.
 */
public final class DatosNegocio {

    private DatosNegocio() { }

    // ---- Encabezado de la factura ----
    public static final String NOMBRE    = "Sabor Capital Restaurante";
    public static final String NIT       = "901.234.567-8";
    public static final String DIRECCION = "Cra. 7 # 45-12";
    public static final String CIUDAD    = "Bogotá D.C., Colombia";
    public static final String TELEFONO  = "601 555 0123";
    public static final String REGIMEN   = "Responsable de IVA";

    // ---- Impuesto ----
    public static final String NOMBRE_IMPUESTO = "IVA";
    public static final double TASA_IMPUESTO   = 0.19;   // 19 %

    /** Los precios registrados ya incluyen IVA; el impuesto se desglosa en la factura. */
    public static final boolean PRECIOS_INCLUYEN_IMPUESTO = true;

    // ---- Numeracion y archivos ----
    public static final String PREFIJO_FACTURA  = "FAC";
    public static final String PREFIJO_TEMPORAL = "TMP";   // cuando no hubo conexion con la BD
    public static final String CARPETA_FACTURAS = "facturas";

    public static final String NOTA_LEGAL =
            "Documento académico generado por restaurante-sistema. "
            + "No válido como factura electrónica ante la DIAN.";

    /** Texto como "IVA 19%". */
    public static String etiquetaImpuesto() {
        return NOMBRE_IMPUESTO + " " + Math.round(TASA_IMPUESTO * 100) + "%";
    }
}
