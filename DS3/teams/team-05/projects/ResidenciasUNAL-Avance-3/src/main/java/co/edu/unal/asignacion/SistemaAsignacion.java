package co.edu.unal.asignacion;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;

/**
 * Motor de asignación general respaldado por un Montículo Binario Indexado.
 * T representa una solicitud; la subclase define el ID, las copias defensivas y la prioridad.
 */
public abstract class SistemaAsignacion<T> {
    private final MonticuloIndexado<T> monticulo;
    private int cuposDisponibles;

    protected SistemaAsignacion(Comparator<T> ordenPrioridad) {
        this.monticulo = new MonticuloIndexado<>(ordenPrioridad, this::obtenerId);
    }

    protected abstract int obtenerId(T solicitud);
    protected abstract T copiarSolicitud(T solicitud);

    protected final void registrarSolicitud(T solicitud) {
        monticulo.insertar(copiarSolicitud(solicitud));
    }

    protected final Optional<T> buscarSolicitud(int id) {
        return monticulo.buscarPorId(id).map(this::copiarSolicitud);
    }

    protected final T obtenerObligatoria(int id) {
        return buscarSolicitud(id).orElseThrow(() ->
                new IllegalArgumentException("No existe una solicitud con el ID " + id + "."));
    }

    /** Actualiza una solicitud en O(log N) usando el índice interno del montículo. */
    protected final void reemplazarSolicitud(T nuevaSolicitud) {
        monticulo.actualizar(copiarSolicitud(nuevaSolicitud));
    }

    /** Elimina una solicitud por ID en O(log N). */
    protected final void eliminarSolicitud(int id) {
        monticulo.eliminarPorId(id);
    }

    protected final void configurarCupos(int cantidad) {
        if (cantidad < 0) throw new IllegalArgumentException("Los cupos no pueden ser negativos.");
        cuposDisponibles = cantidad;
    }

    public final int getCuposDisponibles() { return cuposDisponibles; }
    protected final int cantidadSolicitudes() { return monticulo.tamano(); }

    protected final List<T> listarSolicitudesOrdenadas() {
        return monticulo.listarOrdenados().stream()
                .map(this::copiarSolicitud)
                .toList();
    }

    /** Extrae solo los K primeros elementos más prioritarios en O(K log K). */
    protected final List<T> obtenerPrimerasSolicitudes(int k) {
        return monticulo.obtenerTopK(k).stream()
                .map(this::copiarSolicitud)
                .toList();
    }

    protected final Distribucion<T> distribuirCupos() {
        List<T> ordenados = listarSolicitudesOrdenadas();
        int limite = Math.min(cuposDisponibles, ordenados.size());
        return new Distribucion<>(cuposDisponibles,
                ordenados.subList(0, limite), ordenados.subList(limite, ordenados.size()));
    }

    protected record Distribucion<E>(int cuposConfigurados,
            List<E> asignados, List<E> enEspera) {
        public Distribucion {
            asignados = List.copyOf(asignados);
            enEspera = List.copyOf(enEspera);
        }
    }

    /** Restaura el estado completo de forma transaccional en O(N) mediante Floyd Heapify. */
    protected final void restaurarSolicitudes(List<T> solicitudes, int cupos) {
        if (cupos < 0) throw new IllegalArgumentException("Los cupos no pueden ser negativos.");
        List<T> copias = new ArrayList<>(solicitudes.size());
        for (T solicitud : solicitudes) {
            copias.add(copiarSolicitud(solicitud));
        }
        monticulo.reemplazarTodo(copias);
        cuposDisponibles = cupos;
    }

    /** Expone la verificación de invariantes para las pruebas unitarias del paquete. */
    final boolean verificarInvariantesEstructura() {
        return monticulo.verificarInvariantes();
    }
}