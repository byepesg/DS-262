package uci;

import java.io.BufferedReader;
import java.io.PipedReader;
import java.io.PipedWriter;
import java.io.StringReader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import javax.swing.AbstractButton;
import javax.swing.JLabel;
import javax.swing.JPasswordField;
import javax.swing.JTextField;
import java.awt.Component;
import java.awt.Container;
import uci.modelo.Funcionario;
import uci.modelo.Paciente;
import uci.persistencia.RepositorioCSV;
import uci.servicio.Aplicacion;
import uci.tarjetas.LectorTarjetas;
import uci.tarjetas.RegistroTarjetas;
import uci.ui.Navegador;
import uci.ui.PanelFuncionario;
import uci.ui.PanelLogin;

/** Pruebas de las tarjetas NFC: lectura del puerto (simulado), registro de tarjetas y login. */
public class PruebasTarjetas {

    private static int ok = 0;
    private static int mal = 0;

    private static void v(String n, boolean c) {
        if (c) ok++; else mal++;
        System.out.println((c ? "  OK     " : "  FALLA  ") + n);
    }

    private static <T extends Component> List<T> todos(Container c, Class<T> tipo) {
        List<T> r = new ArrayList<>();
        for (Component k : c.getComponents()) {
            if (tipo.isInstance(k)) r.add(tipo.cast(k));
            if (k instanceof Container) r.addAll(todos((Container) k, tipo));
        }
        return r;
    }

    private static String textos(Container c) {
        StringBuilder sb = new StringBuilder();
        for (JLabel l : todos(c, JLabel.class)) sb.append(l.getText()).append(" | ");
        return sb.toString();
    }

    public static void main(String[] args) throws Exception {
        System.setProperty("java.awt.headless", "true");

        System.out.println("[Interpretacion de lineas del Arduino]");
        v("'UID:04A3B2C1' -> 04A3B2C1", "04A3B2C1".equals(LectorTarjetas.interpretar("UID:04A3B2C1")));
        v("minusculas y espacios -> mayusculas", "04A3B2C1".equals(LectorTarjetas.interpretar("  uid:04a3b2c1 \r\n")));
        v("UID de 7 bytes (14 hex) valido", "04A3B2C1D2E3F4".equals(LectorTarjetas.interpretar("UID:04A3B2C1D2E3F4")));
        v("'LISTO' se ignora", LectorTarjetas.interpretar("LISTO") == null);
        v("linea vacia/null se ignora", LectorTarjetas.interpretar("") == null && LectorTarjetas.interpretar(null) == null);
        v("UID con caracteres no hex se rechaza", LectorTarjetas.interpretar("UID:ZZZZZZZZ") == null);
        v("UID de largo raro se rechaza", LectorTarjetas.interpretar("UID:04A3B2") == null);
        v("puerto COM3 valido", LectorTarjetas.puertoValido("COM3"));
        v("puerto /dev/ttyUSB0 valido", LectorTarjetas.puertoValido("/dev/ttyUSB0"));
        v("puerto con inyeccion de comandos rechazado", !LectorTarjetas.puertoValido("COM3 & del *")
                && !LectorTarjetas.puertoValido("/dev/ttyUSB0; rm -rf /") && !LectorTarjetas.puertoValido(null));

        System.out.println("[Lector: oyente y captura]");
        LectorTarjetas lector = new LectorTarjetas();
        List<String> normales = new ArrayList<>();
        List<String> capturadas = new ArrayList<>();
        lector.setOyente(normales::add);
        lector.recibir("04a3b2c1");
        v("lectura normal llega al oyente (normalizada)", normales.equals(List.of("04A3B2C1")));
        lector.pedirCaptura(capturadas::add);
        lector.recibir("AABBCCDD");
        v("con captura pendiente, la lectura va solo a la captura", capturadas.equals(List.of("AABBCCDD")) && normales.size() == 1);
        lector.recibir("11223344");
        v("la captura es de una sola vez", capturadas.size() == 1 && normales.size() == 2);
        lector.pedirCaptura(capturadas::add);
        lector.cancelarCaptura();
        lector.recibir("55667788");
        v("captura cancelada no recibe", capturadas.size() == 1 && normales.size() == 3);
        lector.recibir("basura");
        v("lectura invalida se ignora", normales.size() == 3);

        System.out.println("[Lector: flujo de lineas como el puerto serie]");
        LectorTarjetas l2 = new LectorTarjetas();
        List<String> vistas = new ArrayList<>();
        l2.setOyente(vistas::add);
        PipedWriter escritor = new PipedWriter();
        l2.iniciarHilo(new BufferedReader(new PipedReader(escritor)), "prueba");
        escritor.write("LISTO\r\nUID:04A3B2C1\r\nruido\r\nUID:AABBCCDD\r\n");
        escritor.flush();
        long limite = System.currentTimeMillis() + 3000;
        while (vistas.size() < 2 && System.currentTimeMillis() < limite) Thread.sleep(20);
        v("lee solo las lineas UID: e ignora LISTO y ruido", vistas.equals(List.of("04A3B2C1", "AABBCCDD")));
        v("estado: conectado mientras hay flujo", l2.isConectado() && l2.getEstado().contains("conectado"));
        escritor.close();
        limite = System.currentTimeMillis() + 3000;
        while (l2.isConectado() && System.currentTimeMillis() < limite) Thread.sleep(20);
        v("al cortarse el flujo queda 'desconectado'", !l2.isConectado() && l2.getEstado().contains("desconectado"));
        LectorTarjetas l3 = new LectorTarjetas();
        boolean fallo = false;
        try { l3.conectar("COM3; calc"); } catch (java.io.IOException e) { fallo = true; }
        v("conectar con puerto invalido lanza error", fallo);
        l3.iniciarHilo(new BufferedReader(new StringReader("UID:04A3B2C1\n")), "x");

        System.out.println("[Registro de tarjetas]");
        RegistroTarjetas r = new RegistroTarjetas();
        v("tarjeta desconocida -> null", r.idDe("04A3B2C1") == null);
        v("vincular tarjeta libre devuelve null", r.vincular("04a3b2c1", "111") == null);
        v("idDe y tarjetaDe son consistentes", "111".equals(r.idDe("04A3B2C1")) && "04A3B2C1".equals(r.tarjetaDe("111")));
        v("reasignar tarjeta devuelve el dueño anterior", "111".equals(r.vincular("04A3B2C1", "222")));
        v("el dueño anterior ya no tiene tarjeta", r.tarjetaDe("111") == null && "222".equals(r.idDe("04A3B2C1")));
        r.vincular("AABBCCDD", "222");
        v("una persona tiene una sola tarjeta (se reemplaza)", r.idDe("04A3B2C1") == null && "AABBCCDD".equals(r.tarjetaDe("222")) && r.cantidad() == 1);
        v("desvincular quita la tarjeta", r.desvincular("222") && r.idDe("AABBCCDD") == null && r.cantidad() == 0);
        v("desvincular sin tarjeta devuelve false", !r.desvincular("222"));
        boolean rechazo = false;
        try { r.vincular("XYZ", "1"); } catch (IllegalArgumentException e) { rechazo = true; }
        v("UID invalido se rechaza al vincular", rechazo);

        System.out.println("[Persistencia de tarjetas]");
        Path copia = Files.createTempDirectory("uci-nfc");
        for (String n : new String[] {"pacientes.csv", "funcionarios.csv", "config.properties"}) {
            Files.copy(Path.of("data").resolve(n), copia.resolve(n));
        }
        RepositorioCSV repo = new RepositorioCSV(copia);
        RegistroTarjetas p1 = new RegistroTarjetas(repo);
        p1.vincular("04A3B2C1", "6739875326");
        p1.vincular("AABBCCDD", "1010101010");
        RegistroTarjetas p2 = new RegistroTarjetas(new RepositorioCSV(copia));
        v("las tarjetas sobreviven al reinicio", "6739875326".equals(p2.idDe("04A3B2C1")) && "1010101010".equals(p2.idDe("AABBCCDD")));
        p2.desvincular("6739875326");
        v("desvincular tambien se guarda", new RegistroTarjetas(new RepositorioCSV(copia)).idDe("04A3B2C1") == null);
        v("archivo tarjetas.csv con encabezado", Files.readAllLines(copia.resolve("tarjetas.csv")).get(0).equals("uid;id"));

        System.out.println("[Login con tarjeta]");
        Aplicacion app = Aplicacion.cargar(copia);
        final String[] destino = {""};
        Navegador nav = new Navegador() {
            public void mostrarLogin() { destino[0] = "login"; }
            public void mostrarFuncionario(Funcionario f) { destino[0] = "func:" + f.getNombre(); }
            public void mostrarPaciente(Paciente p) { destino[0] = "pac:" + p.getNombre(); }
        };
        String idPac = app.sistema.listarOrdenado().get(0).getId();
        String nomPac = app.sistema.buscar(idPac).getNombre();
        app.tarjetas.vincular("11112222", idPac);
        app.tarjetas.vincular("33334444", "1010101010");
        app.tarjetas.vincular("55556666", "999999999");
        PanelLogin login = new PanelLogin(nav, app.sistema, app.autenticacion);
        login.activarTarjetas(app.tarjetas, app.lector);
        login.alLeerTarjeta("77778888");
        v("tarjeta no registrada: mensaje y sin ingreso", destino[0].isEmpty() && textos(login).contains("no registrada"));
        login.alLeerTarjeta("11112222");
        v("tarjeta de paciente ingresa directo", destino[0].equals("pac:" + nomPac));
        destino[0] = "";
        login.alLeerTarjeta("33334444");
        v("por defecto la tarjeta de funcionario basta para ingresar", destino[0].equals("func:Laura Camila Gómez Rivera"));
        destino[0] = "";
        login.setTarjetaBastaParaFuncionario(false);
        login.alLeerTarjeta("33334444");
        JTextField id = todos(login, JTextField.class).stream().filter(t -> !(t instanceof JPasswordField)).findFirst().get();
        v("modo con clave: la tarjeta NO ingresa sola (pide clave)", destino[0].isEmpty() && textos(login).contains("Escriba su clave"));
        v("modo con clave: la tarjeta completa su ID", id.getText().equals("1010101010"));
        JPasswordField clave = todos(login, JPasswordField.class).get(0);
        clave.setText("Uci#2026a");
        for (AbstractButton b : todos(login, AbstractButton.class)) if ("Ingresar".equals(b.getText())) b.doClick();
        v("modo con clave: con la clave correcta el funcionario ingresa", destino[0].startsWith("func:Laura"));
        login.setTarjetaBastaParaFuncionario(true);
        destino[0] = "";
        app.tarjetas.vincular("A1A1A1A1", "1060606060");
        app.tarjetas.vincular("B2B2B2B2", "1070707070");
        app.tarjetas.vincular("C3C3C3C3", "1080808080");
        login.alLeerTarjeta("A1A1A1A1");
        v("tarjeta de Daniel Morales ingresa", destino[0].equals("func:Daniel Morales"));
        login.alLeerTarjeta("B2B2B2B2");
        v("tarjeta de John Diaz ingresa", destino[0].equals("func:John Diaz"));
        login.alLeerTarjeta("C3C3C3C3");
        v("tarjeta de Daniel Poveda ingresa", destino[0].equals("func:Daniel Poveda"));
        v("claves de los integrantes funcionan con el ingreso normal",
                app.autenticacion.ingresarFuncionario("1060606060", "Morales#2026").getNombre().equals("Daniel Morales")
                && app.autenticacion.ingresarFuncionario("1070707070", "Diaz#2026x").getNombre().equals("John Diaz")
                && app.autenticacion.ingresarFuncionario("1080808080", "Poveda#2026").getNombre().equals("Daniel Poveda"));
        destino[0] = "";
        login.alLeerTarjeta("55556666");
        v("tarjeta de ID inexistente muestra el motivo", destino[0].isEmpty() && textos(login).contains("999999999"));
        app.sistema.darAlta(idPac);
        login.alLeerTarjeta("11112222");
        v("paciente dado de alta con tarjeta: no ingresa", destino[0].isEmpty());

        System.out.println("[Panel del funcionario: vincular tarjetas]");
        PanelFuncionario pf = new PanelFuncionario(nav, app.sistema, app.autenticacion == null ? null : new Funcionario("1010101010", "Laura", "Medica", "x$y"), app);
        List<JTextField> campos = new ArrayList<>();
        for (JTextField t : todos(pf, JTextField.class)) if (!(t instanceof JPasswordField)) campos.add(t);
        String idOtro = app.sistema.listarOrdenado().get(1).getId();
        // los campos de la seccion tarjetas son los ultimos dos: ID y UID
        JTextField tarId = campos.get(campos.size() - 2);
        JTextField tarUid = campos.get(campos.size() - 1);
        tarUid.setText("zz12");
        v("campo UID rechaza letras fuera de A-F", tarUid.getText().isEmpty());
        tarUid.setText("0a1b2c3d");
        v("campo UID acepta hexadecimal", tarUid.getText().equals("0a1b2c3d"));
        tarId.setText(idOtro);
        for (AbstractButton b : todos(pf, AbstractButton.class)) if ("Vincular UID".equals(b.getText())) b.doClick();
        v("vincular UID escrito al paciente", "0A1B2C3D".equals(app.tarjetas.tarjetaDe(idOtro)));
        tarId.setText("999999999");
        tarUid.setText("0a1b2c3e");
        for (AbstractButton b : todos(pf, AbstractButton.class)) if ("Vincular UID".equals(b.getText())) b.doClick();
        v("no vincula a un ID inexistente", app.tarjetas.idDe("0A1B2C3E") == null);
        tarId.setText(idOtro);
        for (AbstractButton b : todos(pf, AbstractButton.class)) if ("Quitar tarjeta".equals(b.getText())) b.doClick();
        v("quitar tarjeta", app.tarjetas.tarjetaDe(idOtro) == null);
        tarId.setText(idOtro);
        for (AbstractButton b : todos(pf, AbstractButton.class)) if (b.getText() != null && b.getText().startsWith("Vincular: acercar")) b.doClick();
        app.lector.recibir("DEADBEEF");
        javax.swing.SwingUtilities.invokeAndWait(() -> { });
        v("vincular acercando la tarjeta al lector", "DEADBEEF".equals(app.tarjetas.tarjetaDe(idOtro)));

        System.out.println();
        System.out.println("=== RESUMEN TARJETAS: " + ok + " pruebas correctas, " + mal + " fallidas ===");
        System.exit(mal == 0 ? 0 : 1);
    }
}
