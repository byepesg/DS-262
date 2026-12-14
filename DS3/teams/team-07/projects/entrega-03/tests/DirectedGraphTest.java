public class DirectedGraphTest
{
    public static void run() {
        DirectedGraph<String> empty = new DirectedGraph<>();
        TestRunner.check(empty.topologicalOrder().isEmpty() && empty.reachableFrom("a").isEmpty()
                && empty.successors("a").isEmpty() && !empty.hasPath("a", "a"), "grafo vacío");

        DirectedGraph<String> graph = new DirectedGraph<>();
        graph.addEdge("d", "b");
        graph.addEdge("d", "c");
        graph.addEdge("b", "a");
        graph.addEdge("c", "a");
        graph.addEdge("c", "a");
        graph.addVertex("e");
        TestRunner.check(graph.vertexCount() == 5 && graph.edgeCount() == 4, "no se duplican vértices ni aristas");
        TestRunner.check(graph.successors("d").toString().equals("[b, c]"), "sucesores directos en orden de inserción");
        TestRunner.check(graph.hasPath("d", "a") && !graph.hasPath("a", "d"), "DFS respeta la dirección de las aristas");
        TestRunner.check(graph.reachableFrom("d").toString().equals("[b, c, a]"), "BFS entrega primero los más cercanos, sin repetir");
        TestRunner.check(graph.topologicalOrder().toString().equals("[a, b, c, d, e]"), "en el orden topológico cada vértice va después de sus sucesores");

        graph.successors("d").addLast("x");
        TestRunner.check(graph.successors("d").size() == 2, "modificar la copia de sucesores no cambia el grafo");

        graph.addEdge("a", "d");
        TestRunner.checkThrows(graph::topologicalOrder, "el orden topológico detecta un ciclo");

        DirectedGraph<Integer> chain = new DirectedGraph<>();
        for (int i = 1; i < 50000; i++) chain.addEdge(i, i - 1);
        TestRunner.check(chain.topologicalOrder().size() == 50000, "cadena de 50000 vértices sin desbordar la pila");
    }
}
