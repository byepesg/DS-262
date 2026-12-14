package util;

import model.Note;
import model.Scale;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/**
 * Formateador ortográfico de notas musicales (Enarmonía Contextual).
 *
 * Mientras que {@link Note} opera internamente con enteros cromáticos (0-11)
 * para garantizar búsquedas O(1), esta utilidad determina si una alteración
 * debe escribirse con sostenidos (#) o bemoles (b) según el contexto tonal,
 * evitando repetir letras consecutivas en escalas diatónicas.
 */
public final class NoteFormatter {

    private static final String[] LETTERS = {"C", "D", "E", "F", "G", "A", "B"};
    private static final int[] NATURAL_PITCH_CLASSES = {0, 2, 4, 5, 7, 9, 11};

    private static final String[] FLAT_NAMES = {
        "C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"
    };

    private NoteFormatter() {}

    /**
     * Formatea una nota usando bemoles o sostenidos según preferencia explícita.
     *
     * @param note      Nota a formatear.
     * @param preferFlat true para usar bemoles (Db, Eb...), false para sostenidos (C#, D#...).
     * @return Nombre ortográfico de la nota.
     */
    public static String format(Note note, boolean preferFlat) {
        Objects.requireNonNull(note, "La nota no puede ser nula");
        int pc = note.getPitchClass();
        return preferFlat ? FLAT_NAMES[pc] : MusicConstants.nameOf(pc);
    }

    /**
     * Construye un diccionario ortográfico exacto para una escala heptatónica (7 notas),
     * asignando una letra distinta (C, D, E, F, G, A, B) a cada grado y calculando
     * su alteración exacta (#, b, ##, bb).
     *
     * Ejemplo en Fa Mayor (F, G, A, 10, C, D, E):
     * El grado 4 recibe la letra 'B' (natural = 11); como la nota es 10, retorna "Bb" en lugar de "A#".
     *
     * @param scale Escala diatónica de 7 notas.
     * @return Mapa de cada {@link Note} de la escala hacia su nombre ortográfico correcto.
     */
    public static Map<Note, String> spellScale(Scale scale) {
        Objects.requireNonNull(scale, "La escala no puede ser nula");
        List<Note> degrees = scale.getOrderedNotes();

        if (degrees.size() != 7) {
            // Para escalas no heptatónicas (ej. pentatónicas o blues), usamos regla por tónica
            boolean flatKey = isFlatTonic(scale.getRoot());
            Map<Note, String> fallback = new HashMap<>();
            for (Note n : degrees) {
                fallback.put(n, format(n, flatKey));
            }
            return fallback;
        }

        // Encontramos el índice de la letra base de la tónica (0=C .. 6=B)
        int rootLetterIdx = findClosestNaturalLetterIndex(degrees.get(0).getPitchClass(), isFlatTonic(degrees.get(0)));
        Map<Note, String> spelledMap = new HashMap<>(7);

        for (int i = 0; i < 7; i++) {
            Note degreeNote = degrees.get(i);
            int letterIdx = (rootLetterIdx + i) % 7;
            String baseLetter = LETTERS[letterIdx];
            int naturalPc = NATURAL_PITCH_CLASSES[letterIdx];

            // Calculamos la diferencia en semitonos (-2 a +2) respecto a la nota natural
            int diff = degreeNote.getPitchClass() - naturalPc;
            if (diff > 6) diff -= 12;
            if (diff < -6) diff += 12;

            String accidental = switch (diff) {
                case -2 -> "bb";
                case -1 -> "b";
                case 0  -> "";
                case 1  -> "#";
                case 2  -> "##";
                default -> "";
            };

            spelledMap.put(degreeNote, baseLetter + accidental);
        }

        return spelledMap;
    }

    /**
     * Formatea una lista completa de notas aplicando la ortografía correcta de la escala dada.
     */
    public static List<String> formatScaleNotes(Scale scale) {
        Map<Note, String> dictionary = spellScale(scale);
        return scale.getOrderedNotes().stream()
                .map(n -> dictionary.getOrDefault(n, n.getName()))
                .toList();
    }

    private static boolean isFlatTonic(Note root) {
        int pc = root.getPitchClass();
        // F (5), Bb (10), Eb (3), Ab (8), Db (1), Gb (6) usan bemoles convencionalmente
        return pc == 5 || pc == 10 || pc == 3 || pc == 8 || pc == 1 || pc == 6;
    }

    private static int findClosestNaturalLetterIndex(int pitchClass, boolean preferFlat) {
        for (int i = 0; i < 7; i++) {
            if (NATURAL_PITCH_CLASSES[i] == pitchClass) return i;
        }
        int targetNatural = Math.floorMod(pitchClass + (preferFlat ? 1 : -1), 12);
        for (int i = 0; i < 7; i++) {
            if (NATURAL_PITCH_CLASSES[i] == targetNatural) return i;
        }
        return 0;
    }
}