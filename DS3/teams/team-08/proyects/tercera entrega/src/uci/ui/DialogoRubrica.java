package uci.ui;

import java.awt.Component;
import java.util.function.IntConsumer;
import javax.swing.JDialog;
import javax.swing.SwingUtilities;

/** Ventana modal con la rubrica; entrega el indice calculado a quien la abrio. */
public final class DialogoRubrica {

    private DialogoRubrica() { }

    public static void mostrar(Component padre, IntConsumer alUsar) {
        java.awt.Window ventana = padre == null ? null : SwingUtilities.getWindowAncestor(padre);
        JDialog d = new JDialog(ventana, "Rúbrica de gravedad", java.awt.Dialog.ModalityType.APPLICATION_MODAL);
        PanelRubrica panel = new PanelRubrica(indice -> {
            alUsar.accept(indice);
            d.dispose();
        }, d::dispose);
        d.setContentPane(panel);
        d.setIconImages(Logo.iconosVentana());
        d.pack();
        d.setResizable(false);
        d.setLocationRelativeTo(padre);
        d.setVisible(true);
    }
}
