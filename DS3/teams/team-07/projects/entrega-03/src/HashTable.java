/**
 * Tabla hash con encadenamiento: un arreglo de casillas en el que cada casilla
 * es una lista enlazada con las entradas cuyas llaves caen en ella.
 *
 * - put / get / containsKey / remove: O(1) en promedio, O(n) en el peor caso
 *   (todas las llaves en la misma casilla).
 * - Cuando hay más de 0.75 entradas por casilla el arreglo se duplica, lo que
 *   cuesta O(n) esa vez y O(1) amortizado por inserción.
 * - El orden de values() no está definido.
 *
 * Las llaves deben cumplir el contrato de equals y hashCode y no cambiar
 * mientras estén en la tabla.
 *
 * @param <K> tipo de las llaves
 * @param <V> tipo de los valores
 */
public class HashTable<K extends Comparable<K>, V> implements Dictionary<K, V>
{
    private static final int INITIAL_CAPACITY = 8;
    private static final double MAX_LOAD_FACTOR = 0.75;

    /** Nodo de la lista enlazada de una casilla. */
    private static class Entry<K, V>
    {
        private final K key;
        private V value;
        private Entry<K, V> next;

        Entry(K key, V value, Entry<K, V> next) {
            this.key = key;
            this.value = value;
            this.next = next;
        }
    }

    private Entry<K, V>[] buckets;
    private int size;

    public HashTable() {
        this.buckets = newBuckets(INITIAL_CAPACITY);
        this.size = 0;
    }

    @Override
    public void put(K key, V value) {
        if (key == null) throw new IllegalArgumentException("La llave no puede ser nula");
        Entry<K, V> entry = find(key);
        if (entry != null) {
            entry.value = value;
            return;
        }
        if (size + 1 > MAX_LOAD_FACTOR * buckets.length) resize(2 * buckets.length);
        int index = indexFor(key, buckets.length);
        buckets[index] = new Entry<>(key, value, buckets[index]);
        size++;
    }

    @Override
    public V get(K key) {
        Entry<K, V> entry = find(key);
        return entry == null ? null : entry.value;
    }

    @Override
    public boolean containsKey(K key) {
        return find(key) != null;
    }

    @Override
    public boolean remove(K key) {
        if (key == null) return false;
        int index = indexFor(key, buckets.length);
        Entry<K, V> previous = null;
        for (Entry<K, V> current = buckets[index]; current != null; current = current.next) {
            if (current.key.equals(key)) {
                if (previous == null) buckets[index] = current.next;
                else previous.next = current.next;
                size--;
                return true;
            }
            previous = current;
        }
        return false;
    }

    @Override
    public int size() {
        return size;
    }

    @Override
    public boolean isEmpty() {
        return size == 0;
    }

    /** Todos los valores, sin orden definido. O(n + casillas). */
    @Override
    public LinkedList<V> values() {
        LinkedList<V> result = new LinkedList<>();
        for (Entry<K, V> head : buckets)
            for (Entry<K, V> entry = head; entry != null; entry = entry.next)
                result.addLast(entry.value);
        return result;
    }

    /** Número de casillas del arreglo. */
    public int capacity() {
        return buckets.length;
    }

    /** Longitud de la lista más larga: mide qué tan bien reparte la función hash. */
    public int longestChain() {
        int longest = 0;
        for (Entry<K, V> head : buckets) {
            int length = 0;
            for (Entry<K, V> entry = head; entry != null; entry = entry.next) length++;
            longest = Math.max(longest, length);
        }
        return longest;
    }

    private Entry<K, V> find(K key) {
        if (key == null) return null;
        for (Entry<K, V> entry = buckets[indexFor(key, buckets.length)]; entry != null; entry = entry.next)
            if (entry.key.equals(key)) return entry;
        return null;
    }

    // La capacidad es potencia de 2, así que el índice son los bits bajos del hash;
    // se mezclan antes con los altos para que también influyan.
    private int indexFor(K key, int capacity) {
        int hash = key.hashCode();
        return (hash ^ (hash >>> 16)) & (capacity - 1);
    }

    private void resize(int capacity) {
        Entry<K, V>[] bigger = newBuckets(capacity);
        for (Entry<K, V> head : buckets) {
            Entry<K, V> entry = head;
            while (entry != null) {
                Entry<K, V> next = entry.next;
                int index = indexFor(entry.key, capacity);
                entry.next = bigger[index];
                bigger[index] = entry;
                entry = next;
            }
        }
        buckets = bigger;
    }

    @SuppressWarnings("unchecked")
    private Entry<K, V>[] newBuckets(int capacity) {
        return (Entry<K, V>[]) new Entry<?, ?>[capacity];
    }
}
