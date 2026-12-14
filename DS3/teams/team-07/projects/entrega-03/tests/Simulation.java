import java.util.Random;
import java.util.function.Supplier;

/**
 * Simula la inscripción de 28.700 estudiantes sintéticos: citas en orden de
 * prioridad y luego adiciones, salidas de esperas y cancelaciones. La corre con
 * la lista de espera sin y con tabla hash, y al final verifica las reglas.
 *
 * Los datos son inventados a partir de una semilla fija; no describen la
 * demanda real de la universidad.
 */
public class Simulation
{
    private static final int STUDENTS = 28700;
    private static final int BASIC_COURSES = 100;       // sin prerrequisitos
    private static final int COURSES = 300;
    private static final int POPULAR_COURSES = 20;
    private static final int GROUPS_PER_COURSE = 4;
    private static final String[] DAYS = {"LUN", "MAR", "MIE", "JUE", "VIE"};
    private static final int[] HOURS = {7, 9, 11, 14, 16};
    private static final int REPETITIONS = 3;
    private static final long SEED = 2026;

    /** Resultados de una corrida. */
    private static class Run
    {
        private double appointmentsMillis;
        private double adjustmentsMillis;
        private double memoryMegabytes;
        private final int[] results = new int[RequestResult.values().length];
        private int enrolled;
        private int waiting;
        private int longestWaitlist;
        private int violations;

        private String summary() {
            return enrolled + "," + waiting + "," + longestWaitlist;
        }
    }

    /** El sistema de una corrida, con sus grupos y estudiantes a la mano. */
    private static class World
    {
        private final RegistrationSystem system = new RegistrationSystem();
        private final CourseGroup[] groups = new CourseGroup[COURSES * GROUPS_PER_COURSE];
        private final Student[] students = new Student[STUDENTS];
    }

    public static void main(String[] args) {
        for (int capacity : new int[] {100, 60}) {
            System.out.println("Escenario: " + STUDENTS + " estudiantes, " + COURSES * GROUPS_PER_COURSE
                    + " grupos de cupo " + capacity);
            Run plain = medianRun(capacity, BinaryHeapPriorityQueue::new);
            Run indexed = medianRun(capacity, IndexedBinaryHeapPriorityQueue::new);
            report("heap", plain);
            report("heap + tabla hash", indexed);
            System.out.println("  inscripciones: " + indexed.enrolled + " | en espera: " + indexed.waiting
                    + " | espera más larga: " + indexed.longestWaitlist);
            for (RequestResult result : RequestResult.values())
                if (indexed.results[result.ordinal()] > 0)
                    System.out.println("  solicitudes " + result + ": " + indexed.results[result.ordinal()]);
            System.out.println("  mismo resultado con ambas colas: " + plain.summary().equals(indexed.summary()));
            System.out.println("  reglas violadas: " + (plain.violations + indexed.violations));
            System.out.println();
        }
    }

    private static void report(String label, Run run) {
        System.out.printf("  %-18s citas %8.1f ms | ajustes %8.1f ms | memoria aprox. %6.1f MB%n",
                label, run.appointmentsMillis, run.adjustmentsMillis, run.memoryMegabytes);
    }

    // Una corrida de calentamiento y luego la mediana de cada tiempo.
    private static Run medianRun(int capacity, Supplier<PriorityQueueADT<Student>> waitlists) {
        simulate(capacity, waitlists);
        double[] appointments = new double[REPETITIONS];
        double[] adjustments = new double[REPETITIONS];
        Run last = null;
        for (int i = 0; i < REPETITIONS; i++) {
            last = simulate(capacity, waitlists);
            appointments[i] = last.appointmentsMillis;
            adjustments[i] = last.adjustmentsMillis;
        }
        java.util.Arrays.sort(appointments);
        java.util.Arrays.sort(adjustments);
        last.appointmentsMillis = appointments[REPETITIONS / 2];
        last.adjustmentsMillis = adjustments[REPETITIONS / 2];
        return last;
    }

    private static Run simulate(int capacity, Supplier<PriorityQueueADT<Student>> waitlists) {
        Run run = new Run();
        long memoryBefore = usedMemory();
        Random random = new Random(SEED);
        World world = build(capacity, waitlists, random);

        long start = System.nanoTime();
        appointments(world, run, random);
        run.appointmentsMillis = (System.nanoTime() - start) / 1e6;

        start = System.nanoTime();
        adjustments(world, run, random);
        run.adjustmentsMillis = (System.nanoTime() - start) / 1e6;

        run.memoryMegabytes = (usedMemory() - memoryBefore) / (1024.0 * 1024.0);
        check(world, run);
        return run;
    }

    private static long usedMemory() {
        Runtime runtime = Runtime.getRuntime();
        System.gc();
        return runtime.totalMemory() - runtime.freeMemory();
    }

    private static World build(int capacity, Supplier<PriorityQueueADT<Student>> waitlists, Random random) {
        World world = new World();
        for (int course = 0; course < COURSES; course++) {
            for (int number = 0; number < GROUPS_PER_COURSE; number++) {
                CourseGroup group = new CourseGroup(courseCode(course), "Asignatura " + course,
                        "Gr-" + (number + 1), capacity, waitlists.get());
                int hour = HOURS[random.nextInt(HOURS.length)];
                int day = random.nextInt(DAYS.length);
                group.addTimeSlot(new TimeSlot(DAYS[day], hour, hour + 2));
                group.addTimeSlot(new TimeSlot(DAYS[(day + 2) % DAYS.length], hour, hour + 2));
                world.groups[course * GROUPS_PER_COURSE + number] = group;
                world.system.addGroup(group);
            }
        }
        for (int course = BASIC_COURSES; course < COURSES; course++) {
            int prerequisites = 1 + random.nextInt(2);
            for (int i = 0; i < prerequisites; i++)
                world.system.addPrerequisite(courseCode(course), courseCode(random.nextInt(BASIC_COURSES)));
        }
        for (int i = 0; i < STUDENTS; i++) {
            Student student = new Student(String.valueOf(20000000 + i), "E" + i, random.nextInt(100) < 2,
                    2.5 + 2.5 * random.nextDouble(), random.nextInt(100) < 10,
                    100 * random.nextDouble(), 10 * random.nextDouble());
            for (int course = 0; course < BASIC_COURSES; course++)
                if (random.nextInt(100) < 70) student.addApprovedCourse(courseCode(course));
            world.students[i] = student;
            world.system.addStudent(student);
        }
        return world;
    }

    // Cada estudiante, en orden de prioridad, pide 4 o 5 grupos; si queda en
    // espera, la mitad de las veces pide también otro grupo de la asignatura.
    private static void appointments(World world, Run run, Random random) {
        PriorityQueueADT<Student> order = new BinaryHeapPriorityQueue<>();
        for (Student student : world.students) order.insert(student);
        while (!order.isEmpty()) {
            Student student = order.removeHighest();
            int wanted = 4 + random.nextInt(2);
            for (int i = 0; i < wanted; i++) {
                int course = randomCourse(random);
                int number = random.nextInt(GROUPS_PER_COURSE);
                RequestResult result = request(world, run, student, course, number);
                if (result == RequestResult.WAITLISTED && random.nextBoolean())
                    request(world, run, student, course, (number + 1) % GROUPS_PER_COURSE);
            }
        }
    }

    // Semanas de adiciones y cancelaciones.
    private static void adjustments(World world, Run run, Random random) {
        world.system.setPhase(Phase.ADD_AND_DROP);
        for (int i = 0; i < STUDENTS; i++) {
            Student student = world.students[random.nextInt(STUDENTS)];
            request(world, run, student, randomCourse(random), random.nextInt(GROUPS_PER_COURSE));
        }
        for (int i = 0; i < STUDENTS; i++) {
            Student student = world.students[random.nextInt(STUDENTS)];
            String code = student.getCode();
            LinkedList<CourseGroup> waiting = world.system.getWaitingGroups(code);
            if (i % 2 == 0 && !waiting.isEmpty()) {
                world.system.leaveWaitlist(code, waiting.iterator().next().getKey());
            } else {
                LinkedList<CourseGroup> enrolled = world.system.getEnrolledGroups(code);
                if (!enrolled.isEmpty()) world.system.cancel(code, enrolled.iterator().next().getKey());
            }
        }
    }

    // Pedir un grupo en el que ya se espera es un error del usuario: se omite.
    private static RequestResult request(World world, Run run, Student student, int course, int number) {
        CourseGroup group = world.groups[course * GROUPS_PER_COURSE + number];
        // Se consulta la lista del estudiante, no el montículo, para no contar dos veces la búsqueda que hace request.
        if (world.system.getWaitingGroups(student.getCode()).contains(group)) return null;
        RequestResult result = world.system.request(student.getCode(), group.getKey(), true);
        run.results[result.ordinal()]++;
        return result;
    }

    // Tres de cada diez solicitudes van a las asignaturas más pedidas.
    private static int randomCourse(Random random) {
        return random.nextInt(10) < 3 ? random.nextInt(POPULAR_COURSES) : random.nextInt(COURSES);
    }

    private static String courseCode(int course) {
        return String.valueOf(1000000 + course);
    }

    private static void check(World world, Run run) {
        for (CourseGroup group : world.groups) {
            if (group.getEnrolled().size() > group.getCapacity()) run.violations++;
            int size = group.getWaitlist().size();
            run.waiting += size;
            run.longestWaitlist = Math.max(run.longestWaitlist, size);
        }
        for (Student student : world.students) {
            LinkedList<CourseGroup> enrolled = world.system.getEnrolledGroups(student.getCode());
            run.enrolled += enrolled.size();
            for (CourseGroup group : enrolled) {
                if (!world.system.missingPrerequisites(student.getCode(), group.getCourseCode()).isEmpty())
                    run.violations++;
                for (CourseGroup other : enrolled)
                    if (other != group && (other.clashesWith(group) || other.getCourseCode().equals(group.getCourseCode())))
                        run.violations++;
                for (CourseGroup waiting : world.system.getWaitingGroups(student.getCode()))
                    if (waiting.getCourseCode().equals(group.getCourseCode())) run.violations++;
            }
        }
    }
}
