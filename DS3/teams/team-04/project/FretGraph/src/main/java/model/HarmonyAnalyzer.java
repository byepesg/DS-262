package model;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Objects;
import java.util.Set;

/**
 * Motor de análisis armónico que deduce relaciones entre escalas y acordes:
 * 1. Armoniza cualquier escala generando sus acordes diatónicos (tríadas o tétradas).
 * 2. Encuentra qué escalas contienen a un acorde dado.
 * 3. Sugiere los acordes de acompañamiento compatibles dentro de una tonalidad.
 */
public class HarmonyAnalyzer {

    private static final String[] ROMAN_NUMERALS = {"I", "II", "III", "IV", "V", "VI", "VII"};

    /**
     * Armoniza una escala heptatónica (7 notas) construyendo los acordes diatónicos
     * por superposición de terceras (grados 1-3-5 o 1-3-5-7).
     *
     * @param scale      Escala base a armonizar.
     * @param useSeventh true para generar tétradas (acordes con 7ma), false para tríadas.
     * @return Lista ordenada de acordes diatónicos correspondientes a cada grado de la escala.
     */
    public static List<Chord> harmonizeScale(Scale scale, boolean useSeventh) {
        Objects.requireNonNull(scale, "La escala no puede ser nula");
        List<Note> degrees = scale.getOrderedNotes();
        int size = degrees.size();

        if (size < 5) {
            throw new IllegalArgumentException("La escala debe tener al menos 5 notas para armonizarse por terceras");
        }

        List<Chord> diatonicChords = new ArrayList<>(size);
        int chordSize = useSeventh ? 4 : 3;

        for (int i = 0; i < size; i++) {
            Note degreeRoot = degrees.get(i);
            int[] intervals = new int[chordSize];

            // Apilamos notas saltando un grado de la escala: i, i+2, i+4 (y i+6 si es tétrada)
            for (int step = 0; step < chordSize; step++) {
                Note chordTone = degrees.get((i + step * 2) % size);
                intervals[step] = Interval.between(degreeRoot, chordTone);
            }
            Arrays.sort(intervals);

            // Identificamos el nombre técnico del acorde (Mayor, Menor, Dom7, etc.)
            ChordType matchedType = ChordType.matchIntervals(intervals);
            String qualityName = (matchedType != null) ? matchedType.getDisplayName() : "Personalizado";
            String degreeLabel = (i < ROMAN_NUMERALS.length) ? " (" + ROMAN_NUMERALS[i] + ")" : "";

            diatonicChords.add(new Chord(degreeRoot, intervals, qualityName + degreeLabel));
        }

        return diatonicChords;
    }

    /**
     * Busca todas las escalas (de un tipo específico) en las 12 tonalidades que contienen
     * íntegramente todas las notas del acorde dado.
     *
     * @param chord     Acorde a contextualizar.
     * @param scaleType Familia de escalas donde buscar (ej. {@link ScaleType#MAJOR}).
     * @return Lista de escalas compatibles con el acorde.
     */
    public static List<Scale> findCompatibleScales(Chord chord, ScaleType scaleType) {
        Objects.requireNonNull(chord, "El acorde no puede ser nulo");
        Objects.requireNonNull(scaleType, "El tipo de escala no puede ser nulo");

        List<Scale> compatibleScales = new ArrayList<>();
        for (int pc = 0; pc < 12; pc++) {
            Scale candidate = Scale.of(new Note(pc), scaleType);
            // Operación de inclusión de conjuntos en O(N) apoyada en HashSet O(1)
            if (candidate.getNotes().containsAll(chord.getNotes())) {
                compatibleScales.add(candidate);
            }
        }
        return compatibleScales;
    }

    /**
     * Dado un acorde cualquiera, calcula todos los posibles acordes que pueden
     * acompañarlo dentro de las tonalidades mayores a las que pertenece.
     *
     * @param chord      Acorde de partida (ej. Am).
     * @param useSeventh true para sugerir acompañamientos con séptima, false para tríadas.
     * @return Conjunto sin duplicados de acordes compatibles para progresiones.
     */
    public static Set<Chord> suggestAccompanimentChords(Chord chord, boolean useSeventh) {
        List<Scale> parentScales = findCompatibleScales(chord, ScaleType.MAJOR);
        Set<Chord> suggestions = new LinkedHashSet<>();

        for (Scale scale : parentScales) {
            suggestions.addAll(harmonizeScale(scale, useSeventh));
        }
        return suggestions;
    }
    /**
     * Representa un acorde sugerido por intercambio modal junto con su escala paralela de origen.
     */
    public record BorrowedChordSuggestion(Chord chord, String sourceMode) {
        @Override
        public String toString() {
            return chord.getRoot().getName() + " " + chord.getQuality() + " [Prestado de " + sourceMode + "]";
        }
    }

    /**
     * Calcula los acordes de intercambio modal disponibles para una tónica mayor,
     * tomando prestados los acordes de su escala menor natural paralela (Eólica)
     * que no existen en la tonalidad mayor original.
     *
     * Ejemplo para C Mayor: sugiere Eb Maj7 (bIIIMaj7), Fm7 (iv7), Ab Maj7 (bVIMaj7), Bb7 (bVII7).
     *
     * @param tonic      Nota tónica de la tonalidad principal (ej. C).
     * @param useSeventh true para tétradas, false para tríadas.
     * @return Lista de acordes prestados listos para enriquecer progresiones.
     */
    public static List<BorrowedChordSuggestion> suggestBorrowedChords(Note tonic, boolean useSeventh) {
        Objects.requireNonNull(tonic, "La tónica no puede ser nula");

        Scale majorScale = Scale.of(tonic, ScaleType.MAJOR);
        Scale parallelMinor = Scale.of(tonic, ScaleType.MINOR_NATURAL);

        // Acordes propios de la tonalidad mayor (para excluirlos y quedarnos solo con los nuevos colores)
        Set<Chord> nativeChords = new java.util.HashSet<>(harmonizeScale(majorScale, useSeventh));
        List<Chord> minorChords = harmonizeScale(parallelMinor, useSeventh);

        List<BorrowedChordSuggestion> borrowed = new ArrayList<>();
        for (Chord candidate : minorChords) {
            if (!nativeChords.contains(candidate)) {
                borrowed.add(new BorrowedChordSuggestion(
                        candidate,
                        tonic.getName() + " " + ScaleType.MINOR_NATURAL.getDisplayName()
                ));
            }
        }
        return borrowed;
    }
}