package model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.PriorityQueue;

/**
 * Optimiza el encadenamiento de acordes (Voice Leading / Economía de movimiento)
 * modelando las transiciones entre digitaciones como un Grafo Dirigido Ponderado
 * por capas y resolviendo la ruta de mínimo esfuerzo físico mediante Dijkstra.
 */
public class ProgressionOptimizer {

    private final VoicingFinder voicingFinder;
    private final int candidatesPerChord;

    /**
     * @param voicingFinder      Motor de búsqueda de digitaciones físicas.
     * @param candidatesPerChord Cantidad de voicings candidatos a generar por cada acorde (N).
     */
    public ProgressionOptimizer(VoicingFinder voicingFinder, int candidatesPerChord) {
        this.voicingFinder = Objects.requireNonNull(voicingFinder, "VoicingFinder no puede ser nulo");
        if (candidatesPerChord < 1) {
            throw new IllegalArgumentException("Debe evaluarse al menos 1 candidato por acorde");
        }
        this.candidatesPerChord = candidatesPerChord;
    }

    /**
     * Nodo interno del grafo que identifica un voicing específico dentro de una capa (paso de la progresión).
     */
    private record GraphNode(int stepIndex, int candidateIndex, VoicingScore voicing) {}

    /**
     * Estado para la cola de prioridad del algoritmo de Dijkstra.
     */
    private record DijkstraState(GraphNode node, double totalCost) implements Comparable<DijkstraState> {
        @Override
        public int compareTo(DijkstraState other) {
            return Double.compare(this.totalCost, other.totalCost);
        }
    }

    /**
     * Encuentra la secuencia óptima de digitaciones para una progresión de acordes dada,
     * minimizando los saltos bruscos de la mano izquierda sobre el mástil.
     *
     * @param progression Lista ordenada de acordes (ej. [Am, F, C, G]).
     * @return Lista con el voicing óptimo elegido para cada acorde de la progresión.
     */
    public List<VoicingScore> findOptimalProgression(List<Chord> progression) {
        Objects.requireNonNull(progression, "La progresión no puede ser nula");
        if (progression.isEmpty()) {
            return Collections.emptyList();
        }

        // 1. Construir las capas de nodos del grafo usando VoicingFinder
        List<List<GraphNode>> layers = new ArrayList<>(progression.size());
        for (int step = 0; step < progression.size(); step++) {
            Chord chord = progression.get(step);
            List<VoicingScore> candidates = voicingFinder.findVoicings(chord, candidatesPerChord);
            if (candidates.isEmpty()) {
                throw new IllegalStateException("No se encontraron digitaciones válidas para el acorde: " + chord);
            }
            List<GraphNode> layerNodes = new ArrayList<>(candidates.size());
            for (int c = 0; c < candidates.size(); c++) {
                layerNodes.add(new GraphNode(step, c, candidates.get(c)));
            }
            layers.add(layerNodes);
        }

        // Si solo hay un acorde, retornamos su mejor voicing individual
        if (layers.size() == 1) {
            return List.of(layers.get(0).get(0).voicing());
        }

        // 2. Dijkstra sobre el grafo por capas
        Map<GraphNode, Double> minCost = new HashMap<>();
        Map<GraphNode, GraphNode> parent = new HashMap<>();
        PriorityQueue<DijkstraState> pq = new PriorityQueue<>();

        // Inicializamos todos los nodos de la primera capa (costo inicial penalizado levemente por calidad individual)
        for (GraphNode startNode : layers.get(0)) {
            double initialCost = individualQualityPenalty(startNode.voicing());
            minCost.put(startNode, initialCost);
            pq.offer(new DijkstraState(startNode, initialCost));
        }

        GraphNode bestEndNode = null;
        double bestFinalCost = Double.POSITIVE_INFINITY;
        int lastLayerIndex = layers.size() - 1;

        while (!pq.isEmpty()) {
            DijkstraState current = pq.poll();
            GraphNode u = current.node();

            if (current.totalCost() > minCost.getOrDefault(u, Double.POSITIVE_INFINITY)) {
                continue;
            }

            // Si llegamos a la última capa, registramos el mejor destino
            if (u.stepIndex() == lastLayerIndex) {
                if (current.totalCost() < bestFinalCost) {
                    bestFinalCost = current.totalCost();
                    bestEndNode = u;
                }
                continue;
            }

            // Relajar aristas hacia todos los nodos de la siguiente capa (stepIndex + 1)
            List<GraphNode> nextLayer = layers.get(u.stepIndex() + 1);
            for (GraphNode v : nextLayer) {
                double edgeWeight = calculateTransitionCost(u.voicing(), v.voicing())
                                  + individualQualityPenalty(v.voicing());
                double newCost = current.totalCost() + edgeWeight;

                if (newCost < minCost.getOrDefault(v, Double.POSITIVE_INFINITY)) {
                    minCost.put(v, newCost);
                    parent.put(v, u);
                    pq.offer(new DijkstraState(v, newCost));
                }
            }
        }

        // 3. Reconstruir el camino óptimo desde el destino hasta el origen
        List<VoicingScore> optimalPath = new ArrayList<>(progression.size());
        GraphNode curr = bestEndNode;
        while (curr != null) {
            optimalPath.add(curr.voicing());
            curr = parent.get(curr);
        }
        Collections.reverse(optimalPath);
        return optimalPath;
    }

    /**
     * Calcula el peso de la arista entre dos voicings (costo biomecánico de transición).
     * Mide el desplazamiento del centro de gravedad de la mano en trastes y el cambio
     * de posiciones individuales entre cuerdas.
     */
    private double calculateTransitionCost(VoicingScore from, VoicingScore to) {
        double centerFrom = getFretCentroid(from.getPositions());
        double centerTo = getFretCentroid(to.getPositions());

        // Distancia principal: cuánto se desplaza toda la mano a lo largo del mástil
        double handShift = Math.abs(centerFrom - centerTo) * 10.0;

        // Distancia secundaria: diferencia promedio en las cuerdas que se pisan en ambos acordes
        Map<Integer, Integer> mapFrom = new HashMap<>();
        for (int[] pos : from.getPositions()) {
            if (pos[1] > 0) mapFrom.put(pos[0], pos[1]);
        }

        double fingerDelta = 0.0;
        int sharedStrings = 0;
        for (int[] pos : to.getPositions()) {
            if (pos[1] > 0 && mapFrom.containsKey(pos[0])) {
                fingerDelta += Math.abs(pos[1] - mapFrom.get(pos[0]));
                sharedStrings++;
            }
        }

        double avgFingerDelta = (sharedStrings > 0) ? (fingerDelta / sharedStrings) * 4.0 : 5.0;
        return handShift + avgFingerDelta;
    }

    /**
     * Calcula el traste promedio pisado (ignorando cuerdas al aire 0) para ubicar la mano.
     */
    private double getFretCentroid(List<int[]> positions) {
        int sum = 0;
        int count = 0;
        for (int[] pos : positions) {
            if (pos[1] > 0) {
                sum += pos[1];
                count++;
            }
        }
        // Si todo es al aire, la mano está en zona 1
        return (count == 0) ? 1.0 : (double) sum / count;
    }

    /**
     * Convierte el puntaje heurístico positivo de VoicingScore en una pequeña penalización
     * para equilibrar ergonomía individual vs. fluidez de transición.
     */
    private double individualQualityPenalty(VoicingScore vs) {
        return Math.max(0, (1400 - vs.getScore()) * 0.15);
    }
}