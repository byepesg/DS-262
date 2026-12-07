package com.parchapp.estructuras;

import java.util.Iterator;
import java.util.NoSuchElementException;

// Tabla hash con encadenamiento: un arreglo de casillas y en cada una una lista simple de nodos
// (clave, valor). Se usa para buscar parches, lugares y usuarios por id, y al cargar el archivo.
//
// - índice: hashCode sin signo módulo m (en Java, % de un negativo da negativo).
// - se inserta al inicio de la casilla; si la clave ya estaba, solo se cambia el valor.
// - cuando el factor de carga α = n/m pasa de 0.75, m se duplica y TODAS las claves se reubican,
//   porque la casilla depende de m.
//
// Costos (h = costo de hashCode/equals de la clave, O(1) para los id cortos que usamos):
//   poner, obtener, contieneClave, eliminar: O(1 + α) esperado, O(n) en el peor caso
//   (todas las claves en la misma casilla). Como α ≤ 0.75, es O(1) esperado.
//   poner incluye redimensionar: Θ(n + m) esa vez, O(1) amortizado porque m se duplica.
//   recorrer las claves: Θ(n + m). Espacio: Θ(n + m).
public class TablaHash<K, V> implements Iterable<K> {

    static final int CAPACIDAD_INICIAL = 16;
    static final double CARGA_MAXIMA = 0.75;

    private static final class Entrada<K, V> {
        final K clave;
        V valor;
        Entrada<K, V> siguiente;

        Entrada(K clave, V valor, Entrada<K, V> siguiente) {
            this.clave = clave;
            this.valor = valor;
            this.siguiente = siguiente;
        }
    }

    private Entrada<K, V>[] casillas;
    private int tamano;

    public TablaHash() {
        this(CAPACIDAD_INICIAL);
    }

    // capacidad: número inicial de casillas (mínimo 1)
    public TablaHash(int capacidad) {
        casillas = nuevoArreglo(Math.max(1, capacidad));
    }

    @SuppressWarnings("unchecked")
    private static <K, V> Entrada<K, V>[] nuevoArreglo(int m) {
        return (Entrada<K, V>[]) new Entrada[m];
    }

    private int indice(K clave) {
        return (clave.hashCode() & 0x7fffffff) % casillas.length;
    }

    // Devuelve el valor anterior, o null si la clave era nueva
    public V poner(K clave, V valor) {
        if (clave == null) {
            throw new IllegalArgumentException("La clave no puede ser null");
        }
        int i = indice(clave);
        for (Entrada<K, V> e = casillas[i]; e != null; e = e.siguiente) {
            if (e.clave.equals(clave)) {
                V anterior = e.valor;
                e.valor = valor;
                return anterior;
            }
        }
        casillas[i] = new Entrada<>(clave, valor, casillas[i]);
        tamano++;
        if (tamano > CARGA_MAXIMA * casillas.length) {
            redimensionar(casillas.length * 2);
        }
        return null;
    }

    // null si la clave no está
    public V obtener(K clave) {
        Entrada<K, V> e = buscar(clave);
        return e == null ? null : e.valor;
    }

    public boolean contieneClave(K clave) {
        return buscar(clave) != null;
    }

    // Devuelve el valor que tenía, o null si la clave no estaba
    public V eliminar(K clave) {
        if (clave == null) {
            return null;
        }
        int i = indice(clave);
        Entrada<K, V> anterior = null;
        for (Entrada<K, V> e = casillas[i]; e != null; anterior = e, e = e.siguiente) {
            if (e.clave.equals(clave)) {
                if (anterior == null) {
                    casillas[i] = e.siguiente;
                } else {
                    anterior.siguiente = e.siguiente;
                }
                tamano--;
                return e.valor;
            }
        }
        return null;
    }

    private Entrada<K, V> buscar(K clave) {
        if (clave == null) {
            return null;
        }
        for (Entrada<K, V> e = casillas[indice(clave)]; e != null; e = e.siguiente) {
            if (e.clave.equals(clave)) {
                return e;
            }
        }
        return null;
    }

    // Θ(n + m): cada clave se vuelve a ubicar con el nuevo m
    private void redimensionar(int nuevaCapacidad) {
        Entrada<K, V>[] viejas = casillas;
        casillas = nuevoArreglo(nuevaCapacidad);
        for (Entrada<K, V> cabeza : viejas) {
            Entrada<K, V> e = cabeza;
            while (e != null) {
                Entrada<K, V> siguiente = e.siguiente; // se guarda antes de reenlazar el nodo
                int i = indice(e.clave);
                e.siguiente = casillas[i];
                casillas[i] = e;
                e = siguiente;
            }
        }
    }

    public void vaciar() {
        casillas = nuevoArreglo(CAPACIDAD_INICIAL);
        tamano = 0;
    }

    public int tamano() {
        return tamano;
    }

    public boolean estaVacia() {
        return tamano == 0;
    }

    public int capacidad() {
        return casillas.length;
    }

    public double factorCarga() {
        return (double) tamano / casillas.length;
    }

    // Largo de la casilla más llena: mide qué tan bien reparte el hash (para las pruebas y experimentos)
    public int cadenaMasLarga() {
        int maximo = 0;
        for (Entrada<K, V> cabeza : casillas) {
            int largo = 0;
            for (Entrada<K, V> e = cabeza; e != null; e = e.siguiente) {
                largo++;
            }
            maximo = Math.max(maximo, largo);
        }
        return maximo;
    }

    // Invariantes: el tamaño coincide con los nodos alcanzables, cada clave está en la casilla que
    // le corresponde, no hay claves repetidas y α ≤ 0.75
    public boolean invariantesValidos() {
        int contados = 0;
        for (int i = 0; i < casillas.length; i++) {
            for (Entrada<K, V> e = casillas[i]; e != null; e = e.siguiente) {
                if (e.clave == null || indice(e.clave) != i) {
                    return false;
                }
                for (Entrada<K, V> otra = e.siguiente; otra != null; otra = otra.siguiente) {
                    if (otra.clave.equals(e.clave)) {
                        return false;
                    }
                }
                contados++;
            }
        }
        return contados == tamano && tamano <= CARGA_MAXIMA * casillas.length;
    }

    // Recorre las claves casilla por casilla (sin orden particular). Θ(n + m)
    @Override
    public Iterator<K> iterator() {
        return new Iterator<K>() {
            private int casilla = -1;
            private Entrada<K, V> actual = avanzar(null);

            private Entrada<K, V> avanzar(Entrada<K, V> desde) {
                if (desde != null && desde.siguiente != null) {
                    return desde.siguiente;
                }
                for (casilla++; casilla < casillas.length; casilla++) {
                    if (casillas[casilla] != null) {
                        return casillas[casilla];
                    }
                }
                return null;
            }

            @Override
            public boolean hasNext() {
                return actual != null;
            }

            @Override
            public K next() {
                if (actual == null) {
                    throw new NoSuchElementException();
                }
                K clave = actual.clave;
                actual = avanzar(actual);
                return clave;
            }
        };
    }
}
