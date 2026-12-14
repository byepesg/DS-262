package unal.ds.textureeditor.graph;

/** Cola circular de enteros de capacidad fija (sin boxing). enqueue/dequeue en O(1). */
public final class IntQueue {
    private final int[] a;
    private int head, size;

    public IntQueue(int capacity) {
        if (capacity < 1) throw new IllegalArgumentException("capacity debe ser >= 1");
        a = new int[capacity];
    }

    public void enqueue(int v) {
        if (size == a.length) throw new IllegalStateException("Cola llena");
        a[(head + size) % a.length] = v;
        size++;
    }

    public int dequeue() {
        if (size == 0) throw new IllegalStateException("Cola vacía");
        int v = a[head];
        head = (head + 1) % a.length;
        size--;
        return v;
    }

    public boolean isEmpty() { return size == 0; }
    public int size() { return size; }
}
