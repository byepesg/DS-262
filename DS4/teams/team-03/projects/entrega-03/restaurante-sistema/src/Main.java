import java.sql.Connection;
import java.sql.SQLException;

import controlador.LoginControlador;
import controlador.RestauranteControlador;
import bd.ConexionBD;
import bd.Rol;
import bd.Usuario;
import vista.Ventana;

public class Main {
    public static void main(String[] args) {
        // Texto suavizado (antialiasing) en toda la interfaz grafica
        System.setProperty("awt.useSystemAAFontSettings", "on");

        //PRUEBA DE CONEXION
        System.out.println("Conectando con Neon...");
        
        try {
            Connection conn = ConexionBD.obtenerConexion();
            
            if (conn != null && !conn.isClosed()) {
                System.out.println("¡ÉXITO! Conectado a PostgreSQL y tablas creadas.");
            }
        } catch (SQLException e) {
            System.err.println("Falló la conexión: " + e.getMessage());
            e.printStackTrace();
        }
        //FIN DE PRUEBA DE CONEXION xd

        //LOGIN
        LoginControlador login = new LoginControlador();
        if (!login.iniciar()) {
            return;
        }

        Usuario usuarioActual = login.getUsuarioActual();
        Rol rolActual = usuarioActual == null ? null : usuarioActual.getRol();
        boolean puedeVerMesero = rolActual != null && rolActual.tienePermiso("Mesero");
        boolean puedeVerCocina = rolActual != null && rolActual.tienePermiso("Cocina");
        boolean puedeVerEstructuras = rolActual != null && rolActual.tienePermiso("Estructuras");

        // Inicializar la interfaz gráfica 
        javax.swing.SwingUtilities.invokeLater(new Runnable() {
            @Override
            public void run() {
                
                Ventana miVentana = new Ventana(
                        puedeVerMesero, puedeVerCocina, puedeVerEstructuras);
               
                RestauranteControlador controladorPrincipal = new RestauranteControlador(
                        miVentana, puedeVerMesero, puedeVerCocina);
                miVentana.setVisible(true);
            }
        });
    }
}
