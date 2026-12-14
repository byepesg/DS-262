package model;

import java.util.*;

/**
 * Motor generativo de digitaciones (voicings) mediante Backtracking con poda
 * y Diversificación Espacial por Zonas del Mástil (CAGED + Tríadas).
 *
 * Evita que una sola postura abierta acapare todos los resultados, garantizando
 * variedad a lo largo de todo el diapasón (acordes completos y tríadas compactas).
 */
public class VoicingFinder {

    private final Fretboard fretboard;
    private final int maxFretSpan;

    public VoicingFinder(Fretboard fretboard, int maxFretSpan) {
        this.fretboard = Objects.requireNonNull(fretboard, "El fretboard no puede ser nulo");
        if (maxFretSpan < 1) {
            throw new IllegalArgumentException("La apertura máxima de trastes debe ser >= 1");
        }
        this.maxFretSpan = maxFretSpan;
    }

    /**
     * Busca digitaciones en todo el mástil (comportamiento estándar).
     */
    public List<VoicingScore> findVoicings(Chord chord, int limit) {
        return findVoicings(chord, limit, 0, fretboard.fretCount());
    }

    /**
     * Busca digitaciones acotadas a una región específica del mástil [minFret, maxFret].
     * Ejemplo: minFret = 5, maxFret = 9 busca únicamente posturas en la zona media.
     */
    public List<VoicingScore> findVoicings(Chord chord, int limit, int minFret, int maxFret) {
        Objects.requireNonNull(chord, "El acorde no puede ser nulo");
        if (limit <= 0) return Collections.emptyList();

        int effectiveMin = Math.max(0, minFret);
        int effectiveMax = Math.min(fretboard.fretCount(), maxFret);
        if (effectiveMin > effectiveMax) {
            return Collections.emptyList();
        }

        Set<Note> targetNotes = chord.getNotes();
        int numStrings = fretboard.stringCount();

        // Poda espacial previa: solo consideramos trastes dentro de la ventana [effectiveMin, effectiveMax]
        List<List<Integer>> validFretsPerString = new ArrayList<>(numStrings);
        for (int s = 0; s < numStrings; s++) {
            List<Integer> validFrets = new ArrayList<>();
            validFrets.add(-1); // -1 = cuerda muteada
            for (int f = effectiveMin; f <= effectiveMax; f++) {
                if (targetNotes.contains(fretboard.noteAt(s, f))) {
                    validFrets.add(f);
                }
            }
            validFretsPerString.add(validFrets);
        }

        List<VoicingScore> allValid = new ArrayList<>();
        int[] current = new int[numStrings];
        Arrays.fill(current, -1);

        backtrack(0, current, validFretsPerString, chord, allValid);

        if (allValid.isEmpty()) {
            return Collections.emptyList();
        }

        return diversifyVoicings(allValid, limit);
    }

    private void backtrack(
            int stringIdx,
            int[] current,
            List<List<Integer>> validFretsPerString,
            Chord chord,
            List<VoicingScore> results) {

        int numStrings = fretboard.stringCount();

        if (stringIdx == numStrings) {
            evaluateCandidate(current, chord, results);
            return;
        }

        for (int fret : validFretsPerString.get(stringIdx)) {
            current[stringIdx] = fret;

            // Poda temprana 1: apertura máxima de trastes pisados (excluyendo cuerdas al aire 0)
            if (!isWithinFretSpan(current, stringIdx)) {
                continue;
            }

            // Poda temprana 2: máximo 4 dedos pisando trastes (o 5 con cejilla simple)
            if (countFrettedFingers(current, stringIdx) > 5) {
                continue;
            }

            backtrack(stringIdx + 1, current, validFretsPerString, chord, results);
        }

        current[stringIdx] = -1;
    }

    private boolean isWithinFretSpan(int[] current, int upToString) {
        int minFret = Integer.MAX_VALUE;
        int maxFret = Integer.MIN_VALUE;
        for (int s = 0; s <= upToString; s++) {
            int f = current[s];
            if (f > 0) {
                if (f < minFret) minFret = f;
                if (f > maxFret) maxFret = f;
            }
        }
        return minFret == Integer.MAX_VALUE || (maxFret - minFret) < maxFretSpan;
    }

    private int countFrettedFingers(int[] current, int upToString) {
        int count = 0;
        for (int s = 0; s <= upToString; s++) {
            if (current[s] > 0) count++;
        }
        return count;
    }

    private void evaluateCandidate(int[] current, Chord chord, List<VoicingScore> results) {
        Set<Note> soundedNotes = new HashSet<>();
        List<int[]> positions = new ArrayList<>();
        int lowestMidi = Integer.MAX_VALUE;
        Note bassNote = null;

        int minFret = Integer.MAX_VALUE;
        int maxFret = 0;
        int openStrings = 0;
        int frettedCount = 0;
        int internalMutes = 0;
        boolean startedSounding = false;
        int pendingMutes = 0;

        for (int s = 0; s < current.length; s++) {
            int f = current[s];
            if (f == -1) {
                if (startedSounding) pendingMutes++;
                continue;
            }

            if (pendingMutes > 0) {
                internalMutes += pendingMutes;
                pendingMutes = 0;
            }
            startedSounding = true;

            Note n = fretboard.noteAt(s, f);
            int midi = fretboard.midiAt(s, f);
            soundedNotes.add(n);
            positions.add(new int[]{s, f});

            if (midi < lowestMidi) {
                lowestMidi = midi;
                bassNote = n;
            }

            if (f == 0) {
                openStrings++;
            } else {
                frettedCount++;
                if (f < minFret) minFret = f;
                if (f > maxFret) maxFret = f;
            }
        }

        // Validación armónica:
        // - Tríadas (3 notas): deben sonar las 3 notas exactas.
        // - Acordes de 4 o 5 notas (7mas, 9nas): deben sonar todas excepto, opcionalmente, la 5ta justa (7 semitonos).
        Set<Note> requiredNotes = new HashSet<>(chord.getNotes());
        if (requiredNotes.size() >= 4) {
            Note perfectFifth = chord.getRoot().transpose(7);
            if (requiredNotes.contains(perfectFifth) && soundedNotes.size() >= 3) {
                requiredNotes.remove(perfectFifth); // Permite Shell Voicings sin 5ta justa
            }
        }
        if (!soundedNotes.containsAll(requiredNotes)) {
            return;
        }

        // Cálculo de dedos reales necesarios (considerando posible cejilla en minFret)
        int minFretCount = 0;
        for (int[] p : positions) {
            if (p[1] == minFret) minFretCount++;
        }
        int estimatedFingers = (minFretCount >= 2)
                ? (frettedCount - minFretCount + 1)
                : frettedCount;

        if (estimatedFingers > 4) {
            return;
        }

        // Heurística de puntuación ergonómica y musical
        int score = 1000;
        int span = (minFret == Integer.MAX_VALUE) ? 0 : (maxFret - minFret);
        int anchorFret = (minFret == Integer.MAX_VALUE) ? 0 : minFret;

        // 1. Fundamental en el bajo (estado fundamental) aporta claridad armónica
        if (bassNote != null && bassNote.equals(chord.getRoot())) {
            score += 90;
        }

        // 2. Penalización suave por altura en el mástil (permite que existan formas CAGED en trastes altos)
        score -= anchorFret * 4;

        // 3. Apertura cómoda de mano y pocos dedos
        score -= span * 15;
        score -= estimatedFingers * 10;

        // 4. Preferencia por cuerdas contiguas sin huecos internos
        score -= internalMutes * 45;

        // 5. Bonificación moderada por cuerdas al aire y riqueza armónica (4-6 cuerdas)
        score += openStrings * 12;
        if (positions.size() >= 4) {
            score += 35;
        }

        results.add(new VoicingScore(positions, score));
    }

    /**
     * Diversifica y ordena las digitaciones en 3 categorías musicales:
     * 1. Formas completas a lo largo del mástil (posiciones estilo CAGED con 4-6 cuerdas).
     * 2. Tríadas compactas en distintos sets de cuerdas (3 cuerdas contiguas).
     * 3. Formas abiertas / Spread voicings (con salto de cuerda, ideales para arpegios).
     */
    private List<VoicingScore> diversifyVoicings(List<VoicingScore> allValid, int limit) {
        allValid.sort(Comparator.comparingInt(VoicingScore::getScore).reversed());

        Map<String, VoicingScore> fullCagedBuckets = new LinkedHashMap<>();
        Map<String, VoicingScore> compactTriadBuckets = new LinkedHashMap<>();
        Map<String, VoicingScore> spreadArpeggioBuckets = new LinkedHashMap<>();

        for (VoicingScore v : allValid) {
            List<int[]> pos = v.getPositions();
            int anchor = getAnchorFret(pos);
            int bassString = pos.get(0)[0];
            int topString = pos.get(pos.size() - 1)[0];
            int stringSpan = topString - bassString + 1;
            boolean hasInternalMute = (stringSpan > pos.size());

            // Cada forma CAGED ocupa ~2-3 trastes; usamos pasos de 2 trastes + cuerda del bajo
            int zone = (anchor == 0) ? 0 : ((anchor - 1) / 2) + 1;

            if (!hasInternalMute && pos.size() >= 4) {
                // Nivel 1: Formas completas (C, A, G, E, D a lo largo del diapasón)
                String key = "FULL_B" + bassString + "_Z" + zone;
                fullCagedBuckets.putIfAbsent(key, v);
            } else if (!hasInternalMute && pos.size() == 3) {
                // Nivel 2: Tríadas compactas por set de 3 cuerdas contiguas
                String key = "TRIAD_S" + bassString + "_" + topString + "_Z" + zone;
                compactTriadBuckets.putIfAbsent(key, v);
            } else {
                // Nivel 3: Spread voicings / arpegios no convencionales con salto de cuerda
                String key = "SPREAD_S" + bassString + "_" + topString + "_Z" + zone;
                spreadArpeggioBuckets.putIfAbsent(key, v);
            }
        }

        List<VoicingScore> diversified = new ArrayList<>(limit);

        // Asignamos cuotas equilibradas: ~50% formas completas, ~30% tríadas, ~20% spread/arpegios
        int fullQuota = Math.max(5, (int) Math.ceil(limit * 0.50));
        int triadQuota = Math.max(3, (int) Math.ceil(limit * 0.30));

        addFromBucket(fullCagedBuckets.values(), diversified, fullQuota, limit);
        addFromBucket(compactTriadBuckets.values(), diversified, diversified.size() + triadQuota, limit);
        addFromBucket(spreadArpeggioBuckets.values(), diversified, limit, limit);

        // Relleno final si aún quedan cupos disponibles hasta 'limit'
        addFromBucket(fullCagedBuckets.values(), diversified, limit, limit);
        addFromBucket(compactTriadBuckets.values(), diversified, limit, limit);

        return diversified;
    }

    private void addFromBucket(
            Collection<VoicingScore> candidates,
            List<VoicingScore> target,
            int subLimit,
            int maxLimit) {
        for (VoicingScore v : candidates) {
            if (target.size() >= subLimit || target.size() >= maxLimit) break;
            if (!target.contains(v) && !isNearDuplicate(v, target)) {
                target.add(v);
            }
        }
    }

    private int getAnchorFret(List<int[]> positions) {
        int min = Integer.MAX_VALUE;
        for (int[] p : positions) {
            if (p[1] > 0 && p[1] < min) min = p[1];
        }
        return (min == Integer.MAX_VALUE) ? 0 : min;
    }

    /**
     * Evita mostrar dos digitaciones que son idénticas salvo por añadir/quitar una sola cuerda.
     */
    private boolean isNearDuplicate(VoicingScore candidate, List<VoicingScore> accepted) {
        Set<String> candSet = toCoordSet(candidate.getPositions());
        for (VoicingScore existing : accepted) {
            Set<String> existSet = toCoordSet(existing.getPositions());
            int shared = 0;
            for (String s : candSet) {
                if (existSet.contains(s)) shared++;
            }
            int maxLen = Math.max(candSet.size(), existSet.size());
            // Si comparten más del 80% de las mismas posiciones exactas, es un clon
            if (maxLen > 0 && shared >= maxLen - 1 && Math.abs(candSet.size() - existSet.size()) <= 1) {
                return true;
            }
        }
        return false;
    }

    private Set<String> toCoordSet(List<int[]> positions) {
        Set<String> set = new HashSet<>(positions.size());
        for (int[] p : positions) {
            set.add(p[0] + ":" + p[1]);
        }
        return set;
    }
}