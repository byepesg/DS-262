import java.util.Random;

/** Mide las estructuras por separado, con datos generados a partir de semillas fijas. */
public class Benchmark
{
    private static final int[] SIZES = {1000, 5000, 10000, 20000};
    private static final int[] WAITLIST_SIZES = {100, 1000, 10000, 20000};
    private static final int[] CURRICULUM_SIZES = {100, 1000, 10000};
    private static final int OPERATIONS = 10000;
    private static final int WARMUPS = 3;
    private static final int REPETITIONS = 5;

    // Acumula resultados para que la máquina virtual no elimine el código medido.
    private static long sink = 0;

    public static void main(String[] args) {
        fillAndEmptyQueues();
        searchInWaitlist();
        lookupByCode();
        curriculumOrder();
        System.out.println();
        System.out.println("(control: " + sink + ")");
    }

    private static void fillAndEmptyQueues() {
        System.out.println("A. Lista de espera: insertar n estudiantes y sacarlos todos (ms, mediana de " + REPETITIONS + ")");
        System.out.printf("%8s %16s %10s %18s%n", "n", "lista ordenada", "heap", "heap + tabla hash");
        for (int n : SIZES) {
            Student[] students = randomStudents(n, n);
            double list = median(() -> fillAndEmpty(new SortedLinkedPriorityQueue<>(), students));
            double heap = median(() -> fillAndEmpty(new BinaryHeapPriorityQueue<>(), students));
            double indexed = median(() -> fillAndEmpty(new IndexedBinaryHeapPriorityQueue<>(), students));
            System.out.printf("%8d %16.2f %10.2f %18.2f%n", n, list, heap, indexed);
        }
    }

    private static void searchInWaitlist() {
        System.out.println();
        System.out.println("B. Buscar un estudiante en una espera de tamaño w (microsegundos por operación, mediana de "
                + REPETITIONS + ")");
        System.out.println("   contains: la mitad está en la espera y la mitad no. remove+insert: sale y vuelve a entrar.");
        System.out.printf("%8s %14s %18s %16s %20s%n", "w", "contains heap", "contains con hash",
                "remove+ins heap", "remove+ins con hash");
        for (int w : WAITLIST_SIZES) {
            Student[] students = randomStudents(2 * w, w);
            PriorityQueueADT<Student> plain = new BinaryHeapPriorityQueue<>();
            PriorityQueueADT<Student> indexed = new IndexedBinaryHeapPriorityQueue<>();
            for (int i = 0; i < w; i++) {
                plain.insert(students[i]);
                indexed.insert(students[i]);
            }
            Student[] queries = sample(students, 2 * w, OPERATIONS, 1);
            Student[] members = sample(students, w, OPERATIONS, 2);
            double perOperation = 1000.0 / OPERATIONS;
            System.out.printf("%8d %14.3f %18.3f %16.3f %20.3f%n", w,
                    median(() -> search(plain, queries)) * perOperation,
                    median(() -> search(indexed, queries)) * perOperation,
                    median(() -> leaveAndReturn(plain, members)) * perOperation,
                    median(() -> leaveAndReturn(indexed, members)) * perOperation);
        }
    }

    private static void lookupByCode() {
        System.out.println();
        System.out.println("C. n búsquedas por código entre n estudiantes (ms, mediana de " + REPETITIONS + ")");
        System.out.printf("%8s %10s %12s %18s%n", "n", "AVL", "tabla hash", "lista más larga");
        for (int n : SIZES) {
            Student[] students = randomStudents(n, n + 1);
            AVLTreeDictionary<String, Student> tree = new AVLTreeDictionary<>();
            HashTable<String, Student> table = new HashTable<>();
            for (Student s : students) {
                tree.put(s.getCode(), s);
                table.put(s.getCode(), s);
            }
            double avl = median(() -> lookUp(tree, students));
            double hash = median(() -> lookUp(table, students));
            System.out.printf("%8d %10.2f %12.2f %18d%n", n, avl, hash, table.longestChain());
        }
    }

    private static void curriculumOrder() {
        System.out.println();
        System.out.println("D. Plan de estudios con V asignaturas y hasta 3 prerrequisitos cada una (ms, mediana de "
                + REPETITIONS + ")");
        System.out.printf("%8s %8s %20s%n", "V", "E", "orden topológico");
        for (int v : CURRICULUM_SIZES) {
            DirectedGraph<Integer> graph = randomCurriculum(v);
            double order = median(() -> sink += graph.topologicalOrder().size());
            System.out.printf("%8d %8d %20.3f%n", v, graph.edgeCount(), order);
        }
    }

    private static void fillAndEmpty(PriorityQueueADT<Student> queue, Student[] students) {
        for (Student s : students) queue.insert(s);
        while (!queue.isEmpty()) sink += queue.removeHighest().getCode().length();
    }

    private static void search(PriorityQueueADT<Student> queue, Student[] queries) {
        for (Student s : queries)
            if (queue.contains(s)) sink++;
    }

    private static void leaveAndReturn(PriorityQueueADT<Student> queue, Student[] members) {
        for (Student s : members) {
            if (queue.remove(s)) sink++;
            queue.insert(s);
        }
    }

    private static void lookUp(Dictionary<String, Student> dictionary, Student[] students) {
        for (Student s : students) sink += dictionary.get(s.getCode()).getCode().length();
    }

    // Cada asignatura solo exige asignaturas anteriores, así que no hay ciclos.
    private static DirectedGraph<Integer> randomCurriculum(int v) {
        Random random = new Random(v);
        DirectedGraph<Integer> graph = new DirectedGraph<>();
        for (int course = 0; course < v; course++) {
            graph.addVertex(course);
            for (int i = 0; i < 3 && course > 0; i++) graph.addEdge(course, random.nextInt(course));
        }
        return graph;
    }

    private static Student[] randomStudents(int n, long seed) {
        Random random = new Random(seed);
        Student[] students = new Student[n];
        for (int i = 0; i < n; i++) {
            String code = String.valueOf(10000000 + random.nextInt(90000000));
            students[i] = new Student(code + "-" + i, "E" + i, random.nextInt(100) < 2,
                    2.5 + 2.5 * random.nextDouble(), random.nextInt(100) < 10,
                    100 * random.nextDouble(), 10 * random.nextDouble());
        }
        return students;
    }

    /** count elementos al azar entre los primeros limit de students. */
    private static Student[] sample(Student[] students, int limit, int count, long seed) {
        Random random = new Random(seed);
        Student[] result = new Student[count];
        for (int i = 0; i < count; i++) result[i] = students[random.nextInt(limit)];
        return result;
    }

    private static double median(Runnable task) {
        for (int i = 0; i < WARMUPS; i++) task.run();
        double[] times = new double[REPETITIONS];
        for (int i = 0; i < REPETITIONS; i++) {
            long start = System.nanoTime();
            task.run();
            times[i] = (System.nanoTime() - start) / 1e6;
        }
        java.util.Arrays.sort(times);
        return times[REPETITIONS / 2];
    }
}
