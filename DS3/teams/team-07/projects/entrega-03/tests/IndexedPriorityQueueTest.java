import java.util.Random;

public class IndexedPriorityQueueTest
{
    public static void run() {
        randomOperations();
        edgeCases();
    }

    // El montículo simple, ya probado, sirve de referencia para el indexado.
    private static void randomOperations() {
        Random random = new Random(11);
        PriorityQueueADT<Integer> indexed = new IndexedBinaryHeapPriorityQueue<>();
        PriorityQueueADT<Integer> plain = new BinaryHeapPriorityQueue<>();
        boolean same = true;
        for (int i = 0; i < 20000 && same; i++) {
            int value = random.nextInt(2000);
            int action = random.nextInt(4);
            if (action <= 1) {
                if (!plain.contains(value)) {
                    plain.insert(value);
                    indexed.insert(value);
                }
            } else if (action == 2) {
                same = plain.remove(value) == indexed.remove(value);
            } else if (!plain.isEmpty()) {
                same = plain.removeHighest().equals(indexed.removeHighest());
            }
            same = same && plain.size() == indexed.size() && plain.contains(value) == indexed.contains(value);
        }
        TestRunner.check(same, "20000 operaciones al azar: el montículo indexado coincide con el simple");

        boolean drained = true;
        while (!plain.isEmpty()) drained &= plain.removeHighest().equals(indexed.removeHighest());
        TestRunner.check(drained && indexed.isEmpty(), "al vaciar, ambos montículos entregan el mismo orden");
    }

    private static void edgeCases() {
        PriorityQueueADT<Integer> heap = new IndexedBinaryHeapPriorityQueue<>();
        TestRunner.check(!heap.contains(1) && !heap.remove(1), "montículo indexado vacío");
        heap.insert(1);
        TestRunner.checkThrows(() -> heap.insert(1), "el montículo indexado rechaza elementos repetidos");
        TestRunner.check(heap.size() == 1, "el rechazo no cambia la cola");
        heap.removeHighest();
        heap.insert(1);
        TestRunner.check(heap.contains(1), "un elemento extraído puede volver a entrar");
    }
}
