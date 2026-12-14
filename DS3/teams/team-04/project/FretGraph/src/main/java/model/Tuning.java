package model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;

/**
 * Representa la afinación del instrumento tanto en clases de altura (0-11)
 * como en registro absoluto MIDI (ej. E2 = 40, A2 = 45, D3 = 50, G3 = 55, B3 = 59, E4 = 64).
 */
public class Tuning {
    private final List<Note> openStrings;
    private final List<Integer> openMidiNotes;

    /**
     * Constructor original basado en pitch classes (0-11).
     * Asigna octavas ascendentes estándar automáticamente a partir de la octava 2 (MIDI 36+).
     */
    public Tuning(int[] pitchClasses) {
        Objects.requireNonNull(pitchClasses, "El arreglo de afinación no puede ser nulo");
        if (pitchClasses.length == 0) {
            throw new IllegalArgumentException("La afinación debe tener al menos una cuerda");
        }
        List<Note> tempNotes = new ArrayList<>(pitchClasses.length);
        List<Integer> tempMidi = new ArrayList<>(pitchClasses.length);

        int currentOctaveBase = 36; // C2
        int prevPc = -1;
        for (int pc : pitchClasses) {
            int normalizedPc = Math.floorMod(pc, 12);
            if (prevPc != -1 && normalizedPc <= prevPc) {
                currentOctaveBase += 12;
            }
            tempNotes.add(new Note(normalizedPc));
            tempMidi.add(currentOctaveBase + normalizedPc);
            prevPc = normalizedPc;
        }

        this.openStrings = Collections.unmodifiableList(tempNotes);
        this.openMidiNotes = Collections.unmodifiableList(tempMidi);
    }

    /**
     * Constructor avanzado con alturas MIDI exactas (ideal para afinaciones reentrantes
     * como el ukelele g4-C4-E4-A4 = {67, 60, 64, 69} o guitarras de 7/8 cuerdas).
     *
     * @param midiPitchClasses Arreglo de números de nota MIDI (0-127) de cada cuerda al aire.
     * @return Instancia de {@link Tuning} con precisión de octava.
     */
    public static Tuning fromMidi(int[] midiPitchClasses) {
        Objects.requireNonNull(midiPitchClasses, "El arreglo MIDI no puede ser nulo");
        return new Tuning(midiPitchClasses, true);
    }

    private Tuning(int[] midiNotes, boolean isMidi) {
        List<Note> tempNotes = new ArrayList<>(midiNotes.length);
        List<Integer> tempMidi = new ArrayList<>(midiNotes.length);
        for (int midi : midiNotes) {
            tempNotes.add(new Note(Math.floorMod(midi, 12)));
            tempMidi.add(midi);
        }
        this.openStrings = Collections.unmodifiableList(tempNotes);
        this.openMidiNotes = Collections.unmodifiableList(tempMidi);
    }

    public static Tuning standard() {
        // Guitarra estándar E2(40) A2(45) D3(50) G3(55) B3(59) E4(64)
        return fromMidi(new int[]{40, 45, 50, 55, 59, 64});
    }

    public int stringCount() { return openStrings.size(); }

    public Note openString(int stringIndex) { return openStrings.get(stringIndex); }

    /**
     * @return Número de nota MIDI de la cuerda al aire (ej. 40 = E2).
     */
    public int openMidiAt(int stringIndex) { return openMidiNotes.get(stringIndex); }
}