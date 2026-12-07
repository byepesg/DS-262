package com.parchapp.pruebas;

import static com.parchapp.pruebas.MiniTest.caso;
import static com.parchapp.pruebas.MiniTest.grupo;
import static com.parchapp.pruebas.MiniTest.iguales;
import static com.parchapp.pruebas.MiniTest.verificar;

import com.parchapp.datos.Almacen;
import com.parchapp.datos.DatosDemo;
import com.parchapp.dominio.EstadoParche;
import com.parchapp.dominio.Lugar;
import com.parchapp.dominio.Parche;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.dominio.Usuario;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.servicio.CatalogoLugares;
import com.parchapp.servicio.GestorParches;
import com.parchapp.servicio.HistorialVistas;
import java.io.File;
import java.io.IOException;
import java.io.StringReader;
import java.io.StringWriter;
import java.io.UncheckedIOException;
import java.time.LocalDateTime;

final class PruebasPersistencia {

    private static final LocalDateTime AHORA = PruebasParches.AHORA;
    private static final CatalogoLugares CATALOGO = new CatalogoLugares(DatosDemo.lugares());
    private static final ListaEnlazada<Usuario> USUARIOS = DatosDemo.usuarios();
    private static final ListaEnlazada<Ubicacion> UBICACIONES = DatosDemo.ubicaciones();

    private static String guardar(GestorParches gestor, HistorialVistas historial, Usuario usuario, Ubicacion ubicacion) {
        try {
            StringWriter salida = new StringWriter();
            Almacen.guardar(salida, gestor, historial, usuario, ubicacion);
            return salida.toString();
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static Almacen.Datos cargar(String texto, LocalDateTime ahora) throws IOException {
        return Almacen.cargar(new StringReader(texto), CATALOGO, USUARIOS, UBICACIONES, 10, ahora);
    }

    private static Almacen.Datos cargarSinError(String texto) {
        try {
            return cargar(texto, AHORA);
        } catch (IOException e) {
            throw new AssertionError("no deberia fallar: " + e.getMessage());
        }
    }

    // El archivo debe ser rechazado con ArchivoInvalido (no con otra excepción ni cargando basura)
    private static void rechaza(String texto) {
        try {
            cargar(texto, AHORA);
        } catch (Almacen.ArchivoInvalido esperado) {
            return;
        } catch (Throwable otro) {
            throw new AssertionError("se esperaba ArchivoInvalido pero se lanzo " + otro);
        }
        throw new AssertionError("se esperaba ArchivoInvalido y el archivo se cargo");
    }

    private static String nombres(Iterable<Usuario> personas) {
        StringBuilder texto = new StringBuilder();
        for (Usuario u : personas) {
            texto.append(u.getId()).append(' ');
        }
        return texto.toString();
    }

    static void ejecutar() {
        grupo("Persistencia (Almacen)");

        caso("ida y vuelta: los 49 parches, el historial y la sesion quedan iguales", () -> {
            GestorParches gestor = new GestorParches();
            DatosDemo.crearParches(gestor, CATALOGO, USUARIOS, AHORA);
            gestor.buscarPorId("PCH-004").cancelar(USUARIOS.obtener(1)); // Santiago cancela su picnic
            HistorialVistas historial = new HistorialVistas(10);
            historial.registrarVista(CATALOGO.buscarPorId("P05"));
            historial.registrarVista(CATALOGO.buscarPorId("P01"));
            historial.registrarVista(CATALOGO.buscarPorId("P33"));
            Ubicacion chapinero = UBICACIONES.obtener(1);

            Almacen.Datos d = cargarSinError(guardar(gestor, historial, USUARIOS.obtener(4), chapinero));

            iguales(gestor.cantidad(), d.gestor.cantidad());
            for (Parche original : gestor.todos()) {
                Parche copia = d.gestor.buscarPorId(original.getId());
                verificar(copia != null, "falta " + original.getId());
                iguales(original.getLugar(), copia.getLugar());
                iguales(original.getCreador(), copia.getCreador());
                iguales(original.getTitulo(), copia.getTitulo());
                iguales(original.getFechaHora(), copia.getFechaHora());
                iguales(original.getCapacidad(), copia.getCapacidad());
                iguales(original.getEstado(), copia.getEstado());
                iguales(nombres(original.getParticipantes()), nombres(copia.getParticipantes()));
                iguales(nombres(original.getListaEspera()), nombres(copia.getListaEspera()));
                verificar(copia.estructurasValidas(), "estructuras de " + copia.getId());
            }
            iguales(EstadoParche.CANCELADO, d.gestor.buscarPorId("PCH-004").getEstado());
            iguales("P33 P01 P05 ", idsLugares(d.historial.recientes()));
            iguales("U5", d.usuario.getId());
            verificar(d.ubicacion == chapinero, "la ubicacion predefinida debe ser el mismo objeto");
            verificar(d.gestor.invariantesValidos(), "lista e indice de parches");
        });

        caso("despues de cargar, el siguiente parche nuevo no repite id", () -> {
            GestorParches gestor = new GestorParches();
            DatosDemo.crearParches(gestor, CATALOGO, USUARIOS, AHORA);
            Almacen.Datos d = cargarSinError(guardar(gestor, new HistorialVistas(10), USUARIOS.obtener(0), UBICACIONES.obtener(0)));
            Parche nuevo = d.gestor.crear(USUARIOS.obtener(0), CATALOGO.buscarPorId("P01"), "Otro plan",
                    AHORA.plusDays(1), 4, AHORA);
            iguales("PCH-050", nuevo.getId());
        });

        caso("titulo con |, \\ y ubicacion escrita a mano sobreviven al guardar", () -> {
            GestorParches gestor = new GestorParches();
            gestor.crear(USUARIOS.obtener(0), CATALOGO.buscarPorId("P01"), "Plan A|B \\ ya", AHORA.plusDays(1), 3, AHORA);
            Ubicacion propia = new Ubicacion("Punto 4.6000, -74.0800", 4.6, -74.08);
            Almacen.Datos d = cargarSinError(guardar(gestor, new HistorialVistas(10), USUARIOS.obtener(0), propia));
            iguales("Plan A|B \\ ya", d.gestor.buscarPorId("PCH-001").getTitulo());
            iguales("Punto 4.6000, -74.0800", d.ubicacion.getNombre());
            iguales(4.6, d.ubicacion.getLatitud());
        });

        caso("un parche guardado abierto cuya fecha ya paso queda finalizado al cargar", () -> {
            GestorParches gestor = new GestorParches();
            gestor.crear(USUARIOS.obtener(0), CATALOGO.buscarPorId("P01"), "Ayer", AHORA.plusHours(2), 3, AHORA);
            String texto = guardar(gestor, new HistorialVistas(10), USUARIOS.obtener(0), UBICACIONES.obtener(0));
            try {
                Almacen.Datos d = cargar(texto, AHORA.plusDays(1));
                iguales(EstadoParche.FINALIZADO, d.gestor.buscarPorId("PCH-001").getEstado());
            } catch (IOException e) {
                throw new AssertionError(e);
            }
        });

        String sesion = "SESION|U1|Universidad Nacional|4.635700|-74.082900\nHISTORIAL|\n";
        String fecha = "2026-10-20T14:00";

        caso("archivos daniados se rechazan con ArchivoInvalido", () -> {
            rechaza("");
            rechaza("PARCHAPP|2\n" + sesion);                                 // otra version
            rechaza("PARCHAPP|3\nHISTORIAL|\n");                              // falta la sesion
            rechaza("PARCHAPP|3\n" + sesion + "SESION|U1|x|0|0\n");           // sesion repetida
            rechaza("PARCHAPP|3\n" + sesion + "COSA|1\n");                    // registro desconocido
            rechaza("PARCHAPP|3\nSESION|U99|Universidad Nacional|4.6|-74.0\n"); // usuario que no existe
            rechaza("PARCHAPP|3\n" + sesion.replace("HISTORIAL|", "HISTORIAL|P999"));
            rechaza("PARCHAPP|3\n" + sesion + "PARCHE|PCH-001|P01|U1|Plan|ayer|3|ABIERTO|U1|\n"); // fecha
            rechaza("PARCHAPP|3\n" + sesion + "PARCHE|PCH-001|P01|U1|Plan|" + fecha + "|3|ABIERTO|U1\n"); // campos
        });

        caso("un archivo editado a mano no puede romper las reglas del parche", () -> {
            String base = "PARCHAPP|3\n" + sesion + "PARCHE|PCH-001|P01|U1|Plan|" + fecha + "|";
            rechaza(base + "2|LLENO|U1,U2,U3|\n");          // sobrecupo
            rechaza(base + "3|ABIERTO|U1,U2,U2|\n");        // participante repetido
            rechaza(base + "3|ABIERTO|U2,U1|\n");           // el creador no es el primero
            rechaza(base + "3|LLENO|U1|\n");                // estado que no coincide con los cupos
            rechaza(base + "2|ABIERTO|U1|U3\n");            // fila de espera con cupos libres
            rechaza(base + "1|ABIERTO|U1|\n");              // capacidad por debajo del minimo
            rechaza(base + "3|ABIERTO|U1|\n" + "PARCHE|PCH-001|P01|U1|Otro|" + fecha + "|3|ABIERTO|U1|\n"); // id repetido
        });

        caso("guardarEnArchivo y cargarDeArchivo: sin archivo da null y no deja temporales", () -> {
            try {
                File carpeta = new File(System.getProperty("java.io.tmpdir"), "parchapp-prueba-" + System.nanoTime());
                File archivo = new File(carpeta, "datos.txt");
                iguales(null, Almacen.cargarDeArchivo(archivo, CATALOGO, USUARIOS, UBICACIONES, 10, AHORA));
                GestorParches gestor = new GestorParches();
                DatosDemo.crearParches(gestor, CATALOGO, USUARIOS, AHORA);
                Almacen.guardarEnArchivo(archivo, gestor, new HistorialVistas(10), USUARIOS.obtener(2), UBICACIONES.obtener(0));
                Almacen.guardarEnArchivo(archivo, gestor, new HistorialVistas(10), USUARIOS.obtener(2), UBICACIONES.obtener(0));
                Almacen.Datos d = Almacen.cargarDeArchivo(archivo, CATALOGO, USUARIOS, UBICACIONES, 10, AHORA);
                iguales(gestor.cantidad(), d.gestor.cantidad());
                verificar(!new File(archivo.getPath() + ".tmp").exists(), "quedo el temporal");
                archivo.delete();
                carpeta.delete();
            } catch (IOException e) {
                throw new AssertionError(e);
            }
        });
    }

    private static String idsLugares(Iterable<Lugar> lugares) {
        StringBuilder texto = new StringBuilder();
        for (Lugar l : lugares) {
            texto.append(l.getId()).append(' ');
        }
        return texto.toString();
    }
}
