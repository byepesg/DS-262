package com.parchapp.consola;

import com.parchapp.datos.Almacen;
import com.parchapp.datos.DatosDemo;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.dominio.Usuario;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.servicio.CatalogoLugares;
import com.parchapp.servicio.GestorParches;
import com.parchapp.servicio.HistorialVistas;
import com.parchapp.servicio.RutaDelDia;
import java.io.File;
import java.io.IOException;
import java.time.LocalDateTime;

// Estado de la aplicación mientras está abierta. Todas las vistas comparten esta misma sesión.
// Si existe el archivo de datos se continúa donde se quedó; si no, se arranca con los datos de demostración.
// La ruta del día no se guarda: es un plan de ese momento.
class Sesion {

    static final int CAPACIDAD_HISTORIAL = 10;

    final CatalogoLugares catalogo = new CatalogoLugares(DatosDemo.lugares());
    final RutaDelDia ruta = new RutaDelDia();
    final ListaEnlazada<Usuario> usuarios = DatosDemo.usuarios();
    final ListaEnlazada<Ubicacion> ubicaciones = DatosDemo.ubicaciones();
    final GestorParches gestor;
    final HistorialVistas historial;

    Usuario usuario;
    Ubicacion ubicacion;

    private final File archivo;
    // Qué pasó al abrir: "nuevo", "cargado" o el mensaje de error si el archivo estaba dañado
    final String origen;

    // archivo: dónde guardar; null para no guardar nada (pruebas o --sin-guardar)
    Sesion(File archivo) {
        this.archivo = archivo;
        Almacen.Datos guardado = null;
        String resultado = "nuevo";
        if (archivo != null) {
            try {
                guardado = Almacen.cargarDeArchivo(archivo, catalogo, usuarios, ubicaciones,
                        CAPACIDAD_HISTORIAL, LocalDateTime.now());
                if (guardado != null) {
                    resultado = "cargado";
                }
            } catch (IOException e) {
                resultado = e.getMessage();
                File apartado = new File(archivo.getPath() + ".danado");
                archivo.renameTo(apartado);
            }
        }
        origen = resultado;
        if (guardado != null) {
            gestor = guardado.gestor;
            historial = guardado.historial;
            usuario = guardado.usuario;
            ubicacion = guardado.ubicacion;
        } else {
            gestor = new GestorParches();
            DatosDemo.crearParches(gestor, catalogo, usuarios, LocalDateTime.now());
            historial = new HistorialVistas(CAPACIDAD_HISTORIAL);
            ubicacion = ubicaciones.obtenerPrimero();
        }
    }

    boolean fueCargada() {
        return origen.equals("cargado");
    }

    // Devuelve null si se guardó bien, o el mensaje de error
    String guardar() {
        if (archivo == null || usuario == null) {
            return null;
        }
        try {
            Almacen.guardarEnArchivo(archivo, gestor, historial, usuario, ubicacion);
            return null;
        } catch (IOException e) {
            return e.getMessage();
        }
    }

    File getArchivo() {
        return archivo;
    }

    // Lo que se muestra a la derecha del encabezado
    String resumen() {
        return usuario.getNombre() + " · " + ubicacion.getNombre();
    }
}
