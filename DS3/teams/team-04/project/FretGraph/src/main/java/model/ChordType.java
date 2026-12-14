package model;

/**
 * Catálogo tipado de fórmulas interválicas para la construcción de acordes.
 * Cada constante encapsula su nombre descriptivo y sus intervalos en semitonos
 * respecto a la nota fundamental (root).
 */
public enum ChordType {
    MAJOR("Mayor", new int[]{0, 4, 7}),
    MINOR("Menor", new int[]{0, 3, 7}),
    DIMINISHED("Disminuido", new int[]{0, 3, 6}),
    AUGMENTED("Aumentado", new int[]{0, 4, 8}),
    SUS2("Sus2", new int[]{0, 2, 7}),
    SUS4("Sus4", new int[]{0, 5, 7}),
    MAJOR_7("Mayor 7", new int[]{0, 4, 7, 11}),
    DOMINANT_7("Dominante 7", new int[]{0, 4, 7, 10}),
    MINOR_7("Menor 7", new int[]{0, 3, 7, 10}),
    HALF_DIM_7("Semidisminuido m7b5", new int[]{0, 3, 6, 10}),
    DIMINISHED_7("Disminuido 7", new int[]{0, 3, 6, 9}),
    ADD9("Add9", new int[]{0, 2, 4, 7}),
    DOMINANT_9("Dominante 9", new int[]{0, 2, 4, 7, 10});

    private final String displayName;
    private final int[] intervals;

    ChordType(String displayName, int[] intervals) {
        this.displayName = displayName;
        this.intervals = intervals;
    }

    public String getDisplayName() {
        return displayName;
    }

    /**
     * Retorna una copia defensiva del arreglo de intervalos para preservar la inmutabilidad.
     */
    public int[] getIntervals() {
        return intervals.clone();
    }

    /**
     * Identifica el tipo de acorde que corresponde exactamente a un conjunto de intervalos
     * normalizados desde su fundamental (0..11).
     *
     * @param normalizedIntervals Arreglo ordenado de intervalos desde 0.
     * @return El {@link ChordType} coincidente, o {@code null} si es un acorde no catalogado.
     */
    public static ChordType matchIntervals(int[] normalizedIntervals) {
        for (ChordType type : values()) {
            if (java.util.Arrays.equals(type.intervals, normalizedIntervals)) {
                return type;
            }
        }
        return null;
    }
}