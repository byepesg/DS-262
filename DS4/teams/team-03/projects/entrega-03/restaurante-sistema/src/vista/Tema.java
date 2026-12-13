package vista;

import java.awt.Color;
import java.awt.Font;
import java.awt.GraphicsEnvironment;
import java.text.DecimalFormat;
import java.text.DecimalFormatSymbols;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Set;

/**
 * Paleta de colores, tipografias y utilidades de formato de toda la interfaz.
 * Cambiar un valor aqui cambia el aspecto de toda la aplicacion.
 */
public final class Tema {

    private Tema() { }

    // ------------------------------ COLORES ------------------------------
    // Fondos (de mas oscuro a mas claro)
    public static final Color FONDO            = new Color(0x0B1120);
    public static final Color SUPERFICIE       = new Color(0x111827);
    public static final Color SUPERFICIE_ALTA  = new Color(0x1A2333);
    public static final Color SUPERFICIE_HOVER = new Color(0x222D40);
    public static final Color BORDE            = new Color(0x263042);

    // Textos
    public static final Color TEXTO            = new Color(0xE5E7EB);
    public static final Color TEXTO_SECUNDARIO = new Color(0x94A3B8);
    public static final Color TEXTO_TENUE      = new Color(0x64748B);

    // Acento principal (ambar) y colores de estado
    public static final Color ACENTO           = new Color(0xF59E0B);
    public static final Color ACENTO_HOVER     = new Color(0xFBBF24);
    public static final Color ACENTO_SUAVE     = new Color(0x3A2A0C);
    public static final Color EXITO            = new Color(0x059669);
    public static final Color EXITO_HOVER      = new Color(0x10B981);
    public static final Color EXITO_TEXTO      = new Color(0x34D399);
    public static final Color EXITO_SUAVE      = new Color(0x0D2E25);
    public static final Color PELIGRO          = new Color(0xE11D48);
    public static final Color PELIGRO_HOVER    = new Color(0xF43F5E);
    public static final Color PELIGRO_TEXTO    = new Color(0xFB7185);
    public static final Color INFO             = new Color(0x818CF8);

    // ---------------------------- TIPOGRAFIAS ----------------------------
    // Se usa la primera fuente instalada de cada lista (Windows, Linux o Mac)
    private static final String FUENTE_TEXTO = elegirFuente(
            "Inter", "Segoe UI", "Noto Sans", "Ubuntu", "Roboto", "DejaVu Sans", "SansSerif");
    private static final String FUENTE_MONO = elegirFuente(
            "JetBrains Mono", "Cascadia Mono", "Consolas", "Ubuntu Mono", "DejaVu Sans Mono", "Monospaced");

    public static Font fuente(int estilo, float tamano) {
        return new Font(FUENTE_TEXTO, estilo, Math.round(tamano));
    }

    public static Font fuenteMono(int estilo, float tamano) {
        return new Font(FUENTE_MONO, estilo, Math.round(tamano));
    }

    private static String elegirFuente(String... candidatas) {
        String[] instaladas = GraphicsEnvironment.getLocalGraphicsEnvironment().getAvailableFontFamilyNames();
        Set<String> disponibles = new HashSet<>(Arrays.asList(instaladas));
        for (String nombre : candidatas) {
            if (disponibles.contains(nombre)) {
                return nombre;
            }
        }
        return candidatas[candidatas.length - 1];
    }

    // ------------------------------ FORMATO ------------------------------
    private static final DecimalFormatSymbols SIMBOLOS_CO = new DecimalFormatSymbols();
    static {
        SIMBOLOS_CO.setGroupingSeparator('.');
        SIMBOLOS_CO.setDecimalSeparator(',');
    }
    private static final DecimalFormat FORMATO_ENTERO = new DecimalFormat("#,##0", SIMBOLOS_CO);
    private static final DecimalFormat FORMATO_DECIMAL = new DecimalFormat("#,##0.00", SIMBOLOS_CO);

    /** Convierte 32000 en "$ 32.000" y 35.5 en "$ 35,50". */
    public static String formatearPrecio(double valor) {
        boolean esEntero = Math.abs(valor - Math.rint(valor)) < 0.005;
        return "$ " + (esEntero ? FORMATO_ENTERO : FORMATO_DECIMAL).format(valor);
    }

    /**
     * Recibe el precio como texto (por ejemplo "32000.00" o "32000,00",
     * segun el idioma del equipo) y lo devuelve con formato de pesos.
     */
    public static String formatearPrecio(String valorTexto) {
        if (valorTexto == null) {
            return "$ 0";
        }
        String limpio = valorTexto.trim().replace("$", "").replace(" ", "");
        int ultimaComa = limpio.lastIndexOf(',');
        int ultimoPunto = limpio.lastIndexOf('.');
        if (ultimaComa > ultimoPunto) {          // formato 32.000,50
            limpio = limpio.replace(".", "").replace(',', '.');
        } else {                                 // formato 32,000.50
            limpio = limpio.replace(",", "");
        }
        try {
            return formatearPrecio(Double.parseDouble(limpio));
        } catch (NumberFormatException e) {
            return valorTexto;
        }
    }
}
