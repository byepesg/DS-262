package com.parchapp.pruebas;

public class EjecutarPruebas {

    public static void main(String[] args) {
        System.out.println("PRUEBAS DE PARCHAPP");
        PruebasEstructuras.ejecutar();
        PruebasParches.ejecutar();
        PruebasServicios.ejecutar();
        PruebasRecomendaciones.ejecutar();
        PruebasTablaHash.ejecutar();
        PruebasPersistencia.ejecutar();
        System.exit(MiniTest.resumen());
    }
}
