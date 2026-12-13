package ecg.ml;

import ecg.ml.estructuras.Grafo;
import ecg.ml.estructuras.Kruskal;
import ecg.modelo.CanalECG;
import ecg.modelo.RegistroECG;

/**
 * Construye el <b>grafo de derivaciones</b> de un registro y calcula su árbol de expansión mínima
 * (MST) con {@link Kruskal}.
 *
 * <p>Cada derivación (canal) es un vértice. Entre cada par de derivaciones hay una arista cuyo peso
 * es la <b>disimilitud</b> de sus señales: {@code 1 − |correlación de Pearson|}. Dos derivaciones casi
 * idénticas tienen correlación ≈ 1 y, por tanto, peso ≈ 0 (muy «cerca»); dos que no se parecen tienen
 * peso cercano a 1 (lejos). El MST une primero las derivaciones más parecidas y deja fuera las
 * conexiones redundantes: es el «esqueleto de parentesco» entre derivaciones, útil para ver qué
 * canales aportan información repetida.
 *
 * <p>Todo el trabajo se apoya en estructuras propias ({@link Grafo} ponderado,
 * {@link ecg.ml.estructuras.UnionFind} dentro de Kruskal). No altera el registro.
 */
public final class GrafoDerivaciones {

    private GrafoDerivaciones() { }

    /**
     * Grafo completo ponderado de las derivaciones del registro (una arista por cada par de canales).
     * Requiere al menos 2 canales.
     */
    public static Grafo construir(RegistroECG registro) {
        int n = registro.getNumeroCanales();
        if (n < 2) throw new IllegalArgumentException("se necesitan al menos 2 derivaciones");
        Grafo g = new Grafo(n);
        for (int i = 0; i < n; i++) {
            double[] a = registro.getCanal(i).getMuestras();
            for (int j = i + 1; j < n; j++) {
                double[] b = registro.getCanal(j).getMuestras();
                double disimilitud = 1.0 - Math.abs(correlacionPearson(a, b));
                g.agregarArista(i, j, disimilitud);
            }
        }
        return g;
    }

    /** MST del grafo de derivaciones del registro. */
    public static Kruskal.Resultado arbolMinimo(RegistroECG registro) {
        return Kruskal.mst(construir(registro));
    }

    /**
     * Texto legible del MST: cada arista {@code «NombreI — NombreJ : distancia»} y el peso total.
     * Las aristas salen en el orden en que Kruskal las aceptó (de la más parecida a la menos).
     */
    public static String resumen(RegistroECG registro) {
        Kruskal.Resultado r = arbolMinimo(registro);
        StringBuilder sb = new StringBuilder();
        sb.append("Árbol de parentesco de derivaciones (MST, peso = 1 − |correlación|):\n");
        for (Grafo.Arista a : r.aristas) {
            sb.append(String.format("  %-8s — %-8s : %.3f%n",
                    registro.getCanal(a.u).getNombre(), registro.getCanal(a.v).getNombre(), a.peso));
        }
        sb.append(String.format("Peso total: %.3f%s%n", r.pesoTotal,
                r.conexo ? "" : "  (grafo no conexo: bosque de expansión mínima)"));
        return sb.toString();
    }

    /**
     * Correlación de Pearson entre dos señales, usando solo las posiciones donde ambas son válidas
     * (sin NaN). Devuelve 0 si no hay varianza o no hay suficientes muestras comunes.
     */
    static double correlacionPearson(double[] a, double[] b) {
        int n = Math.min(a.length, b.length);
        // Medias sobre las muestras válidas en ambas señales.
        double sa = 0, sb = 0;
        int m = 0;
        for (int i = 0; i < n; i++) {
            if (Double.isNaN(a[i]) || Double.isNaN(b[i])) continue;
            sa += a[i]; sb += b[i]; m++;
        }
        if (m < 2) return 0.0;
        double ma = sa / m, mb = sb / m;

        double cov = 0, va = 0, vb = 0;
        for (int i = 0; i < n; i++) {
            if (Double.isNaN(a[i]) || Double.isNaN(b[i])) continue;
            double da = a[i] - ma, db = b[i] - mb;
            cov += da * db;
            va += da * da;
            vb += db * db;
        }
        if (va <= 0 || vb <= 0) return 0.0;   // alguna señal es constante
        return cov / Math.sqrt(va * vb);
    }
}
