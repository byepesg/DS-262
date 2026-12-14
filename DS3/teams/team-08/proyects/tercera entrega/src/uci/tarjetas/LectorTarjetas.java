package uci.tarjetas;

import java.io.BufferedReader;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;
import java.util.function.Consumer;

/**
 * Recibe las lecturas del Arduino (una linea "UID:XXXXXXXX" por tarjeta) por el puerto serie USB.
 * No usa librerias externas: configura el puerto con el comando del sistema ("mode" en Windows,
 * "stty" en Linux/macOS) y lo lee como un archivo.
 *
 * Las lecturas se entregan a:
 *   1) la "captura" pendiente, si hay una (usada para vincular una tarjeta), o
 *   2) el oyente normal (usado por la pantalla de login).
 * Los metodos de entrega se llaman desde el hilo del lector; la interfaz debe pasar a su propio hilo.
 */
public class LectorTarjetas {

    private volatile Consumer<String> oyente;
    private volatile Consumer<String> captura;
    private volatile String estado = "Sin lector (modo manual)";
    private volatile boolean conectado = false;

    public void setOyente(Consumer<String> oyente) { this.oyente = oyente; }

    public String getEstado() { return estado; }

    public boolean isConectado() { return conectado; }

    /** La proxima lectura va solo a esta captura (una vez). */
    public void pedirCaptura(Consumer<String> alLeer) { this.captura = alLeer; }

    public void cancelarCaptura() { this.captura = null; }

    /** Procesa una lectura. Tambien sirve para simular una tarjeta en pruebas. */
    public void recibir(String uid) {
        String u = RegistroTarjetas.normalizar(uid);
        if (u == null) {
            return;
        }
        Consumer<String> c = captura;
        if (c != null) {
            captura = null;
            c.accept(u);
            return;
        }
        Consumer<String> o = oyente;
        if (o != null) {
            o.accept(u);
        }
    }

    /** Extrae el UID de una linea "UID:04A3B2C1"; null si la linea es otra cosa (p. ej. "LISTO"). */
    public static String interpretar(String linea) {
        if (linea == null) {
            return null;
        }
        String l = linea.trim();
        if (!l.regionMatches(true, 0, "UID:", 0, 4)) {
            return null;
        }
        return RegistroTarjetas.normalizar(l.substring(4));
    }

    /** Puerto valido: COM1..COM99 (Windows) o /dev/ttyXXX (Linux/macOS). */
    public static boolean puertoValido(String puerto) {
        return puerto != null && (puerto.matches("(?i)COM[0-9]{1,3}") || puerto.matches("/dev/[A-Za-z0-9._-]+"));
    }

    /** Configura el puerto a 9600 baudios y empieza a escuchar en un hilo en segundo plano. */
    public void conectar(String puerto) throws IOException {
        if (!puertoValido(puerto)) {
            throw new IOException("Puerto no válido: '" + puerto + "'. Ejemplos: COM3 o /dev/ttyUSB0.");
        }
        boolean windows = System.getProperty("os.name").toLowerCase().contains("win");
        boolean mac = System.getProperty("os.name").toLowerCase().contains("mac");
        String[] cmd;
        String ruta;
        if (windows) {
            cmd = new String[] {"cmd", "/c", "mode", puerto, "BAUD=9600", "PARITY=N", "DATA=8", "STOP=1"};
            ruta = "\\\\.\\" + puerto.toUpperCase();
        } else {
            cmd = new String[] {"stty", mac ? "-f" : "-F", puerto, "9600", "raw", "-echo", "cs8", "-cstopb", "-parenb"};
            ruta = puerto;
        }
        try {
            Process p = new ProcessBuilder(cmd).redirectErrorStream(true).start();
            String salida;
            try (BufferedReader r = new BufferedReader(new InputStreamReader(p.getInputStream(), java.nio.charset.Charset.defaultCharset()))) {
                StringBuilder sb = new StringBuilder();
                String l;
                while ((l = r.readLine()) != null) {
                    if (!l.isBlank() && sb.length() < 200) sb.append(l.trim()).append(' ');
                }
                salida = sb.toString().trim();
            }
            if (!p.waitFor(5, TimeUnit.SECONDS) || p.exitValue() != 0) {
                p.destroyForcibly();
                throw new IOException("No se pudo configurar el puerto " + puerto
                        + (salida.isEmpty() ? "" : " (Windows dice: " + salida + ")")
                        + ". Cierre el Monitor Serie y el Arduino IDE, y verifique que el Arduino esté conectado");
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IOException("Configuración del puerto interrumpida.", e);
        }
        FileInputStream entrada = new FileInputStream(ruta);
        iniciarHilo(new BufferedReader(new InputStreamReader(entrada, StandardCharsets.ISO_8859_1)), puerto);
    }

    /** Escucha cualquier flujo de lineas (el puerto real, o un archivo/tuberia en pruebas). */
    public void iniciarHilo(BufferedReader lector, String nombre) {
        conectado = true;
        estado = "Lector NFC conectado (" + nombre + ")";
        Thread t = new Thread(() -> {
            try (BufferedReader r = lector) {
                String linea;
                while ((linea = r.readLine()) != null) {
                    String uid = interpretar(linea);
                    if (uid != null) {
                        recibir(uid);
                    }
                }
            } catch (IOException e) {
                // se informa abajo
            }
            conectado = false;
            estado = "Lector NFC desconectado (" + nombre + ")";
        }, "lector-nfc");
        t.setDaemon(true);
        t.start();
    }

    /** Marca un fallo de conexion para mostrarlo en pantalla. */
    public void marcarError(String mensaje) {
        conectado = false;
        estado = mensaje;
    }
}
