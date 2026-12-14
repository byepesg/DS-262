package com.parchapp;

import com.parchapp.consola.App;
import java.io.File;

public class Parchapp {

    // --simple (o la variable de entorno NO_COLOR): sin colores ni caracteres especiales.
    // --reiniciar: borra los datos guardados y empieza con los de demostración.
    // --sin-guardar: no lee ni escribe el archivo de datos.
    // --datos=<ruta>: usa otro archivo (por defecto ~/.parchapp/datos.txt).
    public static void main(String[] args) {
        boolean modoSimple = System.getenv("NO_COLOR") != null;
        boolean reiniciar = false;
        boolean guardar = true;
        File archivo = new File(new File(System.getProperty("user.home"), ".parchapp"), "datos.txt");
        for (String argumento : args) {
            if (argumento.equals("--simple")) {
                modoSimple = true;
            } else if (argumento.equals("--reiniciar")) {
                reiniciar = true;
            } else if (argumento.equals("--sin-guardar")) {
                guardar = false;
            } else if (argumento.startsWith("--datos=")) {
                archivo = new File(argumento.substring("--datos=".length()));
            }
        }
        if (reiniciar && archivo.exists() && !archivo.delete()) {
            System.err.println("No se pudo borrar " + archivo);
        }
        new App(modoSimple, guardar ? archivo : null).iniciar();
    }
}
