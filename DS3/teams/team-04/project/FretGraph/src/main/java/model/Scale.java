package model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Representa una escala musical inmutable.
 * Mantiene tanto una lista ordenada de grados (para armonización) como un
 * {@link Set} inmutable (para búsquedas O(1) de pertenencia en el mástil).
 */
public class Scale {
    private final Note root;
    private final List<Note> orderedNotes;
    private final Set<Note> notes;
    private final String name;
    private final ScaleType type;

    public Scale(Note root, int[] intervals, String name) {
        this(root, intervals, name, inferType(name));
    }

    private Scale(Note root, int[] intervals, String name, ScaleType type) {
        this.root = Objects.requireNonNull(root, "La nota raíz no puede ser nula");
        this.name = Objects.requireNonNull(name, "El nombre no puede ser nulo");
        this.type = type;

        List<Note> tempOrdered = new ArrayList<>(intervals.length);
        Set<Note> tempSet = new HashSet<>(intervals.length);

        for (int interval : intervals) {
            Note n = root.transpose(interval);
            tempOrdered.add(n);
            tempSet.add(n);
        }

        this.orderedNotes = Collections.unmodifiableList(tempOrdered);
        this.notes = Collections.unmodifiableSet(tempSet);
    }

    /**
     * Método fábrica universal basado en el catálogo {@link ScaleType}.
     */
    public static Scale of(Note root, ScaleType type) {
        Objects.requireNonNull(type, "El tipo de escala no puede ser nulo");
        return new Scale(root, type.getIntervals(), type.getDisplayName(), type);
    }

    private static ScaleType inferType(String name) {
        if (name == null) return null;
        String upper = name.toUpperCase();
        if (upper.contains("DÓRIC") || upper.contains("DORIC")) return ScaleType.DORIAN;
        if (upper.contains("FRIGI") || upper.contains("PHRYGIAN")) return ScaleType.PHRYGIAN;
        if (upper.contains("LIDI") || upper.contains("LYDIAN")) return ScaleType.LYDIAN;
        if (upper.contains("MIXOLIDI")) return ScaleType.MIXOLYDIAN;
        if (upper.contains("LOCRI")) return ScaleType.LOCRIAN;
        if (upper.contains("EÓLIC") || upper.contains("EOLIC") || upper.contains("MENOR NATURAL")) return ScaleType.MINOR_NATURAL;
        if (upper.contains("ARMÓNIC") || upper.contains("ARMONIC")) return ScaleType.MINOR_HARMONIC;
        if (upper.contains("MELÓDIC") || upper.contains("MELODIC")) return ScaleType.MINOR_MELODIC;
        if (upper.contains("PENTATÓNICA MENOR")) return ScaleType.PENTATONIC_MINOR;
        if (upper.contains("PENTATÓNICA MAYOR")) return ScaleType.PENTATONIC_MAJOR;
        if (upper.contains("BLUES")) return ScaleType.BLUES;
        if (upper.contains("MAYOR") || upper.contains("JÓNIC")) return ScaleType.MAJOR;
        return null;
    }

    // Métodos de compatibilidad con versiones anteriores
    public static Scale major(Note root)        { return of(root, ScaleType.MAJOR); }
    public static Scale minorNatural(Note root) { return of(root, ScaleType.MINOR_NATURAL); }

    public Set<Note> getNotes() { return notes; }
    public List<Note> getOrderedNotes() { return orderedNotes; }
    public Note getRoot() { return root; }
    public String getName() { return name; }
    public ScaleType getType() { return type; }

    @Override
    public String toString() {
        return root.getName() + " " + name + " " + orderedNotes;
    }
}