package ecg.ml.estructuras;

import java.util.Iterator;
import java.util.NoSuchElementException;

/**
 * Tabla hash hecha a mano con <b>encadenamiento</b>: un arreglo de buckets donde cada bucket es una
 * lista enlazada de pares (clave, valor). Cuando dos claves caen en el mismo bucket (colisión), sus
 * pares conviven en la misma cadena; buscar dentro del bucket es recorrer esa pequeña lista.
 *
 * <p>Idea: la posición de una clave es {@code (hash(clave) & 0x7fffffff) % capacidad}. Con un buen
 * reparto, cada bucket tiene muy pocos elementos y {@link #get}/{@link #put} cuestan O(1) en media.
 * Si el factor de carga (elementos/capacidad) pasa de 0.75, se duplica la capacidad y se reubican los
 * pares (rehash) para que las cadenas no crezcan.
 *
 * <p>Uso en el proyecto: contar cuántos latidos hay de cada tipo (símbolo WFDB: N, L, R, V, A, ...),
 * que es un conteo por clave de dominio pequeño y variable.
 *
 * @param <K> tipo de la clave
 * @param <V> tipo del valor
 */
public class MapaHash<K, V> {

    /** Par clave-valor; es un nodo de la lista enlazada de su bucket. */
    private final class Entrada {
        final K clave;
        V valor;
        Entrada siguiente;

        Entrada(K clave, V valor, Entrada siguiente) {
            this.clave = clave;
            this.valor = valor;
            this.siguiente = siguiente;
        }
    }

    private Entrada[] buckets;
    private int tamano;
    private static final double FACTOR_CARGA_MAX = 0.75;

    public MapaHash() { this(16); }

    @SuppressWarnings("unchecked")
    public MapaHash(int capacidadInicial) {
        int cap = Math.max(1, capacidadInicial);
        this.buckets = (Entrada[]) new MapaHash<?, ?>.Entrada[cap];
        this.tamano = 0;
    }

    /** Nº de pares almacenados. */
    public int size() { return tamano; }

    public boolean isEmpty() { return tamano == 0; }

    /** Índice de bucket de una clave (hash no negativo módulo capacidad). */
    private int indiceDe(K clave, int capacidad) {
        int h = (clave == null) ? 0 : clave.hashCode();
        return (h & 0x7fffffff) % capacidad;
    }

    private boolean igual(K a, K b) {
        return (a == null) ? b == null : a.equals(b);
    }

    /**
     * Inserta o actualiza el valor de una clave. Si la clave ya existe, reemplaza su valor; si no,
     * añade un par nuevo a la cabeza de su cadena. Puede disparar un rehash. O(1) en media.
     */
    public void put(K clave, V valor) {
        int i = indiceDe(clave, buckets.length);
        for (Entrada e = buckets[i]; e != null; e = e.siguiente) {
            if (igual(e.clave, clave)) { e.valor = valor; return; }
        }
        buckets[i] = new Entrada(clave, valor, buckets[i]);
        tamano++;
        if (tamano > FACTOR_CARGA_MAX * buckets.length) rehash();
    }

    /** Valor asociado a la clave, o null si no está. O(1) en media. */
    public V get(K clave) {
        int i = indiceDe(clave, buckets.length);
        for (Entrada e = buckets[i]; e != null; e = e.siguiente) {
            if (igual(e.clave, clave)) return e.valor;
        }
        return null;
    }

    /** Valor asociado, o {@code porDefecto} si la clave no está. */
    public V getOrDefault(K clave, V porDefecto) {
        V v = get(clave);
        return v != null ? v : porDefecto;
    }

    public boolean containsKey(K clave) {
        int i = indiceDe(clave, buckets.length);
        for (Entrada e = buckets[i]; e != null; e = e.siguiente) {
            if (igual(e.clave, clave)) return true;
        }
        return false;
    }

    /**
     * Atajo para contar: suma {@code delta} al valor entero de la clave (0 si no existía). Recorre el
     * bucket una sola vez (busca y actualiza o inserta en la misma pasada). Pensado para
     * {@code MapaHash<K, Integer>} usado como contador.
     */
    @SuppressWarnings("unchecked")
    public void sumar(K clave, int delta) {
        int i = indiceDe(clave, buckets.length);
        for (Entrada e = buckets[i]; e != null; e = e.siguiente) {
            if (igual(e.clave, clave)) {
                e.valor = (V) (Object) Integer.valueOf(((Integer) e.valor) + delta);
                return;
            }
        }
        buckets[i] = new Entrada(clave, (V) (Object) Integer.valueOf(delta), buckets[i]);
        tamano++;
        if (tamano > FACTOR_CARGA_MAX * buckets.length) rehash();
    }

    /** Duplica la capacidad y reubica todos los pares para mantener cadenas cortas. O(n). */
    @SuppressWarnings("unchecked")
    private void rehash() {
        int nuevaCap = buckets.length * 2;
        Entrada[] nuevos = (Entrada[]) new MapaHash<?, ?>.Entrada[nuevaCap];
        for (Entrada cabeza : buckets) {
            for (Entrada e = cabeza; e != null; ) {
                Entrada sig = e.siguiente;
                int i = indiceDe(e.clave, nuevaCap);
                e.siguiente = nuevos[i];
                nuevos[i] = e;
                e = sig;
            }
        }
        buckets = nuevos;
    }

    /** Recorre las claves almacenadas (sin orden garantizado). */
    public Iterable<K> claves() {
        return () -> new Iterator<>() {
            private int bucket = 0;
            private Entrada actual = avanzar(0);

            private Entrada avanzar(int desde) {
                for (int i = desde; i < buckets.length; i++) {
                    if (buckets[i] != null) { bucket = i; return buckets[i]; }
                }
                bucket = buckets.length;
                return null;
            }

            @Override public boolean hasNext() { return actual != null; }

            @Override public K next() {
                if (actual == null) throw new NoSuchElementException();
                K clave = actual.clave;
                actual = (actual.siguiente != null) ? actual.siguiente : avanzar(bucket + 1);
                return clave;
            }
        };
    }
}
