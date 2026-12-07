package com.parchapp.pruebas;

import static com.parchapp.pruebas.MiniTest.caso;
import static com.parchapp.pruebas.MiniTest.grupo;
import static com.parchapp.pruebas.MiniTest.iguales;
import static com.parchapp.pruebas.MiniTest.lanza;
import static com.parchapp.pruebas.MiniTest.verificar;

import com.parchapp.datos.DatosDemo;
import com.parchapp.estructuras.TablaHash;
import com.parchapp.servicio.CatalogoLugares;
import com.parchapp.servicio.GestorParches;

final class PruebasTablaHash {

    static void ejecutar() {
        grupo("TablaHash (encadenamiento)");

        caso("vacia: buscar, eliminar y contiene no fallan y no cambian nada", () -> {
            TablaHash<String, Integer> t = new TablaHash<>();
            iguales(null, t.obtener("x"));
            iguales(null, t.eliminar("x"));
            verificar(!t.contieneClave("x"), "no deberia contener x");
            iguales(0, t.tamano());
            verificar(t.estaVacia() && t.invariantesValidos(), "invariantes en vacia");
        });

        caso("un elemento: poner, obtener y eliminar la deja vacia", () -> {
            TablaHash<String, Integer> t = new TablaHash<>();
            iguales(null, t.poner("P01", 1));
            iguales(1, t.obtener("P01"));
            iguales(1, t.eliminar("P01"));
            verificar(t.estaVacia() && t.invariantesValidos(), "deberia quedar vacia");
        });

        caso("poner una clave existente reemplaza el valor sin duplicarla", () -> {
            TablaHash<Integer, String> t = new TablaHash<>();
            t.poner(1, "a");
            iguales("a", t.poner(1, "b"));
            iguales(1, t.tamano());
            iguales("b", t.obtener(1));
            t.eliminar(1);
            iguales(null, t.obtener(1)); // no reaparece un valor viejo
        });

        caso("claves que chocan en la misma casilla se encadenan y se encuentran todas", () -> {
            // Con 8 casillas, 1, 9 y 17 caen en la casilla 1
            TablaHash<Integer, String> t = new TablaHash<>(8);
            t.poner(1, "uno");
            t.poner(9, "nueve");
            t.poner(17, "diecisiete");
            iguales(3, t.cadenaMasLarga());
            iguales("nueve", t.eliminar(9)); // la del medio de la cadena
            iguales("uno", t.obtener(1));
            iguales("diecisiete", t.obtener(17));
            iguales(null, t.obtener(9));
            verificar(t.invariantesValidos(), "invariantes tras borrar en medio de la cadena");
        });

        caso("al pasar alpha = 0.75 duplica las casillas y reubica cada clave (1, 5, 9, 2 con m = 4)", () -> {
            TablaHash<Integer, String> t = new TablaHash<>(4);
            t.poner(1, "uno");
            t.poner(5, "cinco");
            t.poner(9, "nueve");
            iguales(4, t.capacidad());
            t.poner(2, "dos"); // n = 4 > 0.75 * 4
            iguales(8, t.capacidad());
            iguales("cinco", t.obtener(5)); // con m = 8, 5 va a la casilla 5: hubo que recalcular
            verificar(t.factorCarga() <= 0.75 && t.invariantesValidos(), "alpha e invariantes tras crecer");
        });

        caso("hashCode negativo no da un indice negativo", () -> {
            TablaHash<Integer, String> t = new TablaHash<>(4);
            t.poner(-5, "menos cinco");
            t.poner(Integer.MIN_VALUE, "minimo");
            iguales("menos cinco", t.obtener(-5));
            iguales("minimo", t.obtener(Integer.MIN_VALUE));
            verificar(t.invariantesValidos(), "invariantes");
        });

        caso("compara con equals, no por referencia", () -> {
            TablaHash<String, Integer> t = new TablaHash<>();
            t.poner("PCH-001", 7);
            iguales(7, t.obtener(new String("PCH-001")));
        });

        caso("clave null se rechaza al poner y se ignora al buscar", () -> {
            TablaHash<String, Integer> t = new TablaHash<>();
            lanza(IllegalArgumentException.class, () -> t.poner(null, 1));
            iguales(null, t.obtener(null));
            iguales(0, t.tamano());
        });

        caso("10 000 claves: insertar, borrar la mitad y conservar el resto", () -> {
            TablaHash<Integer, Integer> t = new TablaHash<>();
            for (int i = 0; i < 10_000; i++) {
                t.poner(i, i * 2);
            }
            for (int i = 0; i < 10_000; i += 2) {
                iguales(i * 2, t.eliminar(i));
            }
            iguales(5_000, t.tamano());
            for (int i = 0; i < 10_000; i++) {
                iguales(i % 2 == 1 ? i * 2 : null, t.obtener(i));
            }
            verificar(t.invariantesValidos(), "invariantes con 5 000 claves");
            verificar(t.cadenaMasLarga() <= 8, "las cadenas deberian ser cortas: " + t.cadenaMasLarga());
        });

        caso("el iterador pasa por cada clave exactamente una vez", () -> {
            TablaHash<Integer, Boolean> t = new TablaHash<>(2);
            long suma = 0;
            for (int i = 1; i <= 100; i++) {
                t.poner(i, true);
                suma += i;
            }
            long recorrida = 0;
            int vistas = 0;
            for (int clave : t) {
                recorrida += clave;
                vistas++;
            }
            iguales(100, vistas);
            iguales(suma, recorrida);
        });

        grupo("Indices por id (CatalogoLugares y GestorParches)");

        caso("buscarPorId encuentra todos los lugares y no distingue mayusculas", () -> {
            CatalogoLugares catalogo = new CatalogoLugares(DatosDemo.lugares());
            for (var lugar : catalogo.todos()) {
                verificar(catalogo.buscarPorId(lugar.getId()) == lugar, "no encontro " + lugar.getId());
            }
            verificar(catalogo.buscarPorId("p01") != null, "deberia ignorar mayusculas");
            iguales(null, catalogo.buscarPorId("NO-EXISTE"));
            iguales(null, catalogo.buscarPorId(null));
            verificar(catalogo.invariantesValidos(), "lista e indice deben coincidir");
        });

        caso("el indice de parches coincide con la lista tras crear 50 parches", () -> {
            CatalogoLugares catalogo = new CatalogoLugares(DatosDemo.lugares());
            GestorParches gestor = new GestorParches();
            DatosDemo.crearParches(gestor, catalogo, DatosDemo.usuarios(), PruebasParches.AHORA);
            for (var parche : gestor.todos()) {
                verificar(gestor.buscarPorId(parche.getId()) == parche, "no encontro " + parche.getId());
            }
            verificar(gestor.buscarPorId("pch-001") != null, "deberia ignorar mayusculas");
            verificar(gestor.invariantesValidos(), "lista e indice deben coincidir");
        });
    }
}
