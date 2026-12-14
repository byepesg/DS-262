public class SampleData
{
    public static RegistrationSystem create() {
        RegistrationSystem system = new RegistrationSystem();
        system.addGroup(group("1000004", "Cálculo Diferencial", "Gr-1", 2, "LUN", 7, 9));
        system.addGroup(group("1000004", "Cálculo Diferencial", "Gr-2", 1, "MAR", 9, 11));
        system.addGroup(group("1000004", "Cálculo Diferencial", "Gr-3", 3, "JUE", 14, 16));
        system.addGroup(group("1000003", "Álgebra Lineal", "Gr-1", 3, "LUN", 8, 10));
        system.addGroup(group("1000003", "Álgebra Lineal", "Gr-2", 2, "VIE", 7, 9));
        system.addStudent(new Student("2024101", "Ana",    true,  3.8, false, 40.0, 0.0));
        system.addStudent(new Student("2024102", "Carla",  false, 4.1, false, 92.0, 0.0));
        system.addStudent(new Student("2024103", "Daniel", false, 3.9, false, 85.0, 0.0));
        system.addStudent(new Student("2024104", "Elena",  false, 4.3, false, 55.0, 7.5));
        system.addStudent(new Student("2024105", "Felipe", false, 4.0, false, 35.0, 6.0));
        addPrerequisiteExamples(system);
        return system;
    }

    // Plan de estudios ficticio para la demostración; no es la malla oficial.
    private static void addPrerequisiteExamples(RegistrationSystem system) {
        system.addGroup(group("1000005", "Cálculo Integral", "Gr-1", 1, "MIE", 7, 9));
        system.addGroup(group("1000006", "Cálculo en Varias Variables", "Gr-1", 2, "JUE", 7, 9));
        system.addPrerequisite("1000005", "1000004");
        system.addPrerequisite("1000006", "1000005");
        system.addPrerequisite("1000006", "1000003");

        Student gabriela = new Student("2024106", "Gabriela", false, 4.2, false, 60.0, 7.0);
        gabriela.addApprovedCourse("1000004");
        Student hugo = new Student("2024107", "Hugo", false, 3.7, false, 65.0, 6.5);
        hugo.addApprovedCourse("1000004");
        hugo.addApprovedCourse("1000003");
        hugo.addApprovedCourse("1000005");
        system.addStudent(gabriela);
        system.addStudent(hugo);
    }

    private static CourseGroup group(String code, String name, String number, int capacity,
                                     String day, int start, int end) {
        CourseGroup group = new CourseGroup(code, name, number, capacity);
        group.addTimeSlot(new TimeSlot(day, start, end));
        return group;
    }
}
