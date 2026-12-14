package uci.servicio;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import uci.persistencia.RepositorioCSV;
import uci.tarjetas.LectorTarjetas;
import uci.tarjetas.RegistroTarjetas;

/** Carga la "base de datos" (carpeta data/) y deja listos el sistema y la autenticacion. */
public class Aplicacion {

    public final SistemaUCI sistema;
    public final Autenticacion autenticacion;
    public final RegistroTarjetas tarjetas;
    public final LectorTarjetas lector = new LectorTarjetas();
    /** true: la tarjeta de un funcionario basta para ingresar (sin clave). false: ademas pide la clave. */
    public boolean tarjetaBastaParaFuncionario = true;

    private Aplicacion(SistemaUCI sistema, Autenticacion autenticacion, RegistroTarjetas tarjetas) {
        this.sistema = sistema;
        this.autenticacion = autenticacion;
        this.tarjetas = tarjetas;
    }

    public static Aplicacion cargar(Path carpetaDatos) throws IOException {
        if (!Files.isDirectory(carpetaDatos)) {
            throw new IOException("No se encontró la carpeta '" + carpetaDatos
                    + "'. Ejecute el programa desde la carpeta del proyecto.");
        }
        RepositorioCSV repo = new RepositorioCSV(carpetaDatos);
        Autenticacion auth = new Autenticacion(repo.cargarFuncionarios());
        if (auth.cantidadFuncionarios() == 0) {
            throw new IOException("La base de datos de funcionarios está vacía (data/funcionarios.csv).");
        }
        return new Aplicacion(new SistemaUCI(repo), auth, new RegistroTarjetas(repo));
    }
}
