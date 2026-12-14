/**
 * Montículo binario que además guarda, en una tabla hash, la posición de cada
 * elemento dentro del arreglo. El montículo decide quién sigue; la tabla dice
 * dónde está un elemento concreto sin recorrer el arreglo.
 *
 * - contains: O(1) en promedio (en el montículo simple es O(n)).
 * - remove: O(log n) en promedio (en el montículo simple es O(n)).
 * - insert / removeHighest: O(log n) en promedio, con el costo adicional de
 *   actualizar la tabla en cada movimiento.
 *
 * No admite elementos repetidos (según equals), porque cada elemento tiene una
 * sola posición.
 *
 * @param <T> tipo de los elementos; equals y hashCode no deben cambiar
 *            mientras estén en la cola
 */
public class IndexedBinaryHeapPriorityQueue<T extends Comparable<T>> extends BinaryHeapPriorityQueue<T>
{
    private final HashTable<T, Integer> positions = new HashTable<>();

    @Override
    public void insert(T item) {
        if (positions.containsKey(item))
            throw new IllegalArgumentException("El elemento ya está en la cola: " + item);
        super.insert(item);
    }

    @Override
    protected int indexOf(T item) {
        Integer position = positions.get(item);
        return position == null ? -1 : position;
    }

    @Override
    protected void placed(T item, int index) {
        positions.put(item, index);
    }

    @Override
    protected void removed(T item) {
        positions.remove(item);
    }
}
