import java.util.Iterator;

/**
 * Grafo dirigido con listas de adyacencia. Una tabla hash lleva de cada vértice
 * a la lista de sus sucesores, y otra lista guarda el orden en que se agregaron
 * los vértices para que los recorridos sean siempre iguales.
 *
 * Con V vértices y E aristas, los recorridos cuestan O(V + E) en promedio.
 *
 * @param <V> tipo de los vértices
 */
public class DirectedGraph<V extends Comparable<V>>
{
    /** Vértice en curso durante el recorrido en profundidad, con los sucesores que le faltan. */
    private class Frame
    {
        private final V vertex;
        private final Iterator<V> pending;

        Frame(V vertex) {
            this.vertex = vertex;
            this.pending = adjacency.get(vertex).iterator();
        }
    }

    private final HashTable<V, LinkedList<V>> adjacency = new HashTable<>();
    private final LinkedList<V> vertices = new LinkedList<>();
    private int edgeCount = 0;

    /** Agrega el vértice si no estaba. O(1) en promedio. */
    public void addVertex(V vertex) {
        if (adjacency.containsKey(vertex)) return;
        adjacency.put(vertex, new LinkedList<>());
        vertices.addLast(vertex);
    }

    /** Agrega la arista from -> to (y los vértices que falten) si no estaba. O(grado de from). */
    public void addEdge(V from, V to) {
        addVertex(from);
        addVertex(to);
        LinkedList<V> successors = adjacency.get(from);
        if (successors.contains(to)) return;
        successors.addLast(to);
        edgeCount++;
    }

    public boolean containsVertex(V vertex) {
        return adjacency.containsKey(vertex);
    }

    public int vertexCount() {
        return vertices.size();
    }

    public int edgeCount() {
        return edgeCount;
    }

    /** Copia de los sucesores directos; vacía si el vértice no existe. */
    public LinkedList<V> successors(V vertex) {
        LinkedList<V> result = new LinkedList<>();
        LinkedList<V> successors = adjacency.get(vertex);
        if (successors != null)
            for (V next : successors) result.addLast(next);
        return result;
    }

    /** Búsqueda en profundidad (DFS): indica si desde from se llega a to. */
    public boolean hasPath(V from, V to) {
        if (!containsVertex(from) || !containsVertex(to)) return false;
        HashTable<V, Boolean> visited = new HashTable<>();
        LinkedStack<V> stack = new LinkedStack<>();
        stack.push(from);
        visited.put(from, true);
        while (!stack.isEmpty()) {
            V current = stack.pop();
            if (current.equals(to)) return true;
            for (V next : adjacency.get(current)) {
                if (visited.containsKey(next)) continue;
                visited.put(next, true);
                stack.push(next);
            }
        }
        return false;
    }

    /** Búsqueda en anchura (BFS): vértices alcanzables desde start, del más cercano al más lejano. */
    public LinkedList<V> reachableFrom(V start) {
        LinkedList<V> result = new LinkedList<>();
        if (!containsVertex(start)) return result;
        HashTable<V, Boolean> visited = new HashTable<>();
        LinkedQueue<V> queue = new LinkedQueue<>();
        queue.enqueue(start);
        visited.put(start, true);
        while (!queue.isEmpty()) {
            for (V next : adjacency.get(queue.dequeue())) {
                if (visited.containsKey(next)) continue;
                visited.put(next, true);
                queue.enqueue(next);
                result.addLast(next);
            }
        }
        return result;
    }

    /**
     * Orden topológico en el que cada vértice aparece DESPUÉS de todos sus
     * sucesores: es el orden en que un DFS termina los vértices. Usa una pila
     * propia, así que no depende de la profundidad de la recursión.
     *
     * @throws IllegalStateException si el grafo tiene un ciclo
     */
    public LinkedList<V> topologicalOrder() {
        LinkedList<V> order = new LinkedList<>();
        HashTable<V, Boolean> finished = new HashTable<>();   // ausente: sin visitar; false: en curso
        LinkedStack<Frame> stack = new LinkedStack<>();
        for (V root : vertices) {
            if (finished.containsKey(root)) continue;
            finished.put(root, false);
            stack.push(new Frame(root));
            while (!stack.isEmpty()) {
                Frame frame = stack.peek();
                if (frame.pending.hasNext()) {
                    V next = frame.pending.next();
                    Boolean state = finished.get(next);
                    if (state == null) {
                        finished.put(next, false);
                        stack.push(new Frame(next));
                    } else if (!state) {
                        throw new IllegalStateException("El grafo tiene un ciclo que pasa por " + next);
                    }
                } else {
                    stack.pop();
                    finished.put(frame.vertex, true);
                    order.addLast(frame.vertex);
                }
            }
        }
        return order;
    }
}
