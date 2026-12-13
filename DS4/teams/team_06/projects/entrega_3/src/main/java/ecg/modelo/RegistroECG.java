package ecg.modelo;

import ecg.ml.estructuras.ListaEnlazada;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.stream.Collectors;

/** Registro completo: cabecera, canales y anotaciones. El resto de la aplicación solo usa esta clase. */
public class RegistroECG {

    private final String nombreRegistro;
    private final CabeceraECG cabecera;
    private final List<CanalECG> canales;
    private final List<AnotacionECG> anotaciones = new ArrayList<>();
    /**
     * Anotaciones creadas a mano por el usuario en el visor, en una lista doblemente enlazada
     * propia ({@link ListaEnlazada}) ordenada por índice de muestra. Se guardan aparte porque su
     * caso de uso es dar de alta y de baja elementos intercalados mientras se trabaja; se mezclan
     * con el resto solo al consultarlas. El resto de la aplicación las ve por {@link #getAnotaciones()}
     * como cualquier otra {@link AnotacionECG} con fuente {@link AnotacionECG#FUENTE_MANUAL}.
     */
    private final ListaEnlazada<AnotacionECG> anotacionesManuales = new ListaEnlazada<>();
    private final List<String> advertencias = new ArrayList<>();
    private Path origen;

    public RegistroECG(String nombreRegistro, CabeceraECG cabecera, List<CanalECG> canales) {
        this.nombreRegistro = nombreRegistro;
        this.cabecera = cabecera;
        this.canales = new ArrayList<>(canales);
    }

    public String getNombreRegistro() { return nombreRegistro; }
    public CabeceraECG getCabecera() { return cabecera; }
    public int getNumeroCanales() { return canales.size(); }
    public CanalECG getCanal(int indice) { return canales.get(indice); }
    public List<CanalECG> getCanales() { return Collections.unmodifiableList(canales); }
    public Path getOrigen() { return origen; }
    public void setOrigen(Path origen) { this.origen = origen; }

    public double getFrecuenciaMuestreo() { return cabecera.getFrecuenciaMuestreo(); }

    public long getNumeroMuestras() { return canales.isEmpty() ? 0 : canales.get(0).getNumeroMuestras(); }

    public double getDuracionSegundos() {
        double fs = getFrecuenciaMuestreo();
        return fs > 0 ? getNumeroMuestras() / fs : 0;
    }

    // ---- anotaciones ----

    /** Todas las anotaciones (de archivo, detección, clasificación y manuales), ordenadas por tiempo. */
    public synchronized List<AnotacionECG> getAnotaciones() {
        List<AnotacionECG> todas = new ArrayList<>(anotaciones.size() + anotacionesManuales.size());
        todas.addAll(anotaciones);
        for (AnotacionECG a : anotacionesManuales) todas.add(a);
        todas.sort((a, b) -> Long.compare(a.getIndiceMuestra(), b.getIndiceMuestra()));
        return todas;
    }

    public synchronized List<AnotacionECG> getAnotaciones(String fuente) {
        if (AnotacionECG.FUENTE_MANUAL.equals(fuente)) {
            List<AnotacionECG> manuales = new ArrayList<>(anotacionesManuales.size());
            for (AnotacionECG a : anotacionesManuales) manuales.add(a);
            return manuales;
        }
        return anotaciones.stream().filter(a -> a.getFuente().equals(fuente)).collect(Collectors.toList());
    }

    public synchronized void agregarAnotaciones(List<AnotacionECG> nuevas) {
        anotaciones.addAll(nuevas);
        anotaciones.sort((a, b) -> Long.compare(a.getIndiceMuestra(), b.getIndiceMuestra()));
    }

    /** Sustituye todas las anotaciones de una fuente (p. ej. al repetir la detección). */
    public synchronized void reemplazarAnotaciones(String fuente, List<AnotacionECG> nuevas) {
        anotaciones.removeIf(a -> a.getFuente().equals(fuente));
        agregarAnotaciones(nuevas);
    }

    // ---- anotaciones manuales (lista enlazada propia, ordenada por tiempo) ----

    /**
     * Crea una anotación manual en la posición indicada y la inserta ordenada por índice de muestra
     * en la lista enlazada. Devuelve la anotación creada (para seleccionarla en el visor).
     */
    public synchronized AnotacionECG agregarAnotacionManual(long indiceMuestra, String tipo, String descripcion) {
        AnotacionECG a = new AnotacionECG(indiceMuestra, tipo, descripcion, AnotacionECG.FUENTE_MANUAL);
        anotacionesManuales.insertarOrdenado(a, AnotacionECG::getIndiceMuestra);
        return a;
    }

    /** Borra una anotación manual. Devuelve true si estaba y se quitó (ignora las que no son manuales). */
    public synchronized boolean eliminarAnotacionManual(AnotacionECG anotacion) {
        if (anotacion == null || !AnotacionECG.FUENTE_MANUAL.equals(anotacion.getFuente())) return false;
        return anotacionesManuales.eliminar(anotacion);
    }

    public List<String> getAdvertencias() { return Collections.unmodifiableList(advertencias); }
    public void agregarAdvertencias(List<String> a) { advertencias.addAll(a); }
}
