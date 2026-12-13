package ecg.visualizacion;

import ecg.modelo.AnotacionECG;
import ecg.modelo.ConfiguracionVista;
import ecg.modelo.RegistroECG;

/** Visibilidad y selección de anotaciones. */
public class GestorAnotaciones {

    private final RegistroECG registro;
    private final ConfiguracionVista c;

    public GestorAnotaciones(RegistroECG registro, ConfiguracionVista c) { this.registro = registro; this.c = c; }

    public void mostrarAnotaciones(boolean visible) { c.setMostrarAnotaciones(visible); }

    public void mostrarDetecciones(boolean visible) { c.setMostrarDetecciones(visible); }

    public void mostrarClasificacion(boolean visible) { c.setMostrarClasificacion(visible); }

    public void seleccionarAnotacion(AnotacionECG anotacion) { c.setAnotacionSeleccionada(anotacion); }

    /**
     * Crea una anotación manual en el instante indicado (segundos), la inserta en la lista enlazada
     * del registro, la deja seleccionada y asegura que las anotaciones manuales estén visibles.
     *
     * @return la anotación creada
     */
    public AnotacionECG crearAnotacionManual(double tiempo, String tipo) {
        long indice = Math.round(tiempo * registro.getFrecuenciaMuestreo());
        AnotacionECG a = registro.agregarAnotacionManual(indice, tipo, "Anotación manual");
        c.setMostrarAnotaciones(true);
        c.setAnotacionSeleccionada(a);
        return a;
    }

    /**
     * Borra la anotación actualmente seleccionada si es manual. Devuelve true si se borró.
     * Las anotaciones de archivo, detección o clasificación no se pueden borrar desde el visor.
     */
    public boolean eliminarSeleccionadaSiManual() {
        AnotacionECG sel = c.getAnotacionSeleccionada();
        boolean borrada = registro.eliminarAnotacionManual(sel);
        if (borrada) c.setAnotacionSeleccionada(null);
        return borrada;
    }

    /** Selecciona la anotación visible más cercana a {@code tiempo} dentro de la tolerancia (null si no hay). */
    public AnotacionECG seleccionarMasCercana(double tiempo, double toleranciaSegundos) {
        double fs = registro.getFrecuenciaMuestreo();
        AnotacionECG mejor = null;
        double mejorDist = toleranciaSegundos;
        for (AnotacionECG a : registro.getAnotaciones()) {
            boolean algoritmo = AnotacionECG.FUENTE_ALGORITMO.equals(a.getFuente());
            boolean clasificacion = AnotacionECG.FUENTE_CLASIFICACION.equals(a.getFuente());
            boolean visible = clasificacion ? c.isMostrarClasificacion()
                    : algoritmo ? c.isMostrarDetecciones() : c.isMostrarAnotaciones();
            if (!visible) continue;
            double d = Math.abs(a.getTiempo(fs) - tiempo);
            if (d <= mejorDist) { mejorDist = d; mejor = a; }
        }
        c.setAnotacionSeleccionada(mejor);
        return mejor;
    }
}
