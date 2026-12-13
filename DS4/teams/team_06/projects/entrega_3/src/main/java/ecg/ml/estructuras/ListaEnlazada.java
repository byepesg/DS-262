package ecg.ml.estructuras;

import java.util.Iterator;
import java.util.NoSuchElementException;
import java.util.function.ToLongFunction;

/**
 * Lista doblemente enlazada hecha a mano, con punteros a cabeza y cola.
 *
 * <p>A diferencia de {@link DynamicArray} (respaldada por un arreglo), aquí cada elemento vive en su
 * propio nodo con enlaces al anterior y al siguiente. Eso hace que <b>insertar y borrar en medio</b>
 * cueste O(1) una vez localizado el nodo, sin desplazar el resto: es la estructura adecuada cuando el
 * caso de uso es dar de alta y de baja elementos intercalados, como las anotaciones manuales que el
 * usuario crea y borra sobre la señal del ECG.
 *
 * <p>Operaciones y costes:
 * <ul>
 *   <li>{@link #agregarFinal} / {@link #agregarInicio}: O(1).
 *   <li>{@link #insertarOrdenado}: O(n) para encontrar el sitio, O(1) para enlazar.
 *   <li>{@link #eliminar}: O(n) para encontrar el elemento, O(1) para desenlazarlo.
 *   <li>recorrido con for-each: O(n).
 * </ul>
 *
 * @param <T> tipo de los elementos
 */
public class ListaEnlazada<T> implements Iterable<T> {

    /** Nodo interno: su valor y los enlaces al anterior y al siguiente. */
    private final class Nodo {
        T valor;
        Nodo anterior;
        Nodo siguiente;

        Nodo(T valor) { this.valor = valor; }
    }

    private Nodo cabeza;
    private Nodo cola;
    private int tamano;

    /** Crea una lista vacía. */
    public ListaEnlazada() {
        this.cabeza = null;
        this.cola = null;
        this.tamano = 0;
    }

    /** Nº de elementos. O(1). */
    public int size() { return tamano; }

    /** ¿Está vacía? O(1). */
    public boolean isEmpty() { return tamano == 0; }

    /**
     * Agrega al final. O(1).
     * Cómo: crea un nodo y lo enlaza después de la cola (o lo deja como único si estaba vacía).
     */
    public void agregarFinal(T valor) {
        Nodo nuevo = new Nodo(valor);
        if (cola == null) {
            cabeza = cola = nuevo;
        } else {
            nuevo.anterior = cola;
            cola.siguiente = nuevo;
            cola = nuevo;
        }
        tamano++;
    }

    /**
     * Agrega al inicio. O(1).
     * Cómo: enlaza el nodo nuevo antes de la cabeza (o lo deja como único si estaba vacía).
     */
    public void agregarInicio(T valor) {
        Nodo nuevo = new Nodo(valor);
        if (cabeza == null) {
            cabeza = cola = nuevo;
        } else {
            nuevo.siguiente = cabeza;
            cabeza.anterior = nuevo;
            cabeza = nuevo;
        }
        tamano++;
    }

    /**
     * Inserta {@code valor} manteniendo la lista ordenada de forma ascendente según {@code clave}.
     * Recorre desde la cabeza hasta el primer nodo cuya clave es mayor y enlaza justo antes de él;
     * si ninguno lo supera, lo pone al final. Empates: el nuevo queda después de los iguales (estable).
     *
     * <p>Uso en el proyecto: anotaciones ordenadas por índice de muestra (tiempo).
     *
     * @param valor elemento a insertar
     * @param clave función que extrae la clave de orden del elemento (p. ej. el índice de muestra)
     */
    public void insertarOrdenado(T valor, ToLongFunction<T> clave) {
        long k = clave.applyAsLong(valor);
        Nodo actual = cabeza;
        while (actual != null && clave.applyAsLong(actual.valor) <= k) {
            actual = actual.siguiente;
        }
        if (actual == null) {            // va al final (o la lista estaba vacía)
            agregarFinal(valor);
        } else if (actual == cabeza) {   // va antes que todos
            agregarInicio(valor);
        } else {                         // va en medio, entre actual.anterior y actual
            Nodo nuevo = new Nodo(valor);
            Nodo previo = actual.anterior;
            nuevo.anterior = previo;
            nuevo.siguiente = actual;
            previo.siguiente = nuevo;
            actual.anterior = nuevo;
            tamano++;
        }
    }

    /**
     * Borra la primera aparición de {@code valor} (comparando con equals). O(n) para buscarlo, O(1)
     * para desenlazarlo. Devuelve true si lo encontró y lo quitó.
     */
    public boolean eliminar(T valor) {
        Nodo actual = cabeza;
        while (actual != null) {
            if (actual.valor == valor || (valor != null && valor.equals(actual.valor))) {
                desenlazar(actual);
                return true;
            }
            actual = actual.siguiente;
        }
        return false;
    }

    /** Desenlaza un nodo ya localizado arreglando los punteros de sus vecinos y de cabeza/cola. O(1). */
    private void desenlazar(Nodo n) {
        if (n.anterior != null) n.anterior.siguiente = n.siguiente; else cabeza = n.siguiente;
        if (n.siguiente != null) n.siguiente.anterior = n.anterior; else cola = n.anterior;
        n.anterior = n.siguiente = null;
        n.valor = null;
        tamano--;
    }

    /** ¿Contiene el elemento? O(n). */
    public boolean contiene(T valor) {
        for (T v : this) {
            if (v == valor || (valor != null && valor.equals(v))) return true;
        }
        return false;
    }

    /** Vacía la lista soltando todos los enlaces. O(1) (deja los nodos al recolector). */
    public void limpiar() {
        cabeza = cola = null;
        tamano = 0;
    }

    /** Recorrido de cabeza a cola para for-each. */
    @Override
    public Iterator<T> iterator() {
        return new Iterator<>() {
            private Nodo actual = cabeza;

            @Override public boolean hasNext() { return actual != null; }

            @Override public T next() {
                if (actual == null) throw new NoSuchElementException();
                T v = actual.valor;
                actual = actual.siguiente;
                return v;
            }
        };
    }

    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder("[");
        boolean primero = true;
        for (T v : this) {
            if (!primero) sb.append(", ");
            sb.append(v);
            primero = false;
        }
        return sb.append(']').toString();
    }
}
