/**
 * Plan de estudios: un grafo dirigido con una arista de cada asignatura a cada
 * uno de sus prerrequisitos. Nunca tiene ciclos.
 */
public class Curriculum
{
    private final DirectedGraph<String> graph = new DirectedGraph<>();

    public void addCourse(String courseCode) {
        graph.addVertex(courseCode);
    }

    /**
     * Declara que courseCode exige haber aprobado prerequisiteCode. O(V + E),
     * porque verifica que no se forme un ciclo.
     *
     * @throws IllegalArgumentException si la asignatura quedaría exigiéndose a sí misma
     */
    public void addPrerequisite(String courseCode, String prerequisiteCode) {
        if (courseCode.equals(prerequisiteCode) || graph.hasPath(prerequisiteCode, courseCode))
            throw new IllegalArgumentException("El prerrequisito " + prerequisiteCode + " de " + courseCode
                    + " formaría un ciclo");
        graph.addEdge(courseCode, prerequisiteCode);
    }

    public boolean containsCourse(String courseCode) {
        return graph.containsVertex(courseCode);
    }

    public LinkedList<String> directPrerequisites(String courseCode) {
        return graph.successors(courseCode);
    }

    /** Prerrequisitos directos e indirectos, del más cercano al más lejano. */
    public LinkedList<String> allPrerequisites(String courseCode) {
        return graph.reachableFrom(courseCode);
    }

    /** Prerrequisitos directos que el estudiante no ha aprobado. O(p) en promedio. */
    public LinkedList<String> missingPrerequisites(Student student, String courseCode) {
        LinkedList<String> missing = new LinkedList<>();
        for (String prerequisite : graph.successors(courseCode))
            if (!student.hasApproved(prerequisite)) missing.addLast(prerequisite);
        return missing;
    }

    /** Orden en que se pueden cursar las asignaturas: cada una después de sus prerrequisitos. */
    public LinkedList<String> studyOrder() {
        return graph.topologicalOrder();
    }
}
