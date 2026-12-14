package model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Motor de reconocimiento inverso de acordes (Mástil -> Teoría Musical).
 * Dada una lista de coordenadas físicas [cuerda, traste] o un conjunto de notas,
 * deduce todos los posibles nombres de acorde e inversiones que corresponden a dicha postura.
 */
public class ChordIdentifier {

    /**
     * Resultado del análisis inverso de una digitación.
     *
     * @param chord     Acorde identificado con su fundamental y cualidad.
     * @param bassNote  Nota más grave que suena en la postura física.
     * @param inversion Descripción de la inversión ("Estado Fundamental" o "Inversión /Bajo").
     */
    public record IdentifiedChord(Chord chord, Note bassNote, String inversion) {
        @Override
        public String toString() {
            String base = chord.getRoot().getName() + " " + chord.getQuality();
            return bassNote.equals(chord.getRoot())
                    ? base + " (Estado Fundamental)"
                    : base + " / " + bassNote.getName() + " (" + inversion + ")";
        }
    }

    /**
     * Identifica qué acorde(s) se están formando a partir de coordenadas físicas en el mástil.
     *
     * @param board     Mástil de referencia.
     * @param positions Lista de pares [índiceCuerda, traste] pisados o al aire.
     * @return Lista de acordes candidatos (priorizando aquellos cuya fundamental coincide con el bajo).
     */
    public static List<IdentifiedChord> identifyFromPositions(Fretboard board, List<int[]> positions) {
        Objects.requireNonNull(board, "El Fretboard no puede ser nulo");
        Objects.requireNonNull(positions, "Las posiciones no pueden ser nulas");

        if (positions.isEmpty()) {
            return Collections.emptyList();
        }

        int lowestMidi = Integer.MAX_VALUE;
        Note bassNote = null;
        Set<Note> uniqueNotes = new LinkedHashSet<>();

        for (int[] pos : positions) {
            int stringIdx = pos[0];
            int fret = pos[1];
            Note note = board.noteAt(stringIdx, fret);
            int midi = board.midiAt(stringIdx, fret);
            uniqueNotes.add(note);

            if (midi < lowestMidi) {
                lowestMidi = midi;
                bassNote = note;
            }
        }

        return identifyFromNotes(uniqueNotes, bassNote);
    }

    /**
     * Identifica posibles acordes a partir de un conjunto de notas únicas y una nota en el bajo.
     *
     * @param notes    Conjunto de notas presentes.
     * @param bassNote Nota más grave (puede ser null si no hay contexto físico).
     * @return Lista de {@link IdentifiedChord} ordenados poniendo primero los de estado fundamental.
     */
    public static List<IdentifiedChord> identifyFromNotes(Set<Note> notes, Note bassNote) {
        Objects.requireNonNull(notes, "El conjunto de notas no puede ser nulo");
        if (notes.size() < 3) {
            return Collections.emptyList();
        }

        List<IdentifiedChord> rootPositionMatches = new ArrayList<>();
        List<IdentifiedChord> inversionMatches = new ArrayList<>();

        // Probamos cada nota única como candidata a fundamental (root) del acorde
        for (Note candidateRoot : notes) {
            List<Integer> intervalList = new ArrayList<>(notes.size());
            for (Note n : notes) {
                intervalList.add(Interval.between(candidateRoot, n));
            }
            Collections.sort(intervalList);

            int[] normalizedIntervals = intervalList.stream().mapToInt(Integer::intValue).toArray();
            ChordType matchedType = ChordType.matchIntervals(normalizedIntervals);

            if (matchedType != null) {
                Chord identified = Chord.of(candidateRoot, matchedType);
                Note effectiveBass = (bassNote != null) ? bassNote : candidateRoot;

                if (effectiveBass.equals(candidateRoot)) {
                    rootPositionMatches.add(new IdentifiedChord(identified, effectiveBass, "Estado Fundamental"));
                } else {
                    String invLabel = determineInversionLabel(Interval.between(candidateRoot, effectiveBass));
                    inversionMatches.add(new IdentifiedChord(identified, effectiveBass, invLabel));
                }
            }
        }

        // Priorizamos las interpretaciones en estado fundamental sobre las inversiones
        List<IdentifiedChord> allMatches = new ArrayList<>(rootPositionMatches.size() + inversionMatches.size());
        allMatches.addAll(rootPositionMatches);
        allMatches.addAll(inversionMatches);
        return allMatches;
    }

    private static String determineInversionLabel(int bassIntervalFromRoot) {
        return switch (bassIntervalFromRoot) {
            case 3, 4 -> "1ra Inversión (3ra en el bajo)";
            case 6, 7, 8 -> "2da Inversión (5ta en el bajo)";
            case 9, 10, 11 -> "3ra Inversión (7ma en el bajo)";
            default -> "Inversión";
        };
    }
}