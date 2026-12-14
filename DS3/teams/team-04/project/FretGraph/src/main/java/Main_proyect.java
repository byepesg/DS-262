import model.*;
import java.util.List;
import java.util.Set;

/**
 * Demostración integral de FretGraph Engine (Fases 1, 2 y 3).
 * Prueba el modelado físico, teoría musical, análisis armónico,
 * árboles de escalas (BFS/DFS) y optimización de progresiones (Grafos + Dijkstra).
 */
public class Main_proyect {
    public static void main(String[] args) {

        // =========================================================================
        // FASE 1: NÚCLEO CROMÁTICO Y MÁSTIL PRECOMPUTADO (Matriz 2D O(1))
        // =========================================================================
        Tuning tuning = Tuning.standard(); // E A D G B E
        Fretboard board = new Fretboard(tuning, 12);

        System.out.println("=== FASE 1: Mástil y Aritmética Modular ===");
        System.out.println("Cuerda 6 (S0), traste 5 -> " + board.noteAt(0, 5)); // A
        System.out.println("Intervalo entre C y G -> " + Interval.between(new Note(0), new Note(7))
                + " semitonos (" + Interval.nameOf(7) + ")");

        // =========================================================================
        // FASE 2: TEORÍA MUSICAL (Sets) Y DIGITACIONES (Backtracking + Min-Heap)
        // =========================================================================
        Note rootC = new Note(0); // C
        Chord cMaj = Chord.of(rootC, ChordType.MAJOR);
        VoicingFinder finder = new VoicingFinder(board, 4);

        System.out.println("\n=== FASE 2: Top 3 Digitaciones Individuales para C Mayor ===");
        List<VoicingScore> cVoicings = finder.findVoicings(cMaj, 3);
        for (int i = 0; i < cVoicings.size(); i++) {
            System.out.println("  " + (i + 1) + ". " + cVoicings.get(i));
        }

        // =========================================================================
        // FASE 2.5: INTELIGENCIA ARMÓNICA (Acompañamientos automáticos)
        // =========================================================================
        Scale cMajorScale = Scale.of(rootC, ScaleType.MAJOR);
        System.out.println("\n=== ANÁLISIS ARMÓNICO: Acordes diatónicos de C Mayor ===");
        List<Chord> diatonicChords = HarmonyAnalyzer.harmonizeScale(cMajorScale, false);
        diatonicChords.forEach(chord -> System.out.println("  - " + chord));

        // =========================================================================
        // FASE 3A: ÁRBOL DE ESCALAS Y MODOS (Árbol N-ario + BFS / DFS)
        // =========================================================================
        System.out.println("\n=== FASE 3A: Árbol Jerárquico de Escalas (C Mayor) ===");
        ScaleTree scaleTree = new ScaleTree(rootC);

        System.out.println("Recorrido BFS (Nivel 0: Madre -> Nivel 1: Modos -> Nivel 2: Pentatónicas):");
        List<ScaleTree.ScaleNode> bfsNodes = scaleTree.traverseBFS();
        for (int i = 0; i < Math.min(8, bfsNodes.size()); i++) {
            System.out.println("  * " + bfsNodes.get(i));
        }

        // Búsqueda DFS de una escala dentro del árbol que contenga el acorde Dm7
        Chord dMin7 = Chord.of(new Note(2), ChordType.MINOR_7);
        ScaleTree.ScaleNode foundNode = scaleTree.findScaleForChordDFS(dMin7);
        System.out.println("Búsqueda DFS para encajar " + dMin7 + " -> Encontrado en: " + foundNode);

        // =========================================================================
        // FASE 3B: GRAFO DE VOICE LEADING (DAG por capas + Dijkstra)
        // =========================================================================
        System.out.println("\n=== FASE 3B: Optimización de Progresión (C -> G -> Am -> F) ===");
        List<Chord> progression = List.of(
                Chord.of(new Note(0), ChordType.MAJOR), // C
                Chord.of(new Note(7), ChordType.MAJOR), // G
                Chord.of(new Note(9), ChordType.MINOR), // Am
                Chord.of(new Note(5), ChordType.MAJOR)  // F
        );

        // Evaluamos los 5 mejores candidatos por cada acorde y Dijkstra elige la ruta más fluida
        ProgressionOptimizer optimizer = new ProgressionOptimizer(finder, 5);
        List<VoicingScore> optimalPath = optimizer.findOptimalProgression(progression);

        for (int i = 0; i < progression.size(); i++) {
            System.out.printf("  Paso %d (%-10s) -> %s%n",
                    (i + 1),
                    progression.get(i).getRoot() + " " + progression.get(i).getQuality(),
                    optimalPath.get(i));
        }
        
        // =========================================================================
        // FASE 4A: IDENTIFICACIÓN INVERSA DE ACORDES (Mástil -> Teoría)
        // =========================================================================
        System.out.println("\n=== FASE 4A: Identificación Inversa desde Coordenadas ===");
        // Tomamos el Top 1 voicing que encontró el motor para C Mayor y le pedimos que lo reconozca
        List<int[]> posturaDesconocida = cVoicings.get(0).getPositions();
        List<ChordIdentifier.IdentifiedChord> reconocidos =
                ChordIdentifier.identifyFromPositions(board, posturaDesconocida);
        reconocidos.forEach(r -> System.out.println("  -> Detectado: " + r));

        // Probamos también una inversión: C/E (tocando la 6ta cuerda al aire E como bajo)
        List<int[]> posturaInvertida = List.of(
                new int[]{0, 0}, // E (6ta al aire)
                new int[]{1, 3}, // C
                new int[]{2, 2}, // E
                new int[]{3, 0}, // G
                new int[]{4, 1}  // C
        );
        System.out.println("Postura con bajo en cuerda 6 al aire:");
        ChordIdentifier.identifyFromPositions(board, posturaInvertida)
                .forEach(r -> System.out.println("  -> Detectado: " + r));

        // =========================================================================
        // FASE 4B: INTERCAMBIO MODAL (Acordes Prestados)
        // =========================================================================
        System.out.println("\n=== FASE 4B: Acordes Prestados (Intercambio Modal para C Mayor) ===");
        HarmonyAnalyzer.suggestBorrowedChords(rootC, false)
                .forEach(b -> System.out.println("  * " + b));

        // =========================================================================
        // FASE 4C: ENARMONÍA CONTEXTUAL Y REGISTRO MIDI (Octavas Reales)
        // =========================================================================
        System.out.println("\n=== FASE 4C: Enarmonía Contextual (Fa Mayor) ===");
        Scale fMajor = Scale.of(new Note(5), ScaleType.MAJOR);
        System.out.println("Sin formatear (PitchClass puro): " + fMajor.getOrderedNotes());
        System.out.println("Con NoteFormatter (Ortografía):  " + util.NoteFormatter.formatScaleNotes(fMajor));

        System.out.println("\n=== FASE 4D: Detección de Bajo Real en Afinación Reentrante (Ukelele) ===");
        // Ukelele estándar: G4(67), C4(60), E4(64), A4(69) -> La 4ta cuerda es más aguda que la 3ra
        Tuning ukuleleTuning = Tuning.fromMidi(new int[]{67, 60, 64, 69});
        Fretboard ukulele = new Fretboard(ukuleleTuning, 12);
        // Acorde de Do Mayor en ukelele: [0, 0, 0, 3] -> G4, C4, E4, C5
        List<int[]> ukeCMajor = List.of(new int[]{0, 0}, new int[]{1, 0}, new int[]{2, 0}, new int[]{3, 3});
        ChordIdentifier.identifyFromPositions(ukulele, ukeCMajor)
                .forEach(r -> System.out.println("  -> Ukelele [0,0,0,3]: " + r));
    }
}