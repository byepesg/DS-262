package co.edu.unal.asignacion;

import static org.junit.jupiter.api.Assertions.*;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import org.junit.jupiter.api.Test;

class MonticuloIndexadoTest {

    private static final Comparator<Candidato> ORDEN =
            Comparator.comparingInt(Candidato::getPuntaje).thenComparingInt(Candidato::getId);

    @Test
    void insertarActualizarYEliminarMantienenInvariantes() {
        MonticuloIndexado<Candidato> monticulo = new MonticuloIndexado<>(ORDEN, Candidato::getId);
        monticulo.insertar(new Candidato(1, "Ana", 50));
        monticulo.insertar(new Candidato(2, "Beto", 20));
        monticulo.insertar(new Candidato(3, "Carla", 80));
        monticulo.insertar(new Candidato(4, "Diego", 20));
        assertTrue(monticulo.verificarInvariantes());

        // Subir prioridad (flotar)
        monticulo.actualizar(new Candidato(3, "Carla", 5));
        assertTrue(monticulo.verificarInvariantes());
        assertEquals(3, monticulo.obtenerTopK(1).get(0).getId());

        // Bajar prioridad (hundir)
        monticulo.actualizar(new Candidato(3, "Carla", 95));
        assertTrue(monticulo.verificarInvariantes());
        assertEquals(2, monticulo.obtenerTopK(1).get(0).getId());

        // Eliminar elemento intermedio y raíz
        monticulo.eliminarPorId(4);
        assertTrue(monticulo.verificarInvariantes());
        monticulo.eliminarPorId(2);
        assertTrue(monticulo.verificarInvariantes());
        assertEquals(List.of(1, 3), monticulo.listarOrdenados().stream().map(Candidato::getId).toList());
    }

    @Test
    void algoritmoDeFloydConstruyeMonticuloValidoYTransaccional() {
        MonticuloIndexado<Candidato> monticulo = new MonticuloIndexado<>(ORDEN, Candidato::getId);
        List<Candidato> lote = List.of(
                new Candidato(10, "A", 90),
                new Candidato(20, "B", 10),
                new Candidato(30, "C", 40),
                new Candidato(40, "D", 10),
                new Candidato(50, "E", 5)
        );
        monticulo.reemplazarTodo(lote);
        assertTrue(monticulo.verificarInvariantes());
        assertEquals(List.of(50, 20, 40, 30, 10),
                monticulo.listarOrdenados().stream().map(Candidato::getId).toList());

        // Lote con duplicado debe rechazarse sin alterar el estado anterior
        List<Candidato> invalido = List.of(new Candidato(1, "X", 1), new Candidato(1, "Y", 2));
        assertThrows(IllegalArgumentException.class, () -> monticulo.reemplazarTodo(invalido));
        assertEquals(5, monticulo.tamano());
        assertTrue(monticulo.verificarInvariantes());
    }

    @Test
    void topKCoincideConElOrdenCompletoSinAlterarElMonticulo() {
        GestorAsignacion gestor = new GestorAsignacion();
        for (int i = 1; i <= 50; i++) {
            gestor.registrarCandidato(i, "C" + i, (i * 37) % 101);
        }
        gestor.definirCupos(12);

        List<Integer> topK = gestor.listarAsignadosRapido().stream().map(Candidato::getId).toList();
        List<Integer> completo = gestor.asignarCupos().asignados().stream().map(Candidato::getId).toList();

        assertEquals(completo, topK);
        assertEquals(50, gestor.cantidadCandidatos());
        assertTrue(gestor.verificarInvariantesEstructura());
    }

    @Test
    void pruebaEstresAleatoriaVerificaInvariantesEnCadaPaso() {
        MonticuloIndexado<Candidato> monticulo = new MonticuloIndexado<>(ORDEN, Candidato::getId);
        Map<Integer, Integer> referencia = new HashMap<>();
        Random random = new Random(2026);

        for (int paso = 0; paso < 2000; paso++) {
            int id = 1 + random.nextInt(150);
            int puntaje = random.nextInt(101);
            int accion = random.nextInt(3);

            if (accion == 0 && !referencia.containsKey(id)) {
                monticulo.insertar(new Candidato(id, "C" + id, puntaje));
                referencia.put(id, puntaje);
            } else if (accion == 1 && referencia.containsKey(id)) {
                monticulo.actualizar(new Candidato(id, "C" + id, puntaje));
                referencia.put(id, puntaje);
            } else if (accion == 2 && referencia.containsKey(id)) {
                monticulo.eliminarPorId(id);
                referencia.remove(id);
            }

            assertTrue(monticulo.verificarInvariantes(), "Invariante rota en paso " + paso);
            assertEquals(referencia.size(), monticulo.tamano());
        }

        List<Integer> esperado = new ArrayList<>(referencia.keySet());
        esperado.sort(Comparator.<Integer>comparingInt(referencia::get).thenComparingInt(i -> i));
        List<Integer> obtenido = monticulo.listarOrdenados().stream().map(Candidato::getId).toList();
        assertEquals(esperado, obtenido);
    }
}