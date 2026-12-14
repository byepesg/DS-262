package uci.ui;

import java.awt.BorderLayout;
import java.awt.Dimension;
import java.awt.Font;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import java.awt.Insets;
import java.util.ArrayList;
import java.util.List;
import java.util.function.IntConsumer;
import javax.swing.JComboBox;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.border.EmptyBorder;
import uci.modelo.Rubrica;

/** Formulario de la rubrica: se califican cinco criterios y se obtiene el indice de gravedad. */
public class PanelRubrica extends JPanel {

    private static final String SIN_ELEGIR = "— Elija un nivel —";

    private final List<JComboBox<String>> combos = new ArrayList<>();
    private final JLabel lblTotal = Estilo.etiqueta("Califique los 5 criterios", Font.BOLD, 18, Estilo.TEXTO_SUAVE);
    private final JLabel lblNivel = Estilo.etiqueta(" ", Font.PLAIN, 13, Estilo.TEXTO_SUAVE);
    private final Boton btnUsar = new Boton("Usar este índice", Boton.Tipo.PRIMARIO);
    private final Boton btnCancelar = new Boton("Cancelar", Boton.Tipo.SECUNDARIO);

    /**
     * @param alUsar recibe el indice calculado cuando se pulsa "Usar este indice"
     * @param alCancelar se ejecuta al pulsar "Cancelar" (puede ser null)
     */
    public PanelRubrica(IntConsumer alUsar, Runnable alCancelar) {
        setLayout(new BorderLayout(0, 12));
        setBackground(java.awt.Color.WHITE);
        setBorder(new EmptyBorder(18, 22, 18, 22));

        JPanel enc = new JPanel(new GridBagLayout());
        enc.setOpaque(false);
        GridBagConstraints c = new GridBagConstraints();
        c.gridx = 0;
        c.anchor = GridBagConstraints.WEST;
        c.gridy = 0;
        enc.add(Estilo.etiqueta("Rúbrica del índice de gravedad", Font.BOLD, 20, Estilo.TEXTO), c);
        c.gridy = 1;
        enc.add(Estilo.etiqueta("<html><div style='width:640px'>Califique cada criterio: 0 puntos es el estado más grave y 20 el más estable. "
                + "El índice es la suma (0 a 100); a menor índice, mayor urgencia. "
                + "Rúbrica académica del proyecto, no una escala clínica real.</div></html>",
                Font.PLAIN, 12, Estilo.TEXTO_SUAVE), c);
        add(enc, BorderLayout.NORTH);

        JPanel cuerpo = new JPanel(new GridBagLayout());
        cuerpo.setOpaque(false);
        GridBagConstraints k = new GridBagConstraints();
        k.gridx = 0;
        k.weightx = 1;
        k.fill = GridBagConstraints.HORIZONTAL;
        k.anchor = GridBagConstraints.WEST;
        int fila = 0;
        for (Rubrica.Criterio cr : Rubrica.CRITERIOS) {
            k.gridy = fila++;
            k.insets = new Insets(8, 0, 2, 0);
            cuerpo.add(Estilo.etiqueta(cr.nombre() + "  —  " + cr.ayuda(), Font.BOLD, 13, Estilo.TEXTO), k);
            JComboBox<String> combo = new JComboBox<>();
            combo.addItem(SIN_ELEGIR);
            for (Rubrica.Nivel n : cr.niveles()) {
                combo.addItem(n.puntos() + " pts — " + n.descripcion());
            }
            combo.setFont(Estilo.fuente(Font.PLAIN, 13));
            combo.setPreferredSize(new Dimension(660, 32));
            combo.addActionListener(e -> actualizar());
            combos.add(combo);
            k.gridy = fila++;
            k.insets = new Insets(0, 0, 4, 0);
            cuerpo.add(combo, k);
        }
        add(cuerpo, BorderLayout.CENTER);

        JPanel pie = new JPanel(new BorderLayout());
        pie.setOpaque(false);
        JPanel resultado = new JPanel();
        resultado.setOpaque(false);
        resultado.setLayout(new javax.swing.BoxLayout(resultado, javax.swing.BoxLayout.Y_AXIS));
        resultado.add(lblTotal);
        resultado.add(lblNivel);
        pie.add(resultado, BorderLayout.WEST);
        JPanel botones = new JPanel(new java.awt.FlowLayout(java.awt.FlowLayout.RIGHT, 10, 0));
        botones.setOpaque(false);
        botones.add(btnCancelar);
        botones.add(btnUsar);
        pie.add(botones, BorderLayout.EAST);
        add(pie, BorderLayout.SOUTH);

        btnUsar.setEnabled(false);
        btnUsar.addActionListener(e -> {
            int total = getTotal();
            if (total >= 0) {
                alUsar.accept(total);
            }
        });
        btnCancelar.addActionListener(e -> {
            if (alCancelar != null) {
                alCancelar.run();
            }
        });
    }

    /** Indice calculado, o -1 si faltan criterios por calificar. */
    public int getTotal() {
        int[] sel = new int[combos.size()];
        for (int i = 0; i < sel.length; i++) {
            sel[i] = combos.get(i).getSelectedIndex() - 1; // 0 = "elija"
        }
        for (int s : sel) {
            if (s < 0) {
                return -1;
            }
        }
        return Rubrica.total(sel);
    }

    private void actualizar() {
        int total = getTotal();
        if (total < 0) {
            Estilo.neutro(lblTotal, "Califique los 5 criterios");
            lblNivel.setText(" ");
            btnUsar.setEnabled(false);
        } else {
            lblTotal.setText("Índice de gravedad: " + total);
            lblTotal.setForeground(Estilo.AZUL);
            Estilo.neutro(lblNivel, "Lectura: " + Rubrica.nivelUrgencia(total));
            btnUsar.setEnabled(true);
        }
    }
}
