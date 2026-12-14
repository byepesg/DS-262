package co.edu.unal.asignacion;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.PriorityQueue;
import java.util.function.ToIntFunction;

/**
 * Montículo binario mínimo indexado (Indexed Binary Min-Heap).
 * Mantiene una biyección interna entre el ID del elemento y su posición en el arreglo
 * para soportar actualización y eliminación en O(log N) y búsqueda por ID en O(1).
 */
public final class MonticuloIndexado<T> {
    private final Comparator<T> comparador;
    private final ToIntFunction<T> extractorId;
    private List<T> heap = new ArrayList<>();
    private Map<Integer, Integer> indicesPorId = new HashMap<>();

    public MonticuloIndexado(Comparator<T> comparador, ToIntFunction<T> extractorId) {
        this.comparador = Objects.requireNonNull(comparador, "El comparador no puede ser nulo.");
        this.extractorId = Objects.requireNonNull(extractorId, "El extractor de ID no puede ser nulo.");
    }

    /** Inserta un elemento manteniendo la invariante del montículo en O(log N). */
    public void insertar(T elemento) {
        Objects.requireNonNull(elemento, "El elemento no puede ser nulo.");
        int id = extractorId.applyAsInt(elemento);
        if (indicesPorId.containsKey(id)) {
            throw new IllegalArgumentException("Ya existe una solicitud con el ID " + id + ".");
        }
        int indice = heap.size();
        heap.add(elemento);
        indicesPorId.put(id, indice);
        flotar(indice);
    }

    /** Búsqueda directa por ID en O(1) promedio. */
    public Optional<T> buscarPorId(int id) {
        Integer indice = indicesPorId.get(id);
        return indice == null ? Optional.empty() : Optional.of(heap.get(indice));
    }

    /** Reemplaza el elemento asociado al mismo ID y reajusta su posición en O(log N). */
    public void actualizar(T nuevoElemento) {
        Objects.requireNonNull(nuevoElemento, "El elemento no puede ser nulo.");
        int id = extractorId.applyAsInt(nuevoElemento);
        Integer indice = indicesPorId.get(id);
        if (indice == null) {
            throw new IllegalArgumentException("No existe una solicitud con el ID " + id + ".");
        }
        heap.set(indice, nuevoElemento);
        reubicar(indice);
    }

    /** Elimina el elemento con el ID indicado en O(log N) sin búsqueda lineal. */
    public T eliminarPorId(int id) {
        Integer indice = indicesPorId.remove(id);
        if (indice == null) {
            throw new IllegalArgumentException("No existe una solicitud con el ID " + id + ".");
        }
        int ultimoIndice = heap.size() - 1;
        T eliminado = heap.get(indice);
        T ultimo = heap.remove(ultimoIndice);
        if (indice < ultimoIndice) {
            heap.set(indice, ultimo);
            indicesPorId.put(extractorId.applyAsInt(ultimo), indice);
            reubicar(indice);
        }
        return eliminado;
    }

    /**
     * Reemplaza todo el contenido de forma transaccional usando el Algoritmo de Floyd
     * (Heapify bottom-up) en tiempo O(N). Si hay duplicados, conserva el estado anterior.
     */
    public void reemplazarTodo(List<T> elementos) {
        Objects.requireNonNull(elementos, "La lista de elementos no puede ser nula.");
        List<T> nuevoHeap = new ArrayList<>(elementos.size());
        Map<Integer, Integer> nuevosIndices = new HashMap<>(Math.max(16, elementos.size() * 2));

        for (int i = 0; i < elementos.size(); i++) {
            T elem = Objects.requireNonNull(elementos.get(i), "No se permiten elementos nulos.");
            int id = extractorId.applyAsInt(elem);
            if (nuevosIndices.putIfAbsent(id, i) != null) {
                throw new IllegalArgumentException("El archivo repite el ID " + id + ".");
            }
            nuevoHeap.add(elem);
        }

        this.heap = nuevoHeap;
        this.indicesPorId = nuevosIndices;

        // Construcción bottom-up en O(N): solo se hunden los nodos internos.
        for (int i = (heap.size() / 2) - 1; i >= 0; i--) {
            hundir(i);
        }
    }

    /**
     * Obtiene los K elementos más prioritarios en orden sin clonar ni alterar el montículo.
     * Complejidad: O(K log K) en tiempo y O(K) en espacio auxiliar.
     */
    public List<T> obtenerTopK(int k) {
        if (k < 0) {
            throw new IllegalArgumentException("La cantidad k no puede ser negativa.");
        }
        int limite = Math.min(k, heap.size());
        if (limite == 0) {
            return List.of();
        }

        PriorityQueue<Integer> frontera = new PriorityQueue<>(
                Comparator.comparing(heap::get, comparador));
        frontera.offer(0);

        List<T> resultado = new ArrayList<>(limite);
        while (resultado.size() < limite && !frontera.isEmpty()) {
            int idx = frontera.poll();
            resultado.add(heap.get(idx));
            int izquierdo = (idx << 1) + 1;
            int derecho = izquierdo + 1;
            if (izquierdo < heap.size()) frontera.offer(izquierdo);
            if (derecho < heap.size()) frontera.offer(derecho);
        }
        return resultado;
    }

    /** Devuelve todos los elementos en orden de prioridad en O(N log N) sin alterar el montículo. */
    public List<T> listarOrdenados() {
        int n = heap.size();
        if (n == 0) {
            return List.of();
        }
        List<T> copia = new ArrayList<>(heap);
        List<T> ordenados = new ArrayList<>(n);
        for (int fin = n - 1; fin >= 0; fin--) {
            ordenados.add(copia.get(0));
            if (fin > 0) {
                copia.set(0, copia.get(fin));
                hundirEnCopia(copia, 0, fin);
            }
        }
        return ordenados;
    }

    public int tamano() { return heap.size(); }
    public boolean estaVacio() { return heap.isEmpty(); }

    /** Verifica la propiedad de montículo mínimo y la consistencia del índice hash (para pruebas). */
    public boolean verificarInvariantes() {
        if (heap.size() != indicesPorId.size()) {
            return false;
        }
        for (int i = 0; i < heap.size(); i++) {
            int id = extractorId.applyAsInt(heap.get(i));
            Integer pos = indicesPorId.get(id);
            if (pos == null || pos != i) {
                return false;
            }
            if (i > 0) {
                int padre = (i - 1) >>> 1;
                if (comparador.compare(heap.get(padre), heap.get(i)) > 0) {
                    return false;
                }
            }
        }
        return true;
    }

    private void reubicar(int indice) {
        int nuevaPosicion = flotar(indice);
        hundir(nuevaPosicion);
    }

    private int flotar(int indice) {
        while (indice > 0) {
            int padre = (indice - 1) >>> 1;
            if (comparador.compare(heap.get(indice), heap.get(padre)) >= 0) {
                break;
            }
            intercambiar(indice, padre);
            indice = padre;
        }
        return indice;
    }

    private void hundir(int indice) {
        int tamano = heap.size();
        while (true) {
            int izquierdo = (indice << 1) + 1;
            if (izquierdo >= tamano) break;
            int menor = izquierdo;
            int derecho = izquierdo + 1;
            if (derecho < tamano && comparador.compare(heap.get(derecho), heap.get(izquierdo)) < 0) {
                menor = derecho;
            }
            if (comparador.compare(heap.get(indice), heap.get(menor)) <= 0) {
                break;
            }
            intercambiar(indice, menor);
            indice = menor;
        }
    }

    private void intercambiar(int i, int j) {
        T elemI = heap.get(i);
        T elemJ = heap.get(j);
        heap.set(i, elemJ);
        heap.set(j, elemI);
        indicesPorId.put(extractorId.applyAsInt(elemJ), i);
        indicesPorId.put(extractorId.applyAsInt(elemI), j);
    }

    private void hundirEnCopia(List<T> copia, int indice, int tamano) {
        while (true) {
            int izquierdo = (indice << 1) + 1;
            if (izquierdo >= tamano) break;
            int menor = izquierdo;
            int derecho = izquierdo + 1;
            if (derecho < tamano && comparador.compare(copia.get(derecho), copia.get(izquierdo)) < 0) {
                menor = derecho;
            }
            if (comparador.compare(copia.get(indice), copia.get(menor)) <= 0) {
                break;
            }
            T temp = copia.get(indice);
            copia.set(indice, copia.get(menor));
            copia.set(menor, temp);
            indice = menor;
        }
    }
}