package model;

import java.util.Collections;
import java.util.HashSet;
import java.util.Objects;
import java.util.Set;

/**
 * Representa un acorde musical inmutable definido por su nota fundamental (root),
 * su cualidad y el conjunto único de notas que lo componen.
 */
public class Chord {
    private final Note root;
    private final Set<Note> notes;
    private final String quality;
    private final ChordType type;

    public Chord(Note root, int[] intervals, String quality) {
        this(root, intervals, quality, null);
    }

    private Chord(Note root, int[] intervals, String quality, ChordType type) {
        this.root = Objects.requireNonNull(root, "La nota raíz no puede ser nula");
        this.quality = Objects.requireNonNull(quality, "La cualidad no puede ser nula");
        this.type = type;
        Objects.requireNonNull(intervals, "Los intervalos no pueden ser nulos");
        Set<Note> tempNotes = new HashSet<>();
        for (int interval : intervals) {
            tempNotes.add(root.transpose(interval));
        }
        this.notes = Collections.unmodifiableSet(tempNotes);
    }

    /**
     * Método fábrica universal basado en el catálogo {@link ChordType}.
     */
    public static Chord of(Note root, ChordType type) {
        Objects.requireNonNull(type, "El tipo de acorde no puede ser nulo");
        return new Chord(root, type.getIntervals(), type.getDisplayName(), type);
    }

    // Métodos de compatibilidad con versiones anteriores
    public static Chord major(Note root)  { return of(root, ChordType.MAJOR); }
    public static Chord minor(Note root)  { return of(root, ChordType.MINOR); }
    public static Chord major7(Note root) { return of(root, ChordType.MAJOR_7); }

    public Set<Note> getNotes() { return notes; }
    public Note getRoot() { return root; }
    public String getQuality() { return quality; }
    public ChordType getType() { return type; }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Chord chord)) return false;
        return Objects.equals(root, chord.root) && Objects.equals(notes, chord.notes);
    }

    @Override
    public int hashCode() {
        return Objects.hash(root, notes);
    }

    @Override
    public String toString() {
        return root.getName() + " " + quality + " " + notes;
    }
}