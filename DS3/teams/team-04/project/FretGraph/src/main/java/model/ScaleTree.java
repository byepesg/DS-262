package model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedList;
import java.util.List;
import java.util.Objects;
import java.util.Queue;

/**
 * Árbol N-ario que organiza jerárquicamente una escala madre y sus modos derivados
 * mediante rotación modular de intervalos.
 *
 * Permite explorar parentescos armónicos utilizando recorridos en anchura (BFS)
 * y en profundidad (DFS).
 */
public class ScaleTree {

    private static final String[] MAJOR_MODE_NAMES = {
        "Jónico (Mayor)", "Dórico", "Frigio", "Lidio", "Mixolidio", "Eólico (Menor Natural)", "Locrio"
    };

    /**
     * Nodo del árbol que encapsula una escala concreta y sus escalas hijas derivadas.
     */
    public static class ScaleNode {
        private final Scale scale;
        private final int degreeFromParent;
        private final List<ScaleNode> children;

        public ScaleNode(Scale scale, int degreeFromParent) {
            this.scale = Objects.requireNonNull(scale);
            this.degreeFromParent = degreeFromParent;
            this.children = new ArrayList<>();
        }

        public void addChild(ScaleNode child) {
            children.add(Objects.requireNonNull(child));
        }

        public Scale getScale() { return scale; }
        public int getDegreeFromParent() { return degreeFromParent; }
        public List<ScaleNode> getChildren() { return Collections.unmodifiableList(children); }

        @Override
        public String toString() {
            return "Grado " + degreeFromParent + ": " + scale;
        }
    }

    private final ScaleNode root;

    /**
     * Construye un árbol jerárquico a partir de una escala madre, derivando automáticamente
     * sus modos por rotación circular de intervalos (Nivel 1) y sus pentatónicas relativas (Nivel 2).
     *
     * @param tonic Nota tónica principal (ej. C).
     */
    public ScaleTree(Note tonic) {
        Objects.requireNonNull(tonic, "La tónica no puede ser nula");
        Scale majorScale = Scale.of(tonic, ScaleType.MAJOR);
        this.root = new ScaleNode(majorScale, 1);

        List<Note> degrees = majorScale.getOrderedNotes();
        int[] baseIntervals = ScaleType.MAJOR.getIntervals();

        // Nivel 1: Derivar los 7 modos griegos por rotación modular
        for (int modeIdx = 1; modeIdx < degrees.size(); modeIdx++) {
            Note modeRoot = degrees.get(modeIdx);
            int[] rotatedIntervals = rotateIntervals(baseIntervals, modeIdx);
            String modeName = (modeIdx < MAJOR_MODE_NAMES.length) ? MAJOR_MODE_NAMES[modeIdx] : "Modo " + (modeIdx + 1);

            Scale modeScale = new Scale(modeRoot, rotatedIntervals, modeName);
            ScaleNode modeNode = new ScaleNode(modeScale, modeIdx + 1);

            // Nivel 2: Asociar escala pentatónica derivada según la cualidad de la 3ra del modo
            boolean isMinorMode = (rotatedIntervals[2] == 3);
            ScaleType pentaType = isMinorMode ? ScaleType.PENTATONIC_MINOR : ScaleType.PENTATONIC_MAJOR;
            modeNode.addChild(new ScaleNode(Scale.of(modeRoot, pentaType), 1));

            this.root.addChild(modeNode);
        }
    }

    /**
     * Calcula los intervalos de un modo rotando el arreglo base y normalizando desde 0 (mod 12).
     */
    private int[] rotateIntervals(int[] intervals, int shift) {
        int n = intervals.length;
        int[] rotated = new int[n];
        int offset = intervals[shift];
        for (int i = 0; i < n; i++) {
            rotated[i] = Math.floorMod(intervals[(i + shift) % n] - offset, 12);
        }
        return rotated;
    }

    public ScaleNode getRoot() {
        return root;
    }

    /**
     * Recorrido en Anchura (BFS): devuelve todas las escalas del árbol nivel por nivel.
     */
    public List<ScaleNode> traverseBFS() {
        List<ScaleNode> result = new ArrayList<>();
        Queue<ScaleNode> queue = new LinkedList<>();
        queue.offer(root);

        while (!queue.isEmpty()) {
            ScaleNode current = queue.poll();
            result.add(current);
            for (ScaleNode child : current.getChildren()) {
                queue.offer(child);
            }
        }
        return result;
    }

    /**
     * Recorrido en Profundidad (DFS): busca la primera escala en el árbol que contenga
     * todas las notas de un acorde dado.
     */
    public ScaleNode findScaleForChordDFS(Chord targetChord) {
        return dfsHelper(root, targetChord);
    }

    private ScaleNode dfsHelper(ScaleNode current, Chord targetChord) {
        if (current == null) return null;
        if (current.getScale().getNotes().containsAll(targetChord.getNotes())) {
            return current;
        }
        for (ScaleNode child : current.getChildren()) {
            ScaleNode found = dfsHelper(child, targetChord);
            if (found != null) return found;
        }
        return null;
    }
    
}