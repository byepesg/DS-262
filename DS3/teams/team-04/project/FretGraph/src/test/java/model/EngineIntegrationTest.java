package model;

import org.junit.jupiter.api.Test;
import util.NoteFormatter;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class EngineIntegrationTest {

    @Test
    void voicingFinderGeneraDigitacionesConPodaDeApertura() {
        Fretboard board = new Fretboard(Tuning.standard(), 12);
        Chord cMaj = Chord.of(new Note(0), ChordType.MAJOR);
        VoicingFinder finder = new VoicingFinder(board, 4);

        List<VoicingScore> voicings = finder.findVoicings(cMaj, 3);

        assertFalse(voicings.isEmpty(), "Debe generar al menos una digitación para C Mayor");
        assertTrue(voicings.size() <= 3, "No debe exceder el límite de candidatos solicitado");
        assertFalse(voicings.get(0).getPositions().isEmpty());
    }

    @Test
    void progressionOptimizerEncuentraRutaOptimaConDijkstra() {
        Fretboard board = new Fretboard(Tuning.standard(), 12);
        VoicingFinder finder = new VoicingFinder(board, 4);
        List<Chord> progression = List.of(
                Chord.of(new Note(0), ChordType.MAJOR), // C
                Chord.of(new Note(7), ChordType.MAJOR), // G
                Chord.of(new Note(9), ChordType.MINOR), // Am
                Chord.of(new Note(5), ChordType.MAJOR)  // F
        );

        ProgressionOptimizer optimizer = new ProgressionOptimizer(finder, 5);
        List<VoicingScore> optimalPath = optimizer.findOptimalProgression(progression);

        assertEquals(4, optimalPath.size(), "La ruta debe contener un voicing por cada acorde");
        optimalPath.forEach(voicing -> assertNotNull(voicing));
    }

    @Test
    void chordIdentifierReconoceFundamentalEInversion() {
        Fretboard board = new Fretboard(Tuning.standard(), 12);
        // C/E: bajo en 6ta cuerda al aire (E2)
        List<int[]> posturaInvertida = List.of(
                new int[]{0, 0},
                new int[]{1, 3},
                new int[]{2, 2},
                new int[]{3, 0},
                new int[]{4, 1}
        );

        List<ChordIdentifier.IdentifiedChord> resultados =
                ChordIdentifier.identifyFromPositions(board, posturaInvertida);

        assertFalse(resultados.isEmpty());
        boolean detectoPrimeraInversion = resultados.stream()
                .anyMatch(r -> r.toString().contains("C Mayor") && r.toString().contains("/ E"));
        assertTrue(detectoPrimeraInversion, "Debe identificar C/E como primera inversión");
    }

    @Test
    void afinacionReentranteUkeleleDetectaBajoReal() {
        // Ukelele estándar: G4(67), C4(60), E4(64), A4(69)
        Tuning ukuleleTuning = Tuning.fromMidi(new int[]{67, 60, 64, 69});
        Fretboard ukulele = new Fretboard(ukuleleTuning, 12);
        List<int[]> ukeCMajor = List.of(
                new int[]{0, 0},
                new int[]{1, 0},
                new int[]{2, 0},
                new int[]{3, 3}
        );

        List<ChordIdentifier.IdentifiedChord> resultados =
                ChordIdentifier.identifyFromPositions(ukulele, ukeCMajor);

        assertFalse(resultados.isEmpty());
        boolean detectoEstadoFundamental = resultados.stream()
                .anyMatch(r -> r.toString().contains("C Mayor") && r.toString().contains("Fundamental"));
        assertTrue(detectoEstadoFundamental, "Debe reconocer C Mayor fundamental pese a la 4ta cuerda aguda");
    }

    @Test
    void scaleTreeRecorreBFSYLocalizaAcordeConDFS() {
        Note rootC = new Note(0);
        ScaleTree tree = new ScaleTree(rootC);

        List<ScaleTree.ScaleNode> bfsNodes = tree.traverseBFS();
        assertTrue(bfsNodes.size() >= 8, "Debe incluir la escala madre, sus modos y pentatónicas derivadas");

        Chord dMin7 = Chord.of(new Note(2), ChordType.MINOR_7);
        ScaleTree.ScaleNode encontrado = tree.findScaleForChordDFS(dMin7);
        assertNotNull(encontrado, "DFS debe encontrar una escala que contenga Dm7");
    }

    @Test
    void harmonyAnalyzerYNoteFormatterResuelvenArmoniaYEnarmonia() {
        Note rootC = new Note(0);
        Scale cMajor = Scale.of(rootC, ScaleType.MAJOR);
        List<Chord> diatonicos = HarmonyAnalyzer.harmonizeScale(cMajor, false);
        assertEquals(7, diatonicos.size());

        assertFalse(HarmonyAnalyzer.suggestBorrowedChords(rootC, false).isEmpty());

        Scale fMajor = Scale.of(new Note(5), ScaleType.MAJOR);
        List<String> notasFormateadas = NoteFormatter.formatScaleNotes(fMajor);
        assertTrue(notasFormateadas.contains("Bb"), "Fa Mayor debe escribirse con Bb y no con A#");
    }
}