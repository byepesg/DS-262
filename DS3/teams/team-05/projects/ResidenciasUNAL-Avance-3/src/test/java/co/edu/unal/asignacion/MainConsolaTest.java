package co.edu.unal.asignacion;

import static org.junit.jupiter.api.Assertions.*;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class MainConsolaTest {
    @TempDir Path carpeta;

    @Test
    void consolaIntegraRegistroAsignacionEsperaYValidacion() throws Exception {
        String salida = ejecutar("1\n30\nAna\n5\n1\n10\nBeto\n5\n"
                + "6\n1\n7\n8\n30\n4\n10\n101\n9\n10\n11\n0\n");

        assertTrue(salida.contains("Estudiante registrado."), () -> "Salida real:\n" + salida);
        assertTrue(salida.contains("--- BENEFICIARIOS ---"));
        assertTrue(salida.contains("ID: 10 | Nombre: Beto | Puntaje: 5"));
        assertTrue(salida.contains("--- NO BENEFICIARIOS / EN ESPERA ---"));
        assertTrue(salida.contains("Posición: 2 | Estado: EN ESPERA"));
        assertTrue(salida.contains("El puntaje debe estar entre 0 y 100."));
        assertTrue(salida.contains("--- LISTA DE ESPERA POR PRIORIDAD ---"));
        assertTrue(salida.contains("Solicitudes: 2"));
        assertTrue(salida.contains("Beneficiarios: 1 | En espera: 1"));
        assertTrue(salida.contains("4. ASIGNAR | 1 asignados; 1 en espera"));
        assertTrue(salida.contains("Programa finalizado."));
    }

    private String ejecutar(String entrada) throws IOException, InterruptedException {
        String java = Path.of(System.getProperty("java.home"), "bin", "java").toString();
        String clases = Path.of("target", "classes").toAbsolutePath().toString();
        Path archivoSalida = carpeta.resolve("consola.txt");
        Process proceso = new ProcessBuilder(
                java,
                "-Dfile.encoding=UTF-8",
                "-Dstdout.encoding=UTF-8",
                "-Dstderr.encoding=UTF-8",
                "-Dstdin.encoding=UTF-8",
                "-cp", clases,
                Main.class.getName())
                .redirectErrorStream(true)
                .redirectOutput(archivoSalida.toFile())
                .start();
        try {
            proceso.getOutputStream().write(entrada.getBytes(StandardCharsets.UTF_8));
            proceso.getOutputStream().close();
            proceso.waitFor(10, TimeUnit.SECONDS);
            return Files.readString(archivoSalida, StandardCharsets.UTF_8);
        } finally {
            proceso.destroyForcibly();
        }
    }
}