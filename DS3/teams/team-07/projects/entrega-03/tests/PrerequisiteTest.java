public class PrerequisiteTest
{
    public static void run() {
        curriculumRules();
        requestChecksPrerequisites();
    }

    private static void curriculumRules() {
        Curriculum curriculum = new Curriculum();
        curriculum.addPrerequisite("B", "A");
        curriculum.addPrerequisite("C", "B");
        TestRunner.checkThrows(() -> curriculum.addPrerequisite("A", "A"), "una asignatura no puede exigirse a sí misma");
        TestRunner.checkThrows(() -> curriculum.addPrerequisite("A", "C"), "se rechaza un prerrequisito que forma un ciclo");
        TestRunner.check(curriculum.directPrerequisites("A").isEmpty(), "el prerrequisito rechazado no queda registrado");
        TestRunner.check(curriculum.allPrerequisites("C").toString().equals("[B, A]"), "cadena de prerrequisitos directos e indirectos");
        TestRunner.check(curriculum.studyOrder().toString().equals("[A, B, C]"), "orden del plan de estudios");
    }

    private static CourseGroup group(String code, String number, int capacity, String day) {
        CourseGroup group = new CourseGroup(code, "Asignatura " + code, number, capacity);
        group.addTimeSlot(new TimeSlot(day, 7, 9));
        return group;
    }

    private static Student student(String code) {
        return new Student(code, "E" + code, false, 4.0, false, 50.0, 5.0);
    }

    private static void requestChecksPrerequisites() {
        RegistrationSystem system = new RegistrationSystem();
        CourseGroup basic = group("A", "Gr-1", 5, "LUN");
        CourseGroup other = group("B", "Gr-1", 5, "MAR");
        CourseGroup full = group("C", "Gr-1", 0, "MIE");
        CourseGroup open = group("C", "Gr-2", 5, "JUE");
        for (CourseGroup g : new CourseGroup[] {basic, other, full, open}) system.addGroup(g);
        system.addPrerequisite("C", "A");
        system.addPrerequisite("C", "B");

        Student none = student("1");
        Student half = student("2");
        Student all = student("3");
        half.addApprovedCourse("A");
        all.addApprovedCourse("A");
        all.addApprovedCourse("B");
        for (Student s : new Student[] {none, half, all}) system.addStudent(s);

        TestRunner.check(system.request("1", basic.getKey(), true) == RequestResult.ENROLLED, "una asignatura sin requisitos admite a cualquiera");
        TestRunner.check(system.request("1", open.getKey(), true) == RequestResult.MISSING_PREREQUISITES, "sin ningún prerrequisito se rechaza");
        TestRunner.check(system.request("2", open.getKey(), true) == RequestResult.MISSING_PREREQUISITES, "con solo uno de dos prerrequisitos se rechaza");
        TestRunner.check(system.missingPrerequisites("2", "C").toString().equals("[B]"), "indica qué prerrequisito falta");
        TestRunner.check(system.request("2", full.getKey(), true) == RequestResult.MISSING_PREREQUISITES && !full.isWaiting(half),
                "sin prerrequisitos tampoco entra a la lista de espera");
        TestRunner.check(system.suggestAlternatives("2", full.getKey()).isEmpty(), "sin prerrequisitos no se sugieren grupos");
        TestRunner.check(system.request("3", open.getKey(), true) == RequestResult.ENROLLED, "con todos los prerrequisitos se inscribe");
        TestRunner.checkThrows(() -> system.getPrerequisites("Z"), "consultar una asignatura inexistente lanza excepción");
    }
}
