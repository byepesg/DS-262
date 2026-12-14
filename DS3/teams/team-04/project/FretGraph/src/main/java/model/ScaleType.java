package model;

/**
 * Catálogo tipado de fórmulas interválicas para escalas y modos musicales.
 */
public enum ScaleType {
    MAJOR("Mayor (Jónica)", new int[]{0, 2, 4, 5, 7, 9, 11}),
    MINOR_NATURAL("Menor Natural (Eólica)", new int[]{0, 2, 3, 5, 7, 8, 10}),
    MINOR_HARMONIC("Menor Armónica", new int[]{0, 2, 3, 5, 7, 8, 11}),
    MINOR_MELODIC("Menor Melódica", new int[]{0, 2, 3, 5, 7, 9, 11}),
    DORIAN("Dórica", new int[]{0, 2, 3, 5, 7, 9, 10}),
    PHRYGIAN("Frigia", new int[]{0, 1, 3, 5, 7, 8, 10}),
    LYDIAN("Lidia", new int[]{0, 2, 4, 6, 7, 9, 11}),
    MIXOLYDIAN("Mixolidia", new int[]{0, 2, 4, 5, 7, 9, 10}),
    LOCRIAN("Locria", new int[]{0, 1, 3, 5, 6, 8, 10}),
    PENTATONIC_MAJOR("Pentatónica Mayor", new int[]{0, 2, 4, 7, 9}),
    PENTATONIC_MINOR("Pentatónica Menor", new int[]{0, 3, 5, 7, 10}),
    BLUES("Blues", new int[]{0, 3, 5, 6, 7, 10});

    private final String displayName;
    private final int[] intervals;

    ScaleType(String displayName, int[] intervals) {
        this.displayName = displayName;
        this.intervals = intervals;
    }

    public String getDisplayName() {
        return displayName;
    }

    public int[] getIntervals() {
        return intervals.clone();
    }
}