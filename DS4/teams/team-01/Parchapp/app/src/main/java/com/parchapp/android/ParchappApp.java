package com.parchapp.android;

import android.app.Activity;
import android.app.Application;
import android.os.Bundle;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import java.io.File;

// Punto de entrada del proceso: dice dónde está el archivo de datos y guarda cada vez que una pantalla
// se pausa. onPause siempre ocurre antes de que Android pueda cerrar el proceso, así que crear, unirse,
// salir, cancelar, cambiar de cuenta o abrir un lugar quedan guardados sin tener que llamar a guardar
// en cada pantalla.
public class ParchappApp extends Application {

    static final String ARCHIVO_DATOS = "parchapp-datos.txt";

    @Override
    public void onCreate() {
        super.onCreate();
        Estado.iniciar(new File(getFilesDir(), ARCHIVO_DATOS));
        registerActivityLifecycleCallbacks(new ActivityLifecycleCallbacks() {
            @Override
            public void onActivityPaused(@NonNull Activity actividad) {
                Estado.guardarSiHayCambios();
            }

            @Override
            public void onActivityCreated(@NonNull Activity actividad, @Nullable Bundle estado) {
            }

            @Override
            public void onActivityStarted(@NonNull Activity actividad) {
            }

            @Override
            public void onActivityResumed(@NonNull Activity actividad) {
            }

            @Override
            public void onActivityStopped(@NonNull Activity actividad) {
            }

            @Override
            public void onActivitySaveInstanceState(@NonNull Activity actividad, @NonNull Bundle estado) {
            }

            @Override
            public void onActivityDestroyed(@NonNull Activity actividad) {
            }
        });
    }
}
