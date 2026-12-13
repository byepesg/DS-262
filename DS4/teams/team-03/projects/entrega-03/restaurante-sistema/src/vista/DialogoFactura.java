package vista;

import java.awt.BorderLayout;
import java.awt.Color;
import java.awt.Desktop;
import java.awt.Dimension;
import java.awt.FlowLayout;
import java.awt.Font;
import java.awt.GridLayout;
import java.awt.print.PrinterException;
import java.io.File;
import java.io.IOException;
import javax.swing.BorderFactory;
import javax.swing.JDialog;
import javax.swing.JEditorPane;
import javax.swing.JFrame;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.SwingUtilities;
import vista.componentes.Boton;
import vista.componentes.EstiloScroll;
import vista.componentes.Icono;
import vista.componentes.Insignia;

/** Ventana con la vista previa de la factura y botones para imprimirla o abrirla. */
public class DialogoFactura extends JDialog {

    private final JEditorPane documento;
    private final File archivo;

    public DialogoFactura(JFrame padre, String titulo, String html, String rutaArchivo,
                          boolean guardadaEnBD, boolean anulada) {
        super(padre, titulo, true);
        this.archivo = (rutaArchivo == null || rutaArchivo.isEmpty()) ? null : new File(rutaArchivo);

        JPanel raiz = new JPanel(new BorderLayout());
        raiz.setBackground(Tema.SUPERFICIE);

        // ---- Encabezado ----
        JLabel etiquetaTitulo = new JLabel(titulo);
        etiquetaTitulo.setFont(Tema.fuente(Font.BOLD, 17));
        etiquetaTitulo.setForeground(Tema.TEXTO);
        etiquetaTitulo.setIcon(new Icono(Icono.Tipo.FACTURA, 20, anulada ? Tema.PELIGRO_TEXTO : Tema.EXITO_TEXTO));
        etiquetaTitulo.setIconTextGap(10);

        Insignia estadoBD = guardadaEnBD
                ? new Insignia("Guardada en la base de datos", Tema.EXITO_SUAVE, Tema.EXITO_TEXTO, new Color(0x14532D))
                : new Insignia("No se guardó en la base de datos (sin conexión)",
                               new Color(0x3B1322), Tema.PELIGRO_TEXTO, new Color(0x7F1D1D));

        JLabel ruta = new JLabel(archivo == null ? "" : "Archivo: " + archivo.getAbsolutePath());
        ruta.setFont(Tema.fuenteMono(Font.PLAIN, 11));
        ruta.setForeground(Tema.TEXTO_TENUE);

        JPanel lineaEstado = new JPanel(new FlowLayout(FlowLayout.LEFT, 0, 0));
        lineaEstado.setOpaque(false);
        lineaEstado.add(estadoBD);

        JPanel encabezado = new JPanel(new GridLayout(3, 1, 0, 6));
        encabezado.setOpaque(false);
        encabezado.setBorder(BorderFactory.createEmptyBorder(16, 20, 14, 20));
        encabezado.add(etiquetaTitulo);
        encabezado.add(lineaEstado);
        encabezado.add(ruta);

        // ---- Documento (vista previa en blanco, como en papel) ----
        documento = new JEditorPane("text/html", html);
        documento.setEditable(false);
        documento.setBackground(Color.WHITE);
        documento.setCaretPosition(0);
        documento.setBorder(BorderFactory.createEmptyBorder(8, 8, 8, 8));
        JScrollPane scroll = new JScrollPane(documento);
        EstiloScroll.aplicar(scroll);
        scroll.getViewport().setOpaque(true);
        scroll.getViewport().setBackground(Color.WHITE);
        JPanel marcoDocumento = new JPanel(new BorderLayout());
        marcoDocumento.setOpaque(false);
        marcoDocumento.setBorder(BorderFactory.createEmptyBorder(0, 20, 0, 20));
        marcoDocumento.add(scroll, BorderLayout.CENTER);

        // ---- Botones ----
        Boton imprimir = new Boton("Imprimir", new Icono(Icono.Tipo.FACTURA, 16, Tema.TEXTO), Boton.Variante.PRIMARIO);
        Boton navegador = new Boton("Abrir en navegador", null, Boton.Variante.SECUNDARIO);
        Boton cerrar = new Boton("Cerrar", null, Boton.Variante.SECUNDARIO);
        for (Boton b : new Boton[]{imprimir, navegador, cerrar}) {
            b.setFont(Tema.fuente(Font.BOLD, 13));
            b.setBorder(BorderFactory.createEmptyBorder(9, 16, 9, 16));
            b.setRadio(10);
        }
        navegador.setEnabled(archivo != null && Desktop.isDesktopSupported());

        imprimir.addActionListener(e -> imprimir());
        navegador.addActionListener(e -> abrirEnNavegador());
        cerrar.addActionListener(e -> dispose());

        JPanel botones = new JPanel(new FlowLayout(FlowLayout.RIGHT, 10, 0));
        botones.setOpaque(false);
        botones.setBorder(BorderFactory.createEmptyBorder(14, 20, 16, 20));
        botones.add(navegador);
        botones.add(cerrar);
        botones.add(imprimir);

        raiz.add(encabezado, BorderLayout.NORTH);
        raiz.add(marcoDocumento, BorderLayout.CENTER);
        raiz.add(botones, BorderLayout.SOUTH);
        setContentPane(raiz);

        setSize(new Dimension(780, 760));
        setLocationRelativeTo(padre);
        SwingUtilities.invokeLater(() -> documento.scrollRectToVisible(new java.awt.Rectangle(0, 0, 1, 1)));
    }

    /** Abre el dialogo de impresion del sistema (impresora real o "Guardar como PDF"). */
    private void imprimir() {
        try {
            documento.print();
        } catch (PrinterException ex) {
            JOptionPane.showMessageDialog(this, "No se pudo imprimir: " + ex.getMessage());
        }
    }

    private void abrirEnNavegador() {
        if (archivo == null) {
            return;
        }
        try {
            Desktop escritorio = Desktop.getDesktop();
            if (escritorio.isSupported(Desktop.Action.BROWSE)) {
                escritorio.browse(archivo.toURI());
            } else {
                escritorio.open(archivo);
            }
        } catch (IOException | UnsupportedOperationException ex) {
            JOptionPane.showMessageDialog(this,
                    "No se pudo abrir el navegador.\nEl archivo está en:\n" + archivo.getAbsolutePath());
        }
    }
}
