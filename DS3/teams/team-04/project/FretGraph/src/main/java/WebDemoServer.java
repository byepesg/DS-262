import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import model.*;
import util.NoteFormatter;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.stream.Collectors;

/**
 * Vitrina Web ligera para FretGraph Engine (Cero dependencias externas).
 * Expone los motores de teoría musical, backtracking, grafos (Dijkstra) y árboles (BFS/DFS)
 * mediante una API REST local en http://localhost:8080.
 */
public class WebDemoServer {

    public static void main(String[] args) throws IOException {
        int port = 8080;
        HttpServer server = HttpServer.create(new InetSocketAddress(port), 0);

        // Sirve la interfaz visual index.html
        server.createContext("/", exchange -> {
            Path htmlPath = Path.of("src/main/resources/index.html");
            if (!Files.exists(htmlPath)) {
                htmlPath = Path.of("index.html");
            }
            if (Files.exists(htmlPath)) {
                byte[] bytes = Files.readAllBytes(htmlPath);
                sendResponse(exchange, 200, "text/html; charset=UTF-8", bytes);
            } else {
                String msg = "No se encontro index.html. Colocalo en src/main/resources/index.html o en la raiz del proyecto.";
                sendResponse(exchange, 404, "text/plain; charset=UTF-8", msg.getBytes(StandardCharsets.UTF_8));
            }
        });

        // 1. Endpoint de Mástil y Digitaciones (Backtracking + Min-Heap + Poda por Zona)
        server.createContext("/api/voicings", exchange -> {
            Map<String, String> q = parseQuery(exchange.getRequestURI().getRawQuery());
            Fretboard board = buildFretboard(q);
            int rootPc = Integer.parseInt(q.getOrDefault("root", "0"));
            ChordType type = ChordType.valueOf(q.getOrDefault("type", "MAJOR"));
            int span = Integer.parseInt(q.getOrDefault("span", "4"));
            int limit = Integer.parseInt(q.getOrDefault("limit", "12"));

            int minFret = Integer.parseInt(q.getOrDefault("minFret", "0"));
            int maxFret = Integer.parseInt(q.getOrDefault("maxFret", String.valueOf(board.fretCount())));

            Chord chord = Chord.of(new Note(rootPc), type);
            VoicingFinder finder = new VoicingFinder(board, span);
            long t0 = System.nanoTime();
            List<VoicingScore> voicings = finder.findVoicings(chord, limit, minFret, maxFret);
            double elapsedMs = (System.nanoTime() - t0) / 1_000_000.0;

            String json = "{"
                    + "\"elapsedMs\":" + String.format(Locale.US, "%.3f", elapsedMs) + ","
                    + "\"board\":" + boardToJson(board) + ","
                    + "\"chordName\":\"" + escapeJson(chord.getRoot().getName() + " " + chord.getQuality()) + "\","
                    + "\"notes\":" + notesListToJson(chord.getNotes()) + ","
                    + "\"voicings\":" + voicingsToJson(voicings)
                    + "}";
            sendJson(exchange, json);
        });

        // 2. Endpoint de Optimización de Progresiones (Grafo Ponderado + Dijkstra Multi-Zona)
        server.createContext("/api/progression", exchange -> {
            try {
                Map<String, String> q = parseQuery(exchange.getRequestURI().getRawQuery());
                Fretboard board = buildFretboard(q);
                int span = Integer.parseInt(q.getOrDefault("span", "4"));
                int minFret = Integer.parseInt(q.getOrDefault("minFret", "0"));
                int maxFret = Integer.parseInt(q.getOrDefault("maxFret", String.valueOf(board.fretCount())));
                String progRaw = q.getOrDefault("chords", "0:MAJOR,7:MAJOR,9:MINOR,5:MAJOR");

                List<Chord> progression = new ArrayList<>();
                for (String token : progRaw.split(",")) {
                    String[] parts = token.trim().split(":");
                    if (parts.length == 2) {
                        progression.add(Chord.of(new Note(Integer.parseInt(parts[0])), ChordType.valueOf(parts[1])));
                    }
                }

                // Definimos ventanas del mástil para ofrecer rutas alternativas según posición
                List<int[]> windows = new ArrayList<>();
                List<String> windowLabels = new ArrayList<>();
                if (minFret == 0 && maxFret == board.fretCount()) {
                    windows.add(new int[]{0, board.fretCount()});
                    windowLabels.add("Ruta Óptima Global (Todo el mástil)");
                    windows.add(new int[]{3, Math.min(8, board.fretCount())});
                    windowLabels.add("Variante Zona Media (Trastes 3 - 8)");
                    windows.add(new int[]{7, Math.min(13, board.fretCount())});
                    windowLabels.add("Variante Zona Aguda (Trastes 7 - 13)");
                } else {
                    windows.add(new int[]{minFret, maxFret});
                    windowLabels.add("Ruta Óptima en Zona (" + minFret + " - " + maxFret + ")");
                }

                long t0 = System.nanoTime();
                StringBuilder routesJson = new StringBuilder("[");
                int routeCount = 0;

                for (int w = 0; w < windows.size(); w++) {
                    int wMin = windows.get(w)[0];
                    int wMax = windows.get(w)[1];

                    // Sub-finder acotado a esa región del mástil
                    VoicingFinder zoneFinder = new VoicingFinder(board, span) {
                        @Override
                        public List<VoicingScore> findVoicings(Chord chord, int limit) {
                            return super.findVoicings(chord, limit, wMin, wMax);
                        }
                    };

                    ProgressionOptimizer optimizer = new ProgressionOptimizer(zoneFinder, 6);
                    List<VoicingScore> path = optimizer.findOptimalProgression(progression);
                    if (path.isEmpty()) continue;

                    if (routeCount > 0) routesJson.append(",");
                    routeCount++;

                    double totalFretJump = 0;
                    StringBuilder stepsJson = new StringBuilder("[");
                    for (int i = 0; i < progression.size(); i++) {
                        if (i > 0) stepsJson.append(",");
                        Chord c = progression.get(i);
                        VoicingScore v = (i < path.size()) ? path.get(i) : null;
                        double jump = 0;
                        if (i > 0 && v != null && path.get(i - 1) != null) {
                            jump = Math.abs(avgFret(v) - avgFret(path.get(i - 1)));
                            totalFretJump += jump;
                        }
                        stepsJson.append("{")
                                .append("\"chord\":\"").append(escapeJson(c.getRoot().getName() + " " + c.getQuality())).append("\",")
                                .append("\"jump\":").append(String.format(Locale.US, "%.1f", jump)).append(",")
                                .append("\"voicing\":").append(v != null ? singleVoicingToJson(v) : "null")
                                .append("}");
                    }
                    stepsJson.append("]");

                    routesJson.append("{")
                            .append("\"label\":\"").append(escapeJson(windowLabels.get(w))).append("\",")
                            .append("\"totalJump\":").append(String.format(Locale.US, "%.1f", totalFretJump)).append(",")
                            .append("\"steps\":").append(stepsJson)
                            .append("}");
                }
                routesJson.append("]");
                double elapsedMs = (System.nanoTime() - t0) / 1_000_000.0;

                String json = "{"
                        + "\"elapsedMs\":" + String.format(Locale.US, "%.3f", elapsedMs) + ","
                        + "\"board\":" + boardToJson(board) + ","
                        + "\"routes\":" + routesJson
                        + "}";
                sendJson(exchange, json);
            } catch (Exception e) {
                e.printStackTrace();
                sendResponse(exchange, 500, "application/json; charset=UTF-8", ("{\"error\":\"" + escapeJson(e.toString()) + "\"}").getBytes(StandardCharsets.UTF_8));
            }
        });

        // 3. Endpoint de Reconocimiento Inverso (Coordenadas -> Acorde + Inversiones + Acciones)
        server.createContext("/api/identify", exchange -> {
            try {
                Map<String, String> q = parseQuery(exchange.getRequestURI().getRawQuery());
                Fretboard board = buildFretboard(q);
                String posRaw = q.getOrDefault("positions", "");

                List<int[]> positions = new ArrayList<>();
                if (!posRaw.isBlank()) {
                    for (String pair : posRaw.split(",")) {
                        String[] sf = pair.trim().split("-");
                        if (sf.length == 2) {
                            positions.add(new int[]{Integer.parseInt(sf[0]), Integer.parseInt(sf[1])});
                        }
                    }
                }

                List<ChordIdentifier.IdentifiedChord> results = ChordIdentifier.identifyFromPositions(board, positions);
                StringBuilder matchesJson = new StringBuilder("[");
                for (int i = 0; i < results.size(); i++) {
                    if (i > 0) matchesJson.append(",");
                    ChordIdentifier.IdentifiedChord match = results.get(i);
                    Chord c = match.chord();
                    String typeName = (c.getType() != null) ? c.getType().name() : "MAJOR";
                    // Sugerimos escala Mayor o Menor Natural según la cualidad del acorde detectado
                    String suggestedScale = c.getQuality().toLowerCase().contains("menor") ? "MINOR_NATURAL" : "MAJOR";

                    matchesJson.append("{")
                            .append("\"label\":\"").append(escapeJson(match.toString())).append("\",")
                            .append("\"root\":").append(c.getRoot().getPitchClass()).append(",")
                            .append("\"type\":\"").append(typeName).append("\",")
                            .append("\"suggestedScale\":\"").append(suggestedScale).append("\"")
                            .append("}");
                }
                matchesJson.append("]");

                String json = "{"
                        + "\"board\":" + boardToJson(board) + ","
                        + "\"matches\":" + matchesJson
                        + "}";
                sendJson(exchange, json);
            } catch (Exception e) {
                e.printStackTrace();
                sendResponse(exchange, 500, "application/json; charset=UTF-8", ("{\"error\":\"" + escapeJson(e.toString()) + "\"}").getBytes(StandardCharsets.UTF_8));
            }
        });
        
        // 4. Endpoint de Escalas en el Mástil, Armonía, Intercambio Modal y Árbol (BFS)
        server.createContext("/api/harmony", exchange -> {
            try {
                Map<String, String> q = parseQuery(exchange.getRequestURI().getRawQuery());
                Fretboard board = buildFretboard(q);
                int minFret = Integer.parseInt(q.getOrDefault("minFret", "0"));
                int maxFret = Integer.parseInt(q.getOrDefault("maxFret", String.valueOf(board.fretCount())));

                int rootPc = Integer.parseInt(q.getOrDefault("root", "0"));
                ScaleType scaleType = ScaleType.valueOf(q.getOrDefault("scale", "MAJOR"));
                Note tonic = new Note(rootPc);

                Scale scale = Scale.of(tonic, scaleType);
                List<String> spelledNotes = NoteFormatter.formatScaleNotes(scale);

                // Si la escala tiene 7 notas la armonizamos; si es pentatónica/blues usamos su escala base
                Scale sevenNoteBase = (scale.getOrderedNotes().size() == 7)
                        ? scale
                        : Scale.of(tonic, (scaleType == ScaleType.PENTATONIC_MINOR || scaleType == ScaleType.BLUES)
                                ? ScaleType.MINOR_NATURAL
                                : ScaleType.MAJOR);

                List<Chord> diatonic = HarmonyAnalyzer.harmonizeScale(sevenNoteBase, false);
                List<HarmonyAnalyzer.BorrowedChordSuggestion> borrowed = HarmonyAnalyzer.suggestBorrowedChords(tonic, false);

                // Coordenadas [cuerda, traste] de la escala elegida en el mástil (respetando la zona)
                Set<Note> scaleNoteSet = scale.getNotes();
                List<int[]> scalePositions = new ArrayList<>();
                int effMin = Math.max(0, minFret);
                int effMax = Math.min(board.fretCount(), maxFret);
                for (int s = 0; s < board.stringCount(); s++) {
                    for (int f = effMin; f <= effMax; f++) {
                        if (scaleNoteSet.contains(board.noteAt(s, f))) {
                            scalePositions.add(new int[]{s, f});
                        }
                    }
                }

                String scalePosJson = scalePositions.stream()
                        .map(p -> "[" + p[0] + "," + p[1] + "]")
                        .collect(Collectors.joining(",", "[", "]"));

                ScaleTree tree = new ScaleTree(tonic);
                List<ScaleTree.ScaleNode> bfs = tree.traverseBFS();

                StringBuilder treeJsonSb = new StringBuilder("[");
                for (int i = 0; i < bfs.size(); i++) {
                    if (i > 0) treeJsonSb.append(",");
                    ScaleTree.ScaleNode node = bfs.get(i);
                    Scale s = node.getScale();
                    int level = (i == 0) ? 0 : (i <= 6 ? 1 : 2);
                    int degree = node.getDegreeFromParent();
                    String sTypeName = (s.getType() != null) ? s.getType().name() : "MAJOR";

                    treeJsonSb.append("{")
                            .append("\"level\":").append(level).append(",")
                            .append("\"degree\":").append(degree).append(",")
                            .append("\"root\":").append(s.getRoot().getPitchClass()).append(",")
                            .append("\"rootName\":\"").append(escapeJson(s.getRoot().getName())).append("\",")
                            .append("\"scaleType\":\"").append(sTypeName).append("\",")
                            .append("\"label\":\"").append(escapeJson(s.getRoot().getName() + " " + s.getName())).append("\",")
                            .append("\"notes\":").append(stringListToJson(NoteFormatter.formatScaleNotes(s)))
                            .append("}");
                }
                treeJsonSb.append("]");
                String treeJson = treeJsonSb.toString();

                String diatonicJson = diatonic.stream()
                        .map(c -> {
                            String typeName = (c.getType() != null) ? c.getType().name() : "MAJOR";
                            return "{\"root\":" + c.getRoot().getPitchClass() + ",\"type\":\"" + typeName + "\",\"label\":\"" + escapeJson(c.getRoot().getName() + " " + c.getQuality()) + "\"}";
                        })
                        .collect(Collectors.joining(",", "[", "]"));

                String borrowedJson = borrowed.stream()
                        .map(b -> {
                            String typeName = (b.chord().getType() != null) ? b.chord().getType().name() : "MINOR";
                            return "{\"root\":" + b.chord().getRoot().getPitchClass() + ",\"type\":\"" + typeName + "\",\"label\":\"" + escapeJson(b.toString()) + "\"}";
                        })
                        .collect(Collectors.joining(",", "[", "]"));

                String json = "{"
                        + "\"board\":" + boardToJson(board) + ","
                        + "\"scalePositions\":" + scalePosJson + ","
                        + "\"scaleName\":\"" + escapeJson(tonic.getName() + " " + scaleType.getDisplayName()) + "\","
                        + "\"spelledNotes\":" + stringListToJson(spelledNotes) + ","
                        + "\"diatonic\":" + diatonicJson + ","
                        + "\"borrowed\":" + borrowedJson + ","
                        + "\"treeNodes\":" + treeJson
                        + "}";
                sendJson(exchange, json);
            } catch (Exception e) {
                e.printStackTrace();
                String err = "{\"error\":\"" + escapeJson(e.toString()) + "\"}";
                sendResponse(exchange, 500, "application/json; charset=UTF-8", err.getBytes(StandardCharsets.UTF_8));
            }
        });
        server.setExecutor(null);
        server.start();
        System.out.println("=================================================================");
        System.out.println("  FRETGRAPH ENGINE - VITRINA INTERACTIVA ACTIVA");
        System.out.println("  Abre en tu navegador: http://localhost:" + port);
        System.out.println("=================================================================");
    }

    private static Fretboard buildFretboard(Map<String, String> q) {
        String tuningPreset = q.getOrDefault("tuning", "STANDARD");
        int frets = Integer.parseInt(q.getOrDefault("frets", "12"));
        Tuning tuning = switch (tuningPreset) {
            case "DROP_D" -> Tuning.fromMidi(new int[]{38, 45, 50, 55, 59, 64});
            case "DADGAD" -> Tuning.fromMidi(new int[]{38, 45, 50, 55, 57, 62});
            case "BASS_4" -> Tuning.fromMidi(new int[]{28, 33, 38, 43});
            case "UKULELE" -> Tuning.fromMidi(new int[]{67, 60, 64, 69}); // Reentrante g4-C4-E4-A4
            case "GUITAR_7" -> Tuning.fromMidi(new int[]{35, 40, 45, 50, 55, 59, 64});
            default -> Tuning.standard();
        };
        return new Fretboard(tuning, frets);
    }

    private static String boardToJson(Fretboard board) {
        StringBuilder sb = new StringBuilder("{");
        sb.append("\"strings\":").append(board.stringCount()).append(",");
        sb.append("\"frets\":").append(board.fretCount()).append(",");
        sb.append("\"grid\":[");
        for (int s = 0; s < board.stringCount(); s++) {
            if (s > 0) sb.append(",");
            sb.append("[");
            for (int f = 0; f <= board.fretCount(); f++) {
                if (f > 0) sb.append(",");
                Note n = board.noteAt(s, f);
                int midi = board.midiAt(s, f);
                sb.append("{\"note\":\"").append(n.getName()).append("\",\"pc\":").append(n.getPitchClass()).append(",\"midi\":").append(midi).append("}");
            }
            sb.append("]");
        }
        sb.append("]}");
        return sb.toString();
    }

    private static String voicingsToJson(List<VoicingScore> list) {
        return list.stream().map(WebDemoServer::singleVoicingToJson).collect(Collectors.joining(",", "[", "]"));
    }

    private static String singleVoicingToJson(VoicingScore v) {
        String pos = v.getPositions().stream()
                .map(p -> "[" + p[0] + "," + p[1] + "]")
                .collect(Collectors.joining(",", "[", "]"));
        return "{\"score\":" + v.getScore() + ",\"positions\":" + pos + "}";
    }

    private static String notesListToJson(Collection<Note> notes) {
        return notes.stream().map(n -> "\"" + n.getName() + "\"").collect(Collectors.joining(",", "[", "]"));
    }

    private static String stringListToJson(Collection<String> items) {
        return items.stream().map(s -> "\"" + escapeJson(s) + "\"").collect(Collectors.joining(",", "[", "]"));
    }

    private static Map<String, String> parseQuery(String raw) {
        Map<String, String> map = new HashMap<>();
        if (raw == null || raw.isBlank()) return map;
        for (String param : raw.split("&")) {
            String[] kv = param.split("=", 2);
            if (kv.length == 2) {
                map.put(URLDecoder.decode(kv[0], StandardCharsets.UTF_8), URLDecoder.decode(kv[1], StandardCharsets.UTF_8));
            }
        }
        return map;
    }

    private static void sendJson(HttpExchange exchange, String json) throws IOException {
        sendResponse(exchange, 200, "application/json; charset=UTF-8", json.getBytes(StandardCharsets.UTF_8));
    }

    private static void sendResponse(HttpExchange exchange, int status, String contentType, byte[] data) throws IOException {
        exchange.getResponseHeaders().set("Content-Type", contentType);
        exchange.sendResponseHeaders(status, data.length);
        try (OutputStream os = exchange.getResponseBody()) {
            os.write(data);
        }
    }

    private static String escapeJson(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }

    private static double avgFret(VoicingScore v) {
        return v.getPositions().stream()
                .filter(p -> p[1] > 0)
                .mapToInt(p -> p[1])
                .average()
                .orElse(0.0);
    }
}