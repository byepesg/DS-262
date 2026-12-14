package model;

import java.util.Collections;
import java.util.List;
import java.util.Objects;

/**
 * Encapsula una digitación candidata (lista de coordenadas [cuerda, traste])
 * junto con su puntuación heurística.
 *
 * Implementa orden natural ascendente (menor puntaje primero) para funcionar
 * correctamente dentro de una {@link java.util.PriorityQueue} como Min-Heap.
 */
public class VoicingScore implements Comparable<VoicingScore> {

    private final List<int[]> positions;
    private final int score;

    /**
     * Construye un resultado de digitación inmutable.
     *
     * @param positions Lista de pares [índiceCuerda, traste].
     * @param score     Puntaje asignado por la heurística.
     */
    public VoicingScore(List<int[]> positions, int score) {
        this.positions = List.copyOf(Objects.requireNonNull(positions, "Las posiciones no pueden ser nulas"));
        this.score = score;
    }

    /**
     * @return Lista inmutable de posiciones [cuerda, traste].
     */
    public List<int[]> getPositions() {
        return Collections.unmodifiableList(positions);
    }

    /**
     * @return Puntuación total del voicing.
     */
    public int getScore() {
        return score;
    }

    /**
     * Orden ascendente: el menor puntaje se considera "menor" para que
     * PriorityQueue.poll() descarte siempre el peor candidato.
     */
    @Override
    public int compareTo(VoicingScore other) {
        return Integer.compare(this.score, other.score);
    }

    @Override
    public String toString() {
        StringBuilder sb = new StringBuilder("Score: " + score + " -> ");
        for (int[] pos : positions) {
            // pos[0] = índice de cuerda (0 = más grave), pos[1] = traste
            sb.append("[S").append(pos[0]).append("-T").append(pos[1]).append("] ");
        }
        return sb.toString().trim();
    }
}