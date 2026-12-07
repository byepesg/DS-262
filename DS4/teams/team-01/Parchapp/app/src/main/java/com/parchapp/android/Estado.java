package com.parchapp.android;

import android.util.Log;
import com.parchapp.datos.Almacen;
import com.parchapp.datos.DatosDemo;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.dominio.Usuario;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.servicio.CatalogoLugares;
import com.parchapp.servicio.GestorParches;
import com.parchapp.servicio.HistorialVistas;
import java.io.File;
import java.io.IOException;
import java.time.LocalDateTime;

// Lo que la app tiene en memoria, compartido por todas las pantallas (como Sesion en la consola).
// Se carga del archivo al abrir la app y se guarda cada vez que una pantalla pasa a segundo plano
// (ParchappApp). Si no hay archivo, o está dañado, se arranca con los datos de demostración.
final class Estado {

    private static final String ETIQUETA_LOG = "Parchapp";
    private static final int CAPACIDAD_HISTORIAL = 10;

    private static Estado instancia;
    private static File archivo;

    final CatalogoLugares catalogo;
    final GestorParches gestor;
    final ListaEnlazada<Usuario> usuarios;
    final ListaEnlazada<Ubicacion> ubicaciones;
    final HistorialVistas historial;
    Usuario usuario;
    Ubicacion ubicacion;

    private Estado() {
        catalogo = new CatalogoLugares(DatosDemo.lugares());
        usuarios = DatosDemo.usuarios();
        ubicaciones = DatosDemo.ubicaciones();

        Almacen.Datos guardado = leerArchivo();
        if (guardado != null) {
            gestor = guardado.gestor;
            historial = guardado.historial;
            usuario = guardado.usuario;
            ubicacion = guardado.ubicacion;
        } else {
            gestor = new GestorParches();
            DatosDemo.crearParches(gestor, catalogo, usuarios, ahora());
            historial = new HistorialVistas(CAPACIDAD_HISTORIAL);
            usuario = usuarios.obtener(2);
            ubicacion = ubicaciones.obtenerPrimero();
        }
    }

    private Almacen.Datos leerArchivo() {
        if (archivo == null) {
            return null;
        }
        try {
            return Almacen.cargarDeArchivo(archivo, catalogo, usuarios, ubicaciones, CAPACIDAD_HISTORIAL, ahora());
        } catch (IOException e) {
            // Archivo dañado: se aparta (para poder revisarlo) y se sigue con los datos de demostración
            Log.w(ETIQUETA_LOG, "No se pudo leer " + archivo + ": " + e.getMessage());
            File apartado = new File(archivo.getPath() + ".danado");
            if (!archivo.renameTo(apartado)) {
                Log.w(ETIQUETA_LOG, "Tampoco se pudo apartar el archivo dañado");
            }
            return null;
        }
    }

    // Lo llama ParchappApp al crear el proceso, antes de cualquier pantalla
    static synchronized void iniciar(File archivoDatos) {
        archivo = archivoDatos;
    }

    static synchronized Estado get() {
        if (instancia == null) {
            instancia = new Estado();
        }
        return instancia;
    }

    // Si todavía no se ha creado el estado no hay nada que guardar
    static synchronized void guardarSiHayCambios() {
        if (instancia == null || archivo == null) {
            return;
        }
        try {
            Almacen.guardarEnArchivo(archivo, instancia.gestor, instancia.historial, instancia.usuario,
                    instancia.ubicacion);
        } catch (IOException e) {
            Log.w(ETIQUETA_LOG, "No se pudo guardar: " + e.getMessage());
        }
    }

    // Vuelve a los datos de demostración (botón en Perfil)
    static synchronized void reiniciar() {
        if (archivo != null && archivo.exists() && !archivo.delete()) {
            Log.w(ETIQUETA_LOG, "No se pudo borrar " + archivo);
        }
        File archivoActual = archivo;
        archivo = null;          // para que el constructor no lea el archivo viejo
        instancia = new Estado();
        archivo = archivoActual;
        guardarSiHayCambios();
    }

    static LocalDateTime ahora() {
        return LocalDateTime.now();
    }
}
