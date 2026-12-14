package uci;

import java.awt.Component;
import java.awt.Container;
import java.util.ArrayList;
import java.util.List;
import javax.swing.AbstractButton;
import javax.swing.JComboBox;
import uci.modelo.Paciente;
import uci.modelo.Rubrica;
import uci.ui.Logo;
import uci.ui.PanelRubrica;

/** Pruebas de la rubrica del indice de gravedad y del logo. */
public class PruebasRubrica {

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

    public static void main(String[] args) {
        System.setProperty("java.awt.headless", "true");

        System.out.println("[Rubrica: calculo]");
        v("hay 5 criterios con 5 niveles cada uno", Rubrica.CRITERIOS.size() == 5
                && Rubrica.CRITERIOS.stream().allMatch(c -> c.niveles().size() == 5));
        v("los niveles puntuan 0, 5, 10, 15 y 20", Rubrica.CRITERIOS.stream().allMatch(c ->
                c.niveles().get(0).puntos() == 0 && c.niveles().get(4).puntos() == 20
                        && c.niveles().get(2).puntos() == 10));
        v("todo en el peor nivel = 0", Rubrica.total(new int[] {0, 0, 0, 0, 0}) == 0);
        v("todo en el mejor nivel = 100", Rubrica.total(new int[] {4, 4, 4, 4, 4}) == 100);
        v("suma de niveles mixtos (1,2,3,4,0) = 50", Rubrica.total(new int[] {1, 2, 3, 4, 0}) == 50);
        v("todo en nivel intermedio = 50", Rubrica.total(new int[] {2, 2, 2, 2, 2}) == 50);
        boolean r1 = false, r2 = false, r3 = false;
        try { Rubrica.total(new int[] {1, 1, 1}); } catch (IllegalArgumentException e) { r1 = true; }
        try { Rubrica.total(new int[] {1, 1, 1, 1, 5}); } catch (IllegalArgumentException e) { r2 = true; }
        try { Rubrica.total(new int[] {1, 1, 1, 1, -1}); } catch (IllegalArgumentException e) { r3 = true; }
        v("faltan criterios -> error", r1);
        v("nivel fuera de rango -> error", r2);
        v("nivel sin elegir (-1) -> error", r3);
        boolean coherente = true;
        for (int i = 0; i <= 100; i++) {
            if (!Rubrica.nivelUrgencia(i).equals(new Paciente("12345", "Ana", "Diagnostico", i, 0).nivelUrgencia())) coherente = false;
        }
        v("lectura de urgencia coincide con Paciente.nivelUrgencia() para 0..100", coherente);
        v("todos los totales posibles son indices validos (0-100)", todosValidos());

        System.out.println("[Panel de la rubrica]");
        final int[] usado = {-1};
        final boolean[] cancelado = {false};
        PanelRubrica panel = new PanelRubrica(i -> usado[0] = i, () -> cancelado[0] = true);
        List<JComboBox> combos = new ArrayList<>();
        for (JComboBox<?> c : todos(panel, JComboBox.class)) combos.add(c);
        v("el panel tiene 5 listas desplegables", combos.size() == 5);
        v("sin calificar no hay indice", panel.getTotal() == -1);
        AbstractButton usar = todos(panel, AbstractButton.class).stream().filter(b -> "Usar este índice".equals(b.getText())).findFirst().get();
        v("sin calificar el boton 'Usar' esta deshabilitado", !usar.isEnabled());
        combos.get(0).setSelectedIndex(3); // nivel 2 -> 10
        combos.get(1).setSelectedIndex(3);
        v("con criterios a medias sigue sin indice", panel.getTotal() == -1 && !usar.isEnabled());
        combos.get(2).setSelectedIndex(3);
        combos.get(3).setSelectedIndex(3);
        combos.get(4).setSelectedIndex(3);
        v("con los 5 criterios calcula 50", panel.getTotal() == 50 && usar.isEnabled());
        usar.doClick();
        v("'Usar este indice' entrega 50", usado[0] == 50);
        combos.get(0).setSelectedIndex(1); // peor nivel -> 0
        v("cambiar un criterio recalcula (40)", panel.getTotal() == 40);
        todos(panel, AbstractButton.class).stream().filter(b -> "Cancelar".equals(b.getText())).findFirst().get().doClick();
        v("cancelar avisa", cancelado[0]);

        System.out.println("[Logo]");
        v("el logo se dibuja con transparencia en las esquinas", Logo.imagen(64).getRGB(0, 0) >>> 24 == 0);
        v("el logo tiene color en el centro", Logo.imagen(64).getRGB(32, 10) >>> 24 != 0);
        v("hay 6 tamanos de icono de ventana", Logo.iconosVentana().size() == 6);

        System.out.println();
        System.out.println("=== RESUMEN RUBRICA Y LOGO: " + ok + " pruebas correctas, " + mal + " fallidas ===");
        System.exit(mal == 0 ? 0 : 1);
    }

    private static boolean todosValidos() {
        for (int a = 0; a < 5; a++) for (int b = 0; b < 5; b++) for (int c = 0; c < 5; c++)
            for (int d = 0; d < 5; d++) for (int e = 0; e < 5; e++) {
                int t = Rubrica.total(new int[] {a, b, c, d, e});
                if (t < 0 || t > 100) return false;
            }
        return true;
    }
}
