package ecg.interfaz;

import ecg.exportacion.ConfiguracionExportacion;
import ecg.exportacion.ExportadorRegistroCompleto;
import ecg.exportacion.ExportadorVistaActual;
import ecg.exportacion.ImpresionEstandar;
import ecg.exportacion.ImpresionPersonalizada;
import ecg.lectura.CargadorRegistro;
import ecg.ml.ServicioClasificacion;
import ecg.modelo.AnotacionECG;
import ecg.modelo.ConfiguracionVista;
import ecg.modelo.RegistroECG;
import ecg.modelo.ResultadoDeteccion;
import ecg.procesamiento.AnalizadorECG;
import ecg.procesamiento.DetectorPanTompkins;
import ecg.rendimiento.GeneradorInformePDF;
import ecg.rendimiento.MonitorRendimiento;
import ecg.rendimiento.RegistroMetricas;
import ecg.rendimiento.ResultadoRendimiento;
import ecg.visualizacion.GestoresVista;
import ecg.visualizacion.RenderizadorECG;

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Callable;

/**
 * Coordina las acciones del usuario: los paneles piden cambios aquí, el controlador modifica la
 * {@link ConfiguracionVista} (nunca los datos del registro) y avisa a los oyentes para que se repinten.
 */
public class ControladorECG {

    private final RegistroMetricas registroMetricas = new RegistroMetricas();
    private final MonitorRendimiento monitor = new MonitorRendimiento(registroMetricas);
    private final CargadorRegistro cargador = new CargadorRegistro();
    private final AnalizadorECG analizador = new AnalizadorECG(new DetectorPanTompkins());
    private final ServicioClasificacion clasificador = new ServicioClasificacion();
    private final ImpresionEstandar impresionEstandar = new ImpresionEstandar();
    private final ImpresionPersonalizada impresionPersonalizada = new ImpresionPersonalizada();
    private final ExportadorVistaActual exportadorVista = new ExportadorVistaActual();
    private final ExportadorRegistroCompleto exportadorCompleto = new ExportadorRegistroCompleto();
    private final RenderizadorECG renderizador = new RenderizadorECG();
    private final List<Runnable> oyentes = new ArrayList<>();

    private RegistroECG registro;
    private ConfiguracionVista config;
    private GestoresVista gestores;
    private ServicioClasificacion.ResultadoClasificacion ultimaClasificacion;

    // ---------------- estado ----------------

    public RegistroECG getRegistro() { return registro; }
    public ConfiguracionVista getConfiguracion() { return config; }
    public GestoresVista getGestores() { return gestores; }
    public RegistroMetricas getRegistroMetricas() { return registroMetricas; }
    public MonitorRendimiento getMonitor() { return monitor; }
    public RenderizadorECG getRenderizador() { return renderizador; }
    public boolean hayRegistro() { return registro != null; }

    public void addOyente(Runnable r) { oyentes.add(r); }
    public void removeOyente(Runnable r) { oyentes.remove(r); }

    /** Avisa a los oyentes siempre desde el hilo de Swing (la carga puede ocurrir en un hilo de fondo). */
    public void notificarCambio() {
        Runnable aviso = () -> new ArrayList<>(oyentes).forEach(Runnable::run);
        if (java.awt.GraphicsEnvironment.isHeadless() || javax.swing.SwingUtilities.isEventDispatchThread()) aviso.run();
        else javax.swing.SwingUtilities.invokeLater(aviso);
    }

    // ---------------- carga y análisis ----------------

    /** Carga un registro midiendo cada fase. Puede ejecutarse fuera del hilo de Swing. */
    public RegistroECG cargarRegistro(Path archivoHea) throws IOException {
        cargador.setMonitor(monitor);
        try {
            RegistroECG r = medir("Cargar registro", () -> cargador.cargarRegistro(archivoHea));
            establecerRegistro(r);
            return r;
        } finally {
            cargador.setMonitor(null);
        }
    }

    public void establecerRegistro(RegistroECG r) {
        this.registro = r;
        this.config = ConfiguracionVista.paraRegistro(r);
        this.gestores = new GestoresVista(r, config, renderizador);
        registroMetricas.setInformacionRegistro(r);
        notificarCambio();
    }

    public ResultadoDeteccion analizarRegistro() throws IOException {
        exigirRegistro();
        ResultadoDeteccion r = medir("Analizar QRS", () -> analizador.analizarRegistro(registro));
        notificarCambio();
        return r;
    }

    // ---------------- clasificación de latidos (Random Forest) ----------------

    public ServicioClasificacion getClasificador() { return clasificador; }
    public boolean hayModeloRF() { return clasificador.hayModelo(); }

    /** Carga un modelo RF guardado en disco si existe; devuelve true si se cargó. */
    public boolean cargarModeloRF(ServicioClasificacion.Config cfg) throws IOException {
        boolean cargado = clasificador.cargarModelo(cfg.modelo);
        if (cargado) notificarCambio();
        return cargado;
    }

    /**
     * Garantiza que haya un modelo RF disponible: si no hay uno en memoria, intenta cargar el guardado
     * en disco (con la configuración por defecto). Devuelve true si tras esto hay modelo.
     */
    public boolean asegurarModeloRF() throws IOException {
        if (clasificador.hayModelo()) return true;
        return cargarModeloRF(new ServicioClasificacion.Config());
    }

    /** Entrena el Random Forest con DS1 (operación pesada; llamar fuera del EDT). */
    public String entrenarModeloRF(ServicioClasificacion.Config cfg,
                                   java.util.function.DoubleConsumer progreso) throws IOException {
        return medir("Entrenar Random Forest", () -> clasificador.entrenar(cfg, progreso));
    }

    /**
     * Clasifica los latidos del registro abierto con el Random Forest, sobre TODAS las derivaciones
     * (voto blando entre canales). Toma las posiciones de latido de, en orden de preferencia:
     * anotaciones de referencia (.atr), detecciones del algoritmo o, si no hay ninguna, ejecuta la
     * detección automática. Opcionalmente publica las clases como anotaciones para el visor.
     *
     * @param dibujarEnVisor si es true, añade las clases como anotaciones de clasificación al registro
     */
    public ServicioClasificacion.ResultadoClasificacion clasificarRegistroActual(boolean dibujarEnVisor)
            throws IOException {
        exigirRegistro();
        if (!clasificador.hayModelo()) {
            throw new IllegalStateException("Primero entrena el Random Forest (botón «Entrenar modelo»).");
        }
        ServicioClasificacion.ResultadoClasificacion resultado = medir("Clasificar latidos (RF)", () -> {
            int[] posiciones = posicionesLatidos();
            if (posiciones.length == 0) {
                throw new IllegalStateException("No hay latidos que clasificar en el registro.");
            }
            return clasificador.clasificar(registro, posiciones, true);   // las 12 derivaciones
        });
        this.ultimaClasificacion = resultado;
        if (dibujarEnVisor) {
            List<AnotacionECG> marcas = new ArrayList<>(resultado.latidos.size());
            for (ServicioClasificacion.LatidoClasificado l : resultado.latidos) {
                marcas.add(new AnotacionECG(l.indiceMuestra, l.etiqueta(),
                        "RF: " + l.etiqueta() + String.format(" (%.0f%%)", 100 * l.probabilidadMaxima()),
                        AnotacionECG.FUENTE_CLASIFICACION));
            }
            registro.reemplazarAnotaciones(AnotacionECG.FUENTE_CLASIFICACION, marcas);
            if (config != null) config.setMostrarClasificacion(true);
            notificarCambio();
        }
        return resultado;
    }

    /** Última clasificación del RF en esta sesión (para incluirla en el informe); null si no hubo. */
    public ServicioClasificacion.ResultadoClasificacion getUltimaClasificacion() { return ultimaClasificacion; }

    /**
     * Cuenta los latidos del registro por su tipo (símbolo WFDB: N, L, R, V, A, ...) usando una tabla
     * hash propia con encadenamiento ({@link ecg.ml.estructuras.MapaHash}). Toma las anotaciones de
     * referencia si las hay; si no, las detecciones del algoritmo; si tampoco, las manuales. Devuelve
     * un texto ordenado por frecuencia descendente, p. ej. {@code "N=2239  V=7  A=2"}. Cadena vacía si
     * no hay latidos anotados.
     */
    public String conteoTiposLatido() {
        exigirRegistro();
        List<AnotacionECG> fuente = registro.getAnotaciones(AnotacionECG.FUENTE_REFERENCIA);
        if (fuente.isEmpty()) fuente = registro.getAnotaciones(AnotacionECG.FUENTE_ALGORITMO);
        if (fuente.isEmpty()) fuente = registro.getAnotaciones(AnotacionECG.FUENTE_MANUAL);

        ecg.ml.estructuras.MapaHash<String, Integer> conteo = new ecg.ml.estructuras.MapaHash<>();
        int total = 0;
        for (AnotacionECG a : fuente) {
            if (!a.esLatido()) continue;
            String tipo = (a.getTipo() == null || a.getTipo().isEmpty()) ? "?" : a.getTipo();
            conteo.sumar(tipo, 1);
            total++;
        }
        if (total == 0) return "";

        // Ordenar por frecuencia descendente para mostrarlo (el mapa no garantiza orden).
        List<String> tipos = new ArrayList<>();
        for (String k : conteo.claves()) tipos.add(k);
        tipos.sort((x, y) -> Integer.compare(conteo.get(y), conteo.get(x)));
        StringBuilder sb = new StringBuilder();
        for (String t : tipos) sb.append(t).append('=').append(conteo.get(t)).append("  ");
        return sb.toString().trim();
    }

    /** Posiciones de latido disponibles (referencia &gt; algoritmo &gt; detección nueva), ordenadas. */
    private int[] posicionesLatidos() {
        List<AnotacionECG> ref = registro.getAnotaciones(AnotacionECG.FUENTE_REFERENCIA);
        List<Long> fuente = new ArrayList<>();
        for (AnotacionECG a : ref) if (a.esLatido()) fuente.add(a.getIndiceMuestra());
        if (fuente.isEmpty()) {
            for (AnotacionECG a : registro.getAnotaciones(AnotacionECG.FUENTE_ALGORITMO)) {
                fuente.add(a.getIndiceMuestra());
            }
        }
        if (fuente.isEmpty()) {
            fuente = analizador.analizarRegistro(registro).getIndicesDetectados();
        }
        java.util.Collections.sort(fuente);
        int[] pos = new int[fuente.size()];
        for (int i = 0; i < pos.length; i++) pos[i] = (int) (long) fuente.get(i);
        return pos;
    }

    /**
     * Árbol de parentesco entre las derivaciones del registro: construye el grafo de derivaciones
     * (peso = 1 − |correlación| entre canales) y devuelve su árbol de expansión mínima (Kruskal) ya
     * formateado como texto. Requiere al menos 2 derivaciones.
     */
    public String arbolDerivaciones() throws IOException {
        exigirRegistro();
        if (registro.getNumeroCanales() < 2) {
            throw new IllegalStateException("El registro tiene una sola derivación: no hay parentesco que mostrar.");
        }
        return medir("Árbol de derivaciones (MST)", () -> ecg.ml.GrafoDerivaciones.resumen(registro));
    }

    // ---------------- acciones de visualización ----------------

    public void seleccionarCanal(int i, boolean visible) {
        if (visible) gestores.canales.seleccionarCanal(i); else gestores.canales.deseleccionarCanal(i);
        notificarCambio();
    }

    public void seleccionarTodosLosCanales() { gestores.canales.seleccionarTodos(); notificarCambio(); }
    public void limpiarSeleccionDeCanales() { gestores.canales.limpiarSeleccion(); notificarCambio(); }
    public void establecerDistribucion(String d) { config.setDistribucion(d); notificarCambio(); }
    public void zoomHorizontal(double f) { gestores.zoom.zoomHorizontal(f); notificarCambio(); }
    public void zoomVertical(double f) { gestores.zoom.zoomVertical(f); notificarCambio(); }
    public void restablecerZoom() { gestores.zoom.restablecerZoom(); notificarCambio(); }
    public void desplazarAdelante() { gestores.desplazamiento.desplazarAdelante(); notificarCambio(); }
    public void desplazarAtras() { gestores.desplazamiento.desplazarAtras(); notificarCambio(); }
    public void desplazarA(double t) { gestores.desplazamiento.desplazarA(t); notificarCambio(); }
    public void establecerVentana(double inicio, double fin) {
        double dur = Math.max(0.1, Math.min(fin - inicio, registro.getDuracionSegundos()));
        gestores.desplazamiento.desplazarA(inicio);
        config.setTiempoFin(config.getTiempoInicio() + dur);
        gestores.desplazamiento.desplazarA(config.getTiempoInicio());
        notificarCambio();
    }
    public void mostrarAnotaciones(boolean v) { gestores.anotaciones.mostrarAnotaciones(v); notificarCambio(); }
    public void mostrarDetecciones(boolean v) { gestores.anotaciones.mostrarDetecciones(v); notificarCambio(); }
    public void mostrarClasificacion(boolean v) { gestores.anotaciones.mostrarClasificacion(v); notificarCambio(); }
    public void mostrarCuadricula(boolean v) { config.setMostrarCuadricula(v); notificarCambio(); }
    public void mostrarCursor(boolean v) { config.setMostrarCursor(v); notificarCambio(); }
    public void limpiarIntervalo() { gestores.intervalo.limpiarSeleccion(); notificarCambio(); }

    // ---------------- exportación (todas medidas como «Exportar PNG») ----------------

    public void exportarEstandar(Path destino, double inicio, double duracion) throws IOException {
        exigirRegistro();
        medir("Exportar PNG", () -> {
            impresionEstandar.guardar(impresionEstandar.generar(registro, inicio, duracion), destino);
            return null;
        });
    }

    public void exportarPersonalizada(Path destino, ConfiguracionVista vista, ConfiguracionExportacion opciones)
            throws IOException {
        exigirRegistro();
        medir("Exportar PNG", () -> {
            impresionPersonalizada.guardar(impresionPersonalizada.generar(registro, vista, opciones), destino);
            return null;
        });
    }

    public void exportarVistaActual(Path destino, int ancho, int alto) throws IOException {
        exigirRegistro();
        medir("Exportar PNG", () -> {
            exportadorVista.exportar(registro, config, ancho, alto, destino);
            return null;
        });
    }

    public List<Path> exportarRegistroCompleto(Path directorio, double segundosPorPagina) throws IOException {
        exigirRegistro();
        return medir("Exportar PNG", () -> exportadorCompleto.exportar(registro, 0, 0, segundosPorPagina, directorio));
    }

    /** Renderiza una imagen de la vista actual solo para medir el coste de dibujo. */
    public BufferedImage renderizarPrueba(int ancho, int alto) throws IOException {
        exigirRegistro();
        return medir("Renderizar ECG", () -> exportadorVista.generar(registro, config, ancho, alto));
    }

    // ---------------- rendimiento ----------------

    /**
     * Consolida las mediciones acumuladas, genera el informe PDF y empieza una ejecución nueva.
     * El coste del propio PDF se mide después y queda en la ejecución siguiente.
     */
    public ResultadoRendimiento finalizarYGenerarInforme(Path destino, String observaciones) throws IOException {
        ResultadoRendimiento r = registroMetricas.cerrarEjecucion(observaciones);
        r.setResumenClasificacion(resumenClasificacionTexto());
        medir("Generar informe PDF", () -> {
            new GeneradorInformePDF().generarInforme(r, destino);
            return null;
        });
        return r;
    }

    /** Texto preformateado del resultado del RF para el informe PDF; vacío si no hubo clasificación. */
    private String resumenClasificacionTexto() {
        ServicioClasificacion.ResultadoClasificacion r = ultimaClasificacion;
        if (r == null) return "";
        StringBuilder sb = new StringBuilder();
        sb.append("Canal(es) usado(s): ").append(r.canalUsado).append('\n');
        sb.append("Latidos clasificados: ").append(r.latidos.size());
        if (r.sinVentana > 0) sb.append("   (descartados por ventana incompleta: ").append(r.sinVentana).append(')');
        sb.append('\n');

        int[] conteo = new int[ecg.ml.Datos.CLASES.length];
        for (ServicioClasificacion.LatidoClasificado l : r.latidos) conteo[l.clase]++;
        sb.append("Reparto por clase predicha: ");
        for (int c = 0; c < conteo.length; c++) {
            sb.append(ecg.ml.Datos.CLASES[c]).append('=').append(conteo[c]).append("  ");
        }
        sb.append('\n').append('\n');

        if (r.tieneReferencia()) {
            sb.append("Acierto frente a las anotaciones de referencia (.atr):\n");
            sb.append(ecg.ml.Metricas.reporte(r.matrizConfusion));
        } else {
            sb.append("El registro no tiene anotaciones de referencia (.atr): no se calculan métricas de acierto.");
        }
        return sb.toString();
    }

    // ---------------- auxiliares ----------------

    private void exigirRegistro() {
        if (registro == null) throw new IllegalStateException("No hay ningún registro cargado");
    }

    private <T> T medir(String operacion, Callable<T> accion) throws IOException {
        try {
            return monitor.medir(operacion, accion);
        } catch (IOException | RuntimeException e) {
            throw e;
        } catch (Exception e) {
            throw new IOException(e);
        }
    }
}
