package com.parchapp.datos;

import com.parchapp.dominio.EstadoParche;
import com.parchapp.dominio.Lugar;
import com.parchapp.dominio.Parche;
import com.parchapp.dominio.ResultadoUnion;
import com.parchapp.dominio.Ubicacion;
import com.parchapp.dominio.Usuario;
import com.parchapp.estructuras.ListaEnlazada;
import com.parchapp.estructuras.TablaHash;
import com.parchapp.servicio.CatalogoLugares;
import com.parchapp.servicio.GestorParches;
import com.parchapp.servicio.HistorialVistas;
import java.io.BufferedReader;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStreamWriter;
import java.io.Reader;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeParseException;
import java.util.Locale;

// Guarda y carga lo que cambia mientras se usa la app: la sesión (usuario y ubicación), el historial
// de vistos y todos los parches con sus participantes, lista de espera y estado.
// Los lugares y usuarios son el catálogo fijo de DatosDemo: en el archivo solo van sus id, y al cargar
// se resuelven con tablas hash (O(1) esperado por id, en vez de recorrer la lista cada vez).
//
// Formato: texto UTF-8, una línea por registro, campos separados por "|":
//   PARCHAPP|3
//   SESION|<idUsuario>|<nombreUbicacion>|<latitud>|<longitud>
//   HISTORIAL|<idLugar>,<idLugar>,...            (del más reciente al más viejo)
//   PARCHE|<id>|<idLugar>|<idCreador>|<titulo>|<fechaHora ISO>|<capacidad>|<estado>|<participantes>|<espera>
// "|", "\" y los saltos de línea dentro del título o del nombre de la ubicación se escapan con "\".
//
// Un parche se reconstruye pasando por las reglas del dominio (constructor + unirse + cancelar), así un
// archivo modificado a mano no puede dejar un parche con sobrecupo, repetidos o un estado incoherente.
public final class Almacen {

    public static final int VERSION = 3;
    private static final String CABECERA = "PARCHAPP";

    private Almacen() {
    }

    // Lo que se recupera del archivo
    public static final class Datos {
        public final GestorParches gestor;
        public final HistorialVistas historial;
        public final Usuario usuario;
        public final Ubicacion ubicacion;

        Datos(GestorParches gestor, HistorialVistas historial, Usuario usuario, Ubicacion ubicacion) {
            this.gestor = gestor;
            this.historial = historial;
            this.usuario = usuario;
            this.ubicacion = ubicacion;
        }
    }

    // El archivo existe pero no se puede usar (dañado, de otra versión o con datos que no cuadran)
    public static class ArchivoInvalido extends IOException {
        public ArchivoInvalido(String mensaje) {
            super(mensaje);
        }
    }

    // ------------------------------------------------------------------ guardar

    // O(P · c): P parches y c personas por parche (participantes + espera)
    public static void guardar(Writer salida, GestorParches gestor, HistorialVistas historial,
                               Usuario usuario, Ubicacion ubicacion) throws IOException {
        StringBuilder texto = new StringBuilder();
        texto.append(CABECERA).append('|').append(VERSION).append('\n');
        texto.append("SESION|").append(usuario.getId()).append('|').append(escapar(ubicacion.getNombre()))
                .append('|').append(numero(ubicacion.getLatitud())).append('|').append(numero(ubicacion.getLongitud()))
                .append('\n');
        texto.append("HISTORIAL|");
        boolean primero = true;
        for (Lugar lugar : historial.recientes()) {
            texto.append(primero ? "" : ",").append(lugar.getId());
            primero = false;
        }
        texto.append('\n');
        for (Parche parche : gestor.todos()) {
            texto.append("PARCHE|").append(parche.getId())
                    .append('|').append(parche.getLugar().getId())
                    .append('|').append(parche.getCreador().getId())
                    .append('|').append(escapar(parche.getTitulo()))
                    .append('|').append(parche.getFechaHora())
                    .append('|').append(parche.getCapacidad())
                    .append('|').append(parche.getEstado().name())
                    .append('|').append(ids(parche.getParticipantes()))
                    .append('|').append(ids(parche.getListaEspera()))
                    .append('\n');
        }
        salida.write(texto.toString());
        salida.flush();
    }

    // Escribe primero un archivo temporal y luego lo renombra: si la app se cierra a mitad de la
    // escritura, el archivo anterior queda intacto
    public static void guardarEnArchivo(File archivo, GestorParches gestor, HistorialVistas historial,
                                        Usuario usuario, Ubicacion ubicacion) throws IOException {
        File carpeta = archivo.getAbsoluteFile().getParentFile();
        if (carpeta != null && !carpeta.isDirectory() && !carpeta.mkdirs()) {
            throw new IOException("No se pudo crear la carpeta " + carpeta);
        }
        File temporal = new File(archivo.getPath() + ".tmp");
        try (Writer salida = new OutputStreamWriter(new FileOutputStream(temporal), StandardCharsets.UTF_8)) {
            guardar(salida, gestor, historial, usuario, ubicacion);
        }
        if (archivo.exists() && !archivo.delete()) {
            throw new IOException("No se pudo reemplazar " + archivo);
        }
        if (!temporal.renameTo(archivo)) {
            throw new IOException("No se pudo renombrar " + temporal);
        }
    }

    // ------------------------------------------------------------------ cargar

    // O(L + U + P · c²): índices de lugares y usuarios, y por cada parche c uniones que revisan
    // repetidos en su lista (c ≤ 30, así que en la práctica es lineal en el tamaño del archivo).
    public static Datos cargar(Reader entrada, CatalogoLugares catalogo, ListaEnlazada<Usuario> usuarios,
                               ListaEnlazada<Ubicacion> ubicaciones, int capacidadHistorial,
                               LocalDateTime ahora) throws IOException {
        TablaHash<String, Usuario> usuariosPorId = new TablaHash<>();
        for (Usuario usuario : usuarios) {
            usuariosPorId.poner(usuario.getId(), usuario);
        }

        BufferedReader lector = new BufferedReader(entrada);
        String linea = lector.readLine();
        if (linea == null || !linea.equals(CABECERA + "|" + VERSION)) {
            throw new ArchivoInvalido("Cabecera desconocida: " + linea);
        }

        GestorParches gestor = new GestorParches();
        HistorialVistas historial = new HistorialVistas(capacidadHistorial);
        Usuario usuario = null;
        Ubicacion ubicacion = null;
        boolean hayHistorial = false;
        int numeroLinea = 1;
        while ((linea = lector.readLine()) != null) {
            numeroLinea++;
            if (linea.isEmpty()) {
                continue;
            }
            String[] campos = dividir(linea);
            try {
                switch (campos[0]) {
                    case "SESION":
                        exigir(campos, 5, usuario == null);
                        usuario = usuario(usuariosPorId, campos[1]);
                        ubicacion = ubicacion(ubicaciones, campos[2], campos[3], campos[4]);
                        break;
                    case "HISTORIAL":
                        exigir(campos, 2, !hayHistorial);
                        cargarHistorial(historial, catalogo, campos[1]);
                        hayHistorial = true;
                        break;
                    case "PARCHE":
                        exigir(campos, 10, true);
                        gestor.restaurar(parche(campos, catalogo, usuariosPorId));
                        break;
                    default:
                        throw new ArchivoInvalido("registro desconocido " + campos[0]);
                }
            } catch (ArchivoInvalido | IllegalArgumentException | DateTimeParseException e) {
                throw new ArchivoInvalido("Línea " + numeroLinea + ": " + e.getMessage());
            }
        }
        if (usuario == null) {
            throw new ArchivoInvalido("Falta la línea SESION");
        }
        gestor.actualizarEstados(ahora);
        return new Datos(gestor, historial, usuario, ubicacion);
    }

    // null si el archivo no existe (primera vez que se abre la app)
    public static Datos cargarDeArchivo(File archivo, CatalogoLugares catalogo, ListaEnlazada<Usuario> usuarios,
                                        ListaEnlazada<Ubicacion> ubicaciones, int capacidadHistorial,
                                        LocalDateTime ahora) throws IOException {
        if (!archivo.isFile()) {
            return null;
        }
        try (Reader entrada = new InputStreamReader(new FileInputStream(archivo), StandardCharsets.UTF_8)) {
            return cargar(entrada, catalogo, usuarios, ubicaciones, capacidadHistorial, ahora);
        }
    }

    private static Parche parche(String[] c, CatalogoLugares catalogo, TablaHash<String, Usuario> usuarios)
            throws ArchivoInvalido {
        Lugar lugar = catalogo.buscarPorId(c[2]);
        if (lugar == null) {
            throw new ArchivoInvalido("lugar desconocido " + c[2]);
        }
        Usuario creador = usuario(usuarios, c[3]);
        int capacidad = Integer.parseInt(c[6]);
        EstadoParche estado = EstadoParche.valueOf(c[7]);
        // El constructor valida título, capacidad y que haya lugar, creador y fecha
        Parche parche = new Parche(c[1], lugar, creador, desescapar(c[4]), LocalDateTime.parse(c[5]), capacidad);

        String[] participantes = separarIds(c[8]);
        if (participantes.length == 0 || !participantes[0].equals(creador.getId())) {
            throw new ArchivoInvalido(c[1] + ": el primer participante debe ser quien lo creó");
        }
        for (int i = 1; i < participantes.length; i++) {
            if (parche.unirse(usuario(usuarios, participantes[i])) != ResultadoUnion.UNIDO) {
                throw new ArchivoInvalido(c[1] + ": participantes repetidos o sobrecupo");
            }
        }
        for (String id : separarIds(c[9])) {
            if (parche.unirse(usuario(usuarios, id)) != ResultadoUnion.EN_LISTA_DE_ESPERA) {
                throw new ArchivoInvalido(c[1] + ": lista de espera inválida");
            }
        }

        if (estado == EstadoParche.CANCELADO) {
            parche.cancelar(creador);
        } else if (estado == EstadoParche.FINALIZADO) {
            parche.finalizarSiYaPaso(parche.getFechaHora().plusSeconds(1));
        }
        // ABIERTO/LLENO se deducen de los cupos: si no coincide con lo guardado, el archivo no cuadra
        if (parche.getEstado() != estado) {
            throw new ArchivoInvalido(c[1] + ": estado " + estado + " no coincide con sus cupos");
        }
        return parche;
    }

    private static void cargarHistorial(HistorialVistas historial, CatalogoLugares catalogo, String campo)
            throws ArchivoInvalido {
        String[] ids = separarIds(campo);
        // Se guardó del más reciente al más viejo: se registra al revés para que quede igual
        for (int i = ids.length - 1; i >= 0; i--) {
            Lugar lugar = catalogo.buscarPorId(ids[i]);
            if (lugar == null) {
                throw new ArchivoInvalido("lugar desconocido en el historial " + ids[i]);
            }
            historial.registrarVista(lugar);
        }
    }

    private static Usuario usuario(TablaHash<String, Usuario> usuarios, String id) throws ArchivoInvalido {
        Usuario usuario = usuarios.obtener(id);
        if (usuario == null) {
            throw new ArchivoInvalido("usuario desconocido " + id);
        }
        return usuario;
    }

    // Si es una de las ubicaciones predefinidas se devuelve ese mismo objeto (la app las compara por
    // referencia); si no (coordenadas escritas a mano en la consola), se crea una nueva
    private static Ubicacion ubicacion(ListaEnlazada<Ubicacion> ubicaciones, String nombre, String latitud,
                                       String longitud) {
        String real = desescapar(nombre);
        double lat = Double.parseDouble(latitud);
        double lon = Double.parseDouble(longitud);
        for (Ubicacion u : ubicaciones) {
            if (u.getNombre().equals(real) && u.getLatitud() == lat && u.getLongitud() == lon) {
                return u;
            }
        }
        return new Ubicacion(real, lat, lon);
    }

    // ------------------------------------------------------------------ texto

    private static void exigir(String[] campos, int cantidad, boolean condicion) throws ArchivoInvalido {
        if (campos.length != cantidad) {
            throw new ArchivoInvalido(campos[0] + " debe tener " + cantidad + " campos y tiene " + campos.length);
        }
        if (!condicion) {
            throw new ArchivoInvalido(campos[0] + " está repetido");
        }
    }

    private static String ids(Iterable<Usuario> personas) {
        StringBuilder texto = new StringBuilder();
        for (Usuario persona : personas) {
            if (texto.length() > 0) {
                texto.append(',');
            }
            texto.append(persona.getId());
        }
        return texto.toString();
    }

    private static String[] separarIds(String campo) {
        return campo.isEmpty() ? new String[0] : campo.split(",", -1);
    }

    private static String numero(double valor) {
        return String.format(Locale.ROOT, "%.6f", valor);
    }

    static String escapar(String texto) {
        StringBuilder r = new StringBuilder();
        for (int i = 0; i < texto.length(); i++) {
            char c = texto.charAt(i);
            switch (c) {
                case '\\': r.append("\\\\"); break;
                case '|': r.append("\\p"); break;
                case '\n': r.append("\\n"); break;
                case '\r': r.append("\\r"); break;
                default: r.append(c);
            }
        }
        return r.toString();
    }

    static String desescapar(String texto) {
        StringBuilder r = new StringBuilder();
        for (int i = 0; i < texto.length(); i++) {
            char c = texto.charAt(i);
            if (c != '\\') {
                r.append(c);
                continue;
            }
            if (++i == texto.length()) {
                throw new IllegalArgumentException("escape incompleto al final de \"" + texto + "\"");
            }
            switch (texto.charAt(i)) {
                case '\\': r.append('\\'); break;
                case 'p': r.append('|'); break;
                case 'n': r.append('\n'); break;
                case 'r': r.append('\r'); break;
                default: throw new IllegalArgumentException("escape desconocido \\" + texto.charAt(i));
            }
        }
        return r.toString();
    }

    // Divide por "|" sin escapar (los "|" del texto se guardaron como "\p", así que split basta)
    private static String[] dividir(String linea) {
        return linea.split("\\|", -1);
    }
}
