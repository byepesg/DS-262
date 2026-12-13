package ecg.ml;

import org.junit.jupiter.api.Test;

import java.util.Random;

import static org.junit.jupiter.api.Assertions.*;

/** Pruebas del grafo de derivaciones: correlación de Pearson y el MST (Kruskal) sobre señales. */
class GrafoDerivacionesTest {

    @Test
    void correlacionCasosConocidos() {
        double[] a = {1, 2, 3, 4, 5};
        double[] identica = {1, 2, 3, 4, 5};
        double[] escalada = {2, 4, 6, 8, 10};        // relación lineal positiva perfecta
        double[] opuesta = {5, 4, 3, 2, 1};          // relación lineal negativa perfecta
        double[] constante = {7, 7, 7, 7, 7};        // sin varianza

        assertEquals(1.0, GrafoDerivaciones.correlacionPearson(a, identica), 1e-9);
        assertEquals(1.0, GrafoDerivaciones.correlacionPearson(a, escalada), 1e-9);
        assertEquals(-1.0, GrafoDerivaciones.correlacionPearson(a, opuesta), 1e-9);
        assertEquals(0.0, GrafoDerivaciones.correlacionPearson(a, constante), 1e-9);
    }

    @Test
    void correlacionIgnoraNaN() {
        double[] a = {1, 2, Double.NaN, 4, 5};
        double[] b = {2, 4, 100, 8, 10};             // en las posiciones válidas, b = 2·a
        assertEquals(1.0, GrafoDerivaciones.correlacionPearson(a, b), 1e-9);
    }

    @Test
    void mstUneLasDerivacionesMasParecidas() {
        // Tres "canales": base, casi igual que base, y ruido independiente.
        Random rng = new Random(7);
        int n = 2000;
        double[] base = new double[n];
        double[] casiBase = new double[n];
        double[] ruido = new double[n];
        for (int i = 0; i < n; i++) {
            double s = Math.sin(i * 0.05);
            base[i] = s + 0.01 * rng.nextGaussian();
            casiBase[i] = s + 0.01 * rng.nextGaussian();     // muy correlacionado con base
            ruido[i] = rng.nextGaussian();                   // independiente
        }
        // disimilitud(base, casiBase) debe ser mucho menor que cualquiera contra el ruido.
        double dSimil = 1 - Math.abs(GrafoDerivaciones.correlacionPearson(base, casiBase));
        double dRuido1 = 1 - Math.abs(GrafoDerivaciones.correlacionPearson(base, ruido));
        double dRuido2 = 1 - Math.abs(GrafoDerivaciones.correlacionPearson(casiBase, ruido));
        assertTrue(dSimil < 0.1, "base y casiBase casi idénticas");
        assertTrue(dRuido1 > 0.5 && dRuido2 > 0.5, "el ruido es disímil de ambas");

        // El MST de 3 vértices tiene 2 aristas: debe incluir la arista barata (0—1) y colgar el
        // ruido por su arista más barata, nunca la cara 0—1 repetida.
        ecg.ml.estructuras.Grafo g = new ecg.ml.estructuras.Grafo(3);
        g.agregarArista(0, 1, dSimil);
        g.agregarArista(0, 2, dRuido1);
        g.agregarArista(1, 2, dRuido2);
        ecg.ml.estructuras.Kruskal.Resultado r = ecg.ml.estructuras.Kruskal.mst(g);
        assertTrue(r.conexo);
        assertEquals(2, r.aristas.size());
        // la arista más barata (0—1) está en el MST
        boolean tiene01 = false;
        for (var ar : r.aristas) if ((ar.u == 0 && ar.v == 1) || (ar.u == 1 && ar.v == 0)) tiene01 = true;
        assertTrue(tiene01, "el MST une primero las derivaciones más parecidas");
        assertEquals(dSimil + Math.min(dRuido1, dRuido2), r.pesoTotal, 1e-9);
    }
}
