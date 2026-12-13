import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

// árbol de prefijos: cada nodo es una letra, sirve para autocompletar nombres
public class Trie {
    private static final class Nodo {
        // TreeMap para recorrer los hijos en orden alfabético
        final TreeMap<Character, Nodo> hijos = new TreeMap<>();
        // ids de las estaciones cuyo texto termina en este nodo
        final TreeSet<String> ids = new TreeSet<>();
    }

    private final Nodo raiz = new Nodo();
    private int nodos = 1;
    private int palabras = 0;

    // agrega un texto ya normalizado (minúsculas, sin tildes)
    public void insertar(String texto, String id) {
        if (texto == null || texto.isEmpty()) return;
        Nodo actual = raiz;
        for (int i = 0; i < texto.length(); i++) {
            char c = texto.charAt(i);
            Nodo sig = actual.hijos.get(c);
            if (sig == null) {
                sig = new Nodo();
                actual.hijos.put(c, sig);
                nodos++;
            }
            actual = sig;
        }
        if (actual.ids.add(id)) palabras++;
    }

    // ids de los textos que empiezan con el prefijo, sin repetir, hasta max
    public List<String> conPrefijo(String prefijo, int max) {
        Set<String> r = new LinkedHashSet<>();
        if (prefijo == null || prefijo.isEmpty() || max <= 0) return new ArrayList<>(r);
        Nodo actual = raiz;
        for (int i = 0; i < prefijo.length() && actual != null; i++) {
            actual = actual.hijos.get(prefijo.charAt(i));
        }
        if (actual != null) recolectar(actual, r, max);
        return new ArrayList<>(r);
    }

    // recorrido en profundidad (preorden) desde el nodo del prefijo
    private void recolectar(Nodo n, Set<String> r, int max) {
        for (String id : n.ids) {
            if (r.size() >= max) return;
            r.add(id);
        }
        for (Nodo h : n.hijos.values()) {
            if (r.size() >= max) return;
            recolectar(h, r, max);
        }
    }

    public int numeroNodos() {
        return nodos;
    }

    public int numeroPalabras() {
        return palabras;
    }
}
