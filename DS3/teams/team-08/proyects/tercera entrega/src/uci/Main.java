package uci;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;
import javax.swing.JOptionPane;
import javax.swing.SwingUtilities;
import uci.servicio.Aplicacion;
import uci.ui.ConsolaUCI;
import uci.ui.VentanaPrincipal;

/**
 * Hospital Universitario Nacional de Colombia - Unidad de Cuidados Intensivos.
 * Sin argumentos abre la interfaz grafica; con --consola abre la version de consola.
 */
public class Main {

    public static void main(String[] args) {
        boolean consola = args.length > 0 && args[0].equals("--consola");
        Aplicacion app;
        try {
            app = Aplicacion.cargar(Path.of("data"));
        } catch (Exception e) {
            String mensaje = "No se pudo cargar la base de datos:\n" + e.getMessage();
            if (consola) {
                System.err.println(mensaje);
            } else {
                JOptionPane.showMessageDialog(null, mensaje, "Error", JOptionPane.ERROR_MESSAGE);
            }
            return;
        }
        conectarLector(app, args);
        if (consola) {
            new ConsolaUCI(app).ejecutar();
        } else {
            SwingUtilities.invokeLater(() -> {
                final uci.ui.VentanaPrincipal ventana = new VentanaPrincipal(app);
                new uci.ui.Presentacion(1800, () -> ventana.setVisible(true)).setVisible(true);
            });
        }
    }

    /**
     * Lector NFC opcional. Puerto: argumento --puerto=COM3 o linea puerto=COM3 en data/lector.properties.
     * Sin puerto, el sistema funciona igual (ingreso escribiendo el ID).
     * funcionarioConTarjeta=true (por defecto): la tarjeta basta para ingresar como funcionario;
     * false: ademas se exige la clave.
     */
    private static void conectarLector(Aplicacion app, String[] args) {
        String puerto = null;
        for (String a : args) {
            if (a.startsWith("--puerto=")) {
                puerto = a.substring("--puerto=".length()).trim();
            }
        }
        Path archivo = Path.of("data", "lector.properties");
        if (Files.exists(archivo)) {
            try (var in = Files.newBufferedReader(archivo)) {
                Properties p = new Properties();
                p.load(in);
                if (puerto == null) {
                    puerto = p.getProperty("puerto", "").trim();
                }
                app.tarjetaBastaParaFuncionario =
                        !p.getProperty("funcionarioConTarjeta", "true").trim().equalsIgnoreCase("false");
            } catch (IOException e) {
                System.err.println("No se pudo leer lector.properties: " + e.getMessage());
            }
        }
        if (puerto == null || puerto.isEmpty()) {
            return;
        }
        try {
            app.lector.conectar(puerto);
        } catch (IOException e) {
            app.lector.marcarError("Sin lector: " + e.getMessage() + ".");
            System.err.println(e.getMessage());
        }
    }
}
