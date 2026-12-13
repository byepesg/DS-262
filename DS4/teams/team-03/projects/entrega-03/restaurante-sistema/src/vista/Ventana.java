package vista;

import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.Color;
import java.awt.Component;
import java.awt.Dimension;
import java.awt.FlowLayout;
import java.awt.Font;
import java.awt.Graphics;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import java.awt.GridLayout;
import java.awt.Insets;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JComboBox;
import javax.swing.JComponent;
import javax.swing.JFrame;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.SwingConstants;
import javax.swing.UIManager;
import vista.componentes.ArregloVisual;
import vista.componentes.Boton;
import vista.componentes.ComboOscuro;
import vista.componentes.EstiloScroll;
import vista.componentes.Icono;
import vista.componentes.Insignia;
import vista.componentes.Tarjeta;

/**
 * Ventana principal del restaurante.
 * Solo se encarga de dibujar; toda la logica vive en los controladores,
 * que se comunican con esta clase a traves de los metodos publicos del final.
 */
public class Ventana extends JFrame {

    // Anchos fijos de las columnas para que encabezados y filas queden alineados
    private static final int ANCHO_PRECIO = 150;
    private static final int ANCHO_ACCION = 90;
    private static final int ANCHO_MESA_COCINA = 140;
    private static final int ANCHO_ACCION_COCINA = 150;

    private static final DateTimeFormatter FORMATO_HORA =
            DateTimeFormatter.ofPattern("hh:mm:ss a", new Locale("es", "CO"));
    private static final Pattern PATRON_PLATOS = Pattern.compile("(\\d+)\\s+plato");

    // Navegacion
    private JPanel contenedorPaneles;
    private CardLayout tarjetasPaneles;
    private Boton navMesero;
    private Boton navCocina;
    private Boton navEstructuras;
    private final boolean mostrarMesero;
    private final boolean mostrarCocina;
    private final boolean mostrarEstructuras;

    // Paneles
    private JPanel panelMesero;
    private JPanel panelCocina;
    private JPanel panelEstructuras;

    // Panel mesero
    private JComboBox<String> meseroBtn;
    private JComboBox<String> mesaBtn;
    private JPanel filaChipsMesas;
    private final ArrayList<Boton> chipsMesas = new ArrayList<>();

    private JPanel listaPedidos;
    private JPanel contenedorOrden;
    private CardLayout tarjetasOrden;
    private JLabel textoOrdenVacia;
    private JLabel tituloOrden;
    private JLabel totalLabel;
    private JLabel detalleTotales;
    private JComboBox<String> selectorPlato;
    private Boton agregarPlato;
    private ActionListener quitarPedidoListener;

    private Boton enviarCocina;
    private Boton generarFactura;
    private Boton revertirFactura;
    private Boton descartarPendientes;
    private JLabel resumenMesa;

    // Panel cocina
    private JPanel listaPedidosCocina;
    private JPanel contenedorCocina;
    private CardLayout tarjetasCocina;
    private JLabel resumenCocina;
    private final ArrayList<FilaCocina> filasCocina = new ArrayList<>();
    private ActionListener pedidoCompletadoListener;
    private ActionListener verFacturaListener;

    // Panel estructuras (Cola y Pila)
    private ArregloVisual arregloCola;
    private ArregloVisual arregloPila;
    private JLabel datosCola;
    private JLabel datosPila;
    private JPanel listaCola;
    private JPanel listaPila;
    private JPanel listaHistorial;
    private JLabel resumenHistorial;


    public Ventana(boolean mostrarMesero, boolean mostrarCocina, boolean mostrarEstructuras) {
        this.mostrarMesero = mostrarMesero;
        this.mostrarCocina = mostrarCocina;
        this.mostrarEstructuras = mostrarEstructuras;
        configurarAparienciaGlobal();

        this.setSize(1180, 820);
        this.setMinimumSize(new Dimension(980, 680));
        this.setDefaultCloseOperation(EXIT_ON_CLOSE);
        this.setTitle("restaurante-sistema");
        this.setLocationRelativeTo(null);

        JPanel raiz = new JPanel(new BorderLayout());
        raiz.setBackground(Tema.FONDO);

        iniciarPanelMesero();
        iniciarPanelCocina();
        iniciarPanelEstructuras();

        tarjetasPaneles = new CardLayout();
        contenedorPaneles = new JPanel(tarjetasPaneles);
        contenedorPaneles.setOpaque(false);
        if (mostrarMesero) {
            contenedorPaneles.add(panelMesero, "mesero");
        }
        if (mostrarCocina) {
            contenedorPaneles.add(panelCocina, "cocina");
        }
        if (mostrarEstructuras) {
            contenedorPaneles.add(panelEstructuras, "estructuras");
        }
        if (!mostrarMesero && !mostrarCocina && !mostrarEstructuras) {
            JLabel sinPermisos = etiqueta(
                    "Su rol no tiene permisos para acceder a los paneles.",
                    Font.PLAIN, 14, Tema.TEXTO_SECUNDARIO);
            sinPermisos.setHorizontalAlignment(SwingConstants.CENTER);
            contenedorPaneles.add(sinPermisos, "sin-permisos");
        }

        raiz.add(crearEncabezado(), BorderLayout.NORTH);
        raiz.add(contenedorPaneles, BorderLayout.CENTER);
        raiz.add(crearPiePagina(), BorderLayout.SOUTH);
        this.setContentPane(raiz);

        if (mostrarMesero) {
            mostrarPanel("mesero");
        } else if (mostrarCocina) {
            mostrarPanel("cocina");
        } else if (mostrarEstructuras) {
            mostrarPanel("estructuras");
        } else {
            tarjetasPaneles.show(contenedorPaneles, "sin-permisos");
        }
    }

    /** Colores por defecto para los dialogos (JOptionPane) y tooltips. */
    private void configurarAparienciaGlobal() {
        UIManager.put("OptionPane.background", Tema.SUPERFICIE);
        UIManager.put("Panel.background", Tema.SUPERFICIE);
        UIManager.put("OptionPane.messageForeground", Tema.TEXTO);
        UIManager.put("OptionPane.messageFont", Tema.fuente(Font.PLAIN, 14));
        UIManager.put("OptionPane.buttonFont", Tema.fuente(Font.BOLD, 13));
        UIManager.put("OptionPane.yesButtonText", "S\u00ed");
        UIManager.put("OptionPane.noButtonText", "No");
        UIManager.put("OptionPane.okButtonText", "Aceptar");
        UIManager.put("OptionPane.cancelButtonText", "Cancelar");
        UIManager.put("Button.background", Tema.SUPERFICIE_ALTA);
        UIManager.put("Button.foreground", Tema.TEXTO);
        UIManager.put("ToolTip.background", Tema.SUPERFICIE_ALTA);
        UIManager.put("ToolTip.foreground", Tema.TEXTO);
        UIManager.put("ToolTip.border", BorderFactory.createLineBorder(Tema.BORDE));
    }

    // =============================== ENCABEZADO ===============================

    private JComponent crearEncabezado() {
        JPanel encabezado = new JPanel(new BorderLayout()) {
            @Override
            protected void paintComponent(Graphics g) {
                super.paintComponent(g);
                g.setColor(Tema.BORDE);
                g.fillRect(0, getHeight() - 1, getWidth(), 1);
            }
        };
        encabezado.setBackground(Tema.SUPERFICIE);
        encabezado.setBorder(BorderFactory.createEmptyBorder(14, 24, 14, 24));

        // Marca: logo + nombre + subtitulo
        Tarjeta logo = new Tarjeta(new BorderLayout(), Tema.ACENTO_SUAVE, new Color(0x7A4E0A), 12, 0);
        logo.setPreferredSize(new Dimension(44, 44));
        JLabel iconoLogo = new JLabel(new Icono(Icono.Tipo.RESTAURANTE, 24, Tema.ACENTO));
        iconoLogo.setHorizontalAlignment(SwingConstants.CENTER);
        logo.add(iconoLogo, BorderLayout.CENTER);

        JLabel titulo = etiqueta("restaurante-sistema", Font.BOLD, 18, Tema.TEXTO);
        Insignia activo = new Insignia("Activo", Tema.EXITO_SUAVE, Tema.EXITO_TEXTO, new Color(0x14532D));

        JPanel lineaTitulo = transparente(new FlowLayout(FlowLayout.LEFT, 0, 0));
        lineaTitulo.add(titulo);
        lineaTitulo.add(Box.createHorizontalStrut(10));
        lineaTitulo.add(activo);

        JLabel subtitulo = etiqueta("Sistema de Restaurante  •  Mesero, Cocina y Estructuras de Datos",
                Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);

        JPanel textos = transparente(null);
        textos.setLayout(new BoxLayout(textos, BoxLayout.Y_AXIS));
        lineaTitulo.setAlignmentX(Component.LEFT_ALIGNMENT);
        subtitulo.setAlignmentX(Component.LEFT_ALIGNMENT);
        textos.add(lineaTitulo);
        textos.add(Box.createVerticalStrut(3));
        textos.add(subtitulo);

        JPanel marca = transparente(new FlowLayout(FlowLayout.LEFT, 12, 0));
        marca.add(logo);
        marca.add(textos);

        // Navegacion entre paneles
        Tarjeta navegacion = new Tarjeta(
                new FlowLayout(FlowLayout.RIGHT, 4, 0), Tema.FONDO, Tema.BORDE, 14, 5);
        if (mostrarMesero) {
            navMesero = new Boton("Panel Mesero", new Icono(Icono.Tipo.CUBIERTOS, 16, Tema.TEXTO), Boton.Variante.FANTASMA);
            configurarBotonNavegacion(navMesero);
            navMesero.addActionListener(e -> mostrarPanel("mesero"));
            navegacion.add(navMesero);
        }
        if (mostrarCocina) {
            navCocina = new Boton("Panel Cocina", new Icono(Icono.Tipo.COCINA, 16, Tema.TEXTO), Boton.Variante.FANTASMA);
            configurarBotonNavegacion(navCocina);
            navCocina.addActionListener(e -> mostrarPanel("cocina"));
            navegacion.add(navCocina);
        }
        if (mostrarEstructuras) {
            navEstructuras = new Boton("Cola y Pila", new Icono(Icono.Tipo.PILA, 16, Tema.TEXTO), Boton.Variante.FANTASMA);
            configurarBotonNavegacion(navEstructuras);
            navEstructuras.addActionListener(e -> mostrarPanel("estructuras"));
            navegacion.add(navEstructuras);
        }

        JPanel derecha = transparente(new GridBagLayout());
        derecha.add(navegacion);

        encabezado.add(marca, BorderLayout.WEST);
        encabezado.add(derecha, BorderLayout.EAST);
        return encabezado;
    }

    private JComponent crearPiePagina() {
        JLabel pie = etiqueta("restaurante-sistema  •  Estructuras de Datos (Cola y Pila)  •  Java Swing",
                Font.PLAIN, 12, Tema.TEXTO_TENUE);
        pie.setHorizontalAlignment(SwingConstants.CENTER);
        pie.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(1, 0, 0, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(12, 0, 12, 0)));
        pie.setOpaque(true);
        pie.setBackground(Tema.FONDO);
        return pie;
    }

    private void mostrarPanel(String nombre) {
        if (("mesero".equals(nombre) && !mostrarMesero)
                || ("cocina".equals(nombre) && !mostrarCocina)
                || ("estructuras".equals(nombre) && !mostrarEstructuras)) {
            return;
        }
        tarjetasPaneles.show(contenedorPaneles, nombre);
        if (navMesero != null) {
            navMesero.setSeleccionado(nombre.equals("mesero"));
        }
        if (navCocina != null) {
            navCocina.setSeleccionado(nombre.equals("cocina"));
        }
        if (navEstructuras != null) {
            navEstructuras.setSeleccionado(nombre.equals("estructuras"));
        }
    }

    private void configurarBotonNavegacion(Boton boton) {
        boton.setRadio(10);
        boton.setBorder(BorderFactory.createEmptyBorder(9, 16, 9, 16));
    }

    // ============================== PANEL MESERO ==============================

    private void iniciarPanelMesero() {
        panelMesero = transparente(new BorderLayout(0, 16));
        panelMesero.setBorder(BorderFactory.createEmptyBorder(20, 24, 20, 24));

        panelMesero.add(crearSeccionSeleccion(), BorderLayout.NORTH);
        panelMesero.add(crearSeccionOrden(), BorderLayout.CENTER);
        panelMesero.add(crearSeccionAcciones(), BorderLayout.SOUTH);
    }

    /** Tarjeta superior: desplegables de mesa y mesero + accesos rapidos a cada mesa. */
    private JComponent crearSeccionSeleccion() {
        mesaBtn = new ComboOscuro<>(new String[]{"1"});
        meseroBtn = new ComboOscuro<>(new String[]{"Mesero x"});

        JPanel selectores = transparente(new GridLayout(1, 2, 16, 0));
        selectores.add(crearCampo(Icono.Tipo.MESA, Tema.ACENTO, "Mesa:", mesaBtn));
        selectores.add(crearCampo(Icono.Tipo.USUARIO, Tema.INFO, "Mesero:", meseroBtn));

        filaChipsMesas = transparente(new FlowLayout(FlowLayout.LEFT, 8, 0));

        JLabel etiquetaMesas = etiqueta("MESAS", Font.BOLD, 11, Tema.TEXTO_SECUNDARIO);
        etiquetaMesas.setBorder(BorderFactory.createEmptyBorder(0, 0, 0, 6));

        JPanel lineaChips = transparente(new BorderLayout());
        lineaChips.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(1, 0, 0, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(14, 0, 0, 0)));
        lineaChips.add(etiquetaMesas, BorderLayout.WEST);
        lineaChips.add(filaChipsMesas, BorderLayout.CENTER);

        Tarjeta tarjeta = new Tarjeta(new BorderLayout(0, 14), Tema.SUPERFICIE, Tema.BORDE, 16, 18);
        tarjeta.add(selectores, BorderLayout.CENTER);
        tarjeta.add(lineaChips, BorderLayout.SOUTH);

        // Mantener los chips sincronizados con el desplegable
        mesaBtn.addActionListener(e -> sincronizarMesaSeleccionada());
        return tarjeta;
    }

    private JComponent crearCampo(Icono.Tipo tipoIcono, Color colorIcono, String texto, JComboBox<String> combo) {
        JLabel etiqueta = etiqueta(texto, Font.BOLD, 14, Tema.TEXTO);
        etiqueta.setIcon(new Icono(tipoIcono, 18, colorIcono));
        etiqueta.setIconTextGap(8);
        etiqueta.setBorder(BorderFactory.createEmptyBorder(0, 0, 0, 12));

        Tarjeta campo = new Tarjeta(new BorderLayout(), Tema.FONDO, Tema.BORDE, 12, 12);
        campo.add(etiqueta, BorderLayout.WEST);
        campo.add(combo, BorderLayout.CENTER);
        return campo;
    }

    /** Tarjeta central: lista de platos de la mesa, selector de plato y total. */
    private JComponent crearSeccionOrden() {
        Tarjeta tarjeta = new Tarjeta(new BorderLayout(), Tema.SUPERFICIE, Tema.BORDE, 16, 18);

        // Titulo + encabezado de columnas
        tituloOrden = etiqueta("Orden de la Mesa 1", Font.BOLD, 16, Tema.TEXTO);
        tituloOrden.setBorder(BorderFactory.createEmptyBorder(0, 4, 12, 0));

        JPanel columnas = filaColumnas(
                encabezadoColumna("PLATO", SwingConstants.LEFT),
                encabezadoColumna("PRECIO", SwingConstants.RIGHT),
                encabezadoColumna("ACCIÓN", SwingConstants.CENTER),
                ANCHO_PRECIO, ANCHO_ACCION);
        columnas.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(0, 0, 1, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(0, 4, 10, 4)));

        resumenMesa = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
        resumenMesa.setBorder(BorderFactory.createEmptyBorder(0, 0, 12, 4));
        JPanel lineaTitulo = transparente(new BorderLayout());
        lineaTitulo.add(tituloOrden, BorderLayout.WEST);
        lineaTitulo.add(resumenMesa, BorderLayout.EAST);

        JPanel cabecera = transparente(new BorderLayout());
        cabecera.add(lineaTitulo, BorderLayout.NORTH);
        cabecera.add(columnas, BorderLayout.SOUTH);

        // Lista de platos (solo contiene filas, el controlador usa su posicion)
        listaPedidos = transparente(null);
        listaPedidos.setLayout(new BoxLayout(listaPedidos, BoxLayout.Y_AXIS));
        JPanel envoltura = transparente(new BorderLayout());
        envoltura.add(listaPedidos, BorderLayout.NORTH);
        JScrollPane scroll = new JScrollPane(envoltura);
        EstiloScroll.aplicar(scroll);

        textoOrdenVacia = etiqueta("No hay platos agregados a la Mesa 1", Font.PLAIN, 16, Tema.TEXTO_SECUNDARIO);
        JComponent vacio = crearEstadoVacio(Icono.Tipo.COCINA, textoOrdenVacia,
                "Selecciona un plato del menú y pulsa \"+\" para comenzar el pedido.");

        tarjetasOrden = new CardLayout();
        contenedorOrden = transparente(tarjetasOrden);
        contenedorOrden.add(scroll, "lista");
        contenedorOrden.add(vacio, "vacio");
        tarjetasOrden.show(contenedorOrden, "vacio");

        // Pie: selector + boton agregar + total
        selectorPlato = new ComboOscuro<>(new String[0]);
        selectorPlato.setPreferredSize(new Dimension(300, 42));
        agregarPlato = new Boton("", new Icono(Icono.Tipo.MAS, 18, Tema.TEXTO), Boton.Variante.PRIMARIO);
        agregarPlato.setBorder(BorderFactory.createEmptyBorder(10, 12, 10, 12));
        agregarPlato.setRadio(10);
        agregarPlato.setToolTipText("Agregar plato a la mesa");

        descartarPendientes = new Boton("Descartar pendientes",
                new Icono(Icono.Tipo.BASURA, 15, Tema.TEXTO), Boton.Variante.SECUNDARIO);
        descartarPendientes.setFont(Tema.fuente(Font.BOLD, 13));
        descartarPendientes.setBorder(BorderFactory.createEmptyBorder(10, 14, 10, 14));
        descartarPendientes.setRadio(10);
        descartarPendientes.setToolTipText("Borra solo los platos que a\u00fan no se han enviado a cocina");

        JPanel agregar = transparente(new FlowLayout(FlowLayout.LEFT, 10, 0));
        agregar.add(selectorPlato);
        agregar.add(agregarPlato);
        agregar.add(Box.createHorizontalStrut(6));
        agregar.add(descartarPendientes);

        totalLabel = etiqueta(Tema.formatearPrecio(0), Font.BOLD, 24, Tema.EXITO_TEXTO);
        totalLabel.setFont(Tema.fuenteMono(Font.BOLD, 24));
        JLabel textoTotal = etiqueta("TOTAL", Font.BOLD, 12, Tema.TEXTO_SECUNDARIO);
        textoTotal.setBorder(BorderFactory.createEmptyBorder(0, 0, 0, 14));
        Tarjeta cajaTotal = new Tarjeta(new BorderLayout(), Tema.FONDO, Tema.BORDE, 12, 0);
        cajaTotal.setBorder(BorderFactory.createEmptyBorder(10, 18, 10, 18));
        cajaTotal.add(textoTotal, BorderLayout.WEST);
        cajaTotal.add(totalLabel, BorderLayout.CENTER);

        JPanel pie = transparente(new BorderLayout());
        pie.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(1, 0, 0, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(14, 0, 0, 0)));
        JPanel agregarCentrado = transparente(new GridBagLayout());
        agregarCentrado.add(agregar);
        pie.add(agregarCentrado, BorderLayout.WEST);
        detalleTotales = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
        detalleTotales.setHorizontalAlignment(SwingConstants.RIGHT);
        JPanel bloqueTotal = transparente(new FlowLayout(FlowLayout.RIGHT, 14, 0));
        bloqueTotal.add(detalleTotales);
        bloqueTotal.add(cajaTotal);
        JPanel bloqueTotalCentrado = transparente(new GridBagLayout());
        bloqueTotalCentrado.add(bloqueTotal);
        pie.add(bloqueTotalCentrado, BorderLayout.EAST);

        tarjeta.add(cabecera, BorderLayout.NORTH);
        tarjeta.add(contenedorOrden, BorderLayout.CENTER);
        tarjeta.add(pie, BorderLayout.SOUTH);
        return tarjeta;
    }

    private JComponent crearSeccionAcciones() {
        enviarCocina = new Boton("Enviar a Cocina", new Icono(Icono.Tipo.ENVIAR, 18, Tema.TEXTO), Boton.Variante.PRIMARIO);
        generarFactura = new Boton("Generar Factura", new Icono(Icono.Tipo.FACTURA, 18, Color.WHITE), Boton.Variante.EXITO);
        revertirFactura = new Boton("Revertir Factura", new Icono(Icono.Tipo.DESHACER, 18, Tema.TEXTO), Boton.Variante.SECUNDARIO);

        JPanel acciones = transparente(new GridLayout(1, 3, 16, 0));
        for (Boton b : new Boton[]{enviarCocina, generarFactura, revertirFactura}) {
            b.setFont(Tema.fuente(Font.BOLD, 15));
            b.setBorder(BorderFactory.createEmptyBorder(15, 18, 15, 18));
            acciones.add(b);
        }
        return acciones;
    }

    // ============================== PANEL COCINA ==============================

    private void iniciarPanelCocina() {
        panelCocina = transparente(new BorderLayout());
        panelCocina.setBorder(BorderFactory.createEmptyBorder(20, 24, 20, 24));

        Tarjeta tarjeta = new Tarjeta(new BorderLayout(), Tema.SUPERFICIE, Tema.BORDE, 16, 18);

        JLabel titulo = etiqueta("Pedidos en preparación", Font.BOLD, 16, Tema.TEXTO);
        JLabel descripcion = etiqueta("Se atienden en orden de llegada: el primero en entrar es el primero en salir.",
                Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
        JPanel textos = transparente(new GridLayout(2, 1, 0, 2));
        textos.setBorder(BorderFactory.createEmptyBorder(0, 4, 12, 0));
        textos.add(titulo);
        textos.add(descripcion);

        JPanel columnas = filaColumnas(
                encabezadoColumna("PLATO", SwingConstants.LEFT),
                encabezadoColumna("MESA", SwingConstants.CENTER),
                encabezadoColumna("ACCIÓN", SwingConstants.RIGHT),
                ANCHO_MESA_COCINA, ANCHO_ACCION_COCINA);
        columnas.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(0, 0, 1, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(0, 16, 10, 16)));

        JPanel cabecera = transparente(new BorderLayout());
        cabecera.add(textos, BorderLayout.NORTH);
        cabecera.add(columnas, BorderLayout.SOUTH);

        listaPedidosCocina = transparente(null);
        listaPedidosCocina.setLayout(new BoxLayout(listaPedidosCocina, BoxLayout.Y_AXIS));
        listaPedidosCocina.setBorder(BorderFactory.createEmptyBorder(8, 0, 0, 0));
        JPanel envoltura = transparente(new BorderLayout());
        envoltura.add(listaPedidosCocina, BorderLayout.NORTH);
        JScrollPane scroll = new JScrollPane(envoltura);
        EstiloScroll.aplicar(scroll);

        JComponent vacio = crearEstadoVacio(Icono.Tipo.CHECK,
                etiqueta("No hay pedidos en preparación", Font.PLAIN, 16, Tema.TEXTO_SECUNDARIO),
                "Los platos aparecerán aquí cuando el mesero envíe una orden.");

        tarjetasCocina = new CardLayout();
        contenedorCocina = transparente(tarjetasCocina);
        contenedorCocina.add(scroll, "lista");
        contenedorCocina.add(vacio, "vacio");
        tarjetasCocina.show(contenedorCocina, "vacio");

        resumenCocina = etiqueta("", Font.PLAIN, 13, Tema.TEXTO_SECUNDARIO);
        JLabel estructura = etiqueta("Estructura: Cola (FIFO)", Font.PLAIN, 12, Tema.TEXTO_TENUE);
        estructura.setFont(Tema.fuenteMono(Font.PLAIN, 12));
        JPanel pie = transparente(new BorderLayout());
        pie.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(1, 0, 0, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(12, 4, 0, 4)));
        pie.add(resumenCocina, BorderLayout.WEST);
        pie.add(estructura, BorderLayout.EAST);

        tarjeta.add(cabecera, BorderLayout.NORTH);
        tarjeta.add(contenedorCocina, BorderLayout.CENTER);
        tarjeta.add(pie, BorderLayout.SOUTH);
        panelCocina.add(tarjeta, BorderLayout.CENTER);

        actualizarResumenCocina();
    }

    /** Una fila (ticket) de la cola de cocina. */
    private class FilaCocina extends Tarjeta {
        final JLabel nombre;
        final Insignia siguiente;
        final JLabel posicion;

        FilaCocina(String plato, String mesa, String textoHora, String mesero) {
            super(new GridBagLayout(), null, null, 12, 0);
            setBorder(BorderFactory.createEmptyBorder(12, 16, 12, 12));

            nombre = etiqueta(plato, Font.BOLD, 15, Tema.TEXTO);
            siguiente = new Insignia("SIGUIENTE", Tema.ACENTO_SUAVE, Tema.ACENTO_HOVER, new Color(0x7A4E0A));
            siguiente.setFont(Tema.fuente(Font.BOLD, 10));

            JPanel lineaNombre = transparente(new FlowLayout(FlowLayout.LEFT, 0, 0));
            lineaNombre.add(nombre);
            lineaNombre.add(Box.createHorizontalStrut(10));
            lineaNombre.add(siguiente);

            JLabel hora = etiqueta(textoHora, Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
            hora.setIcon(new Icono(Icono.Tipo.RELOJ, 13, Tema.TEXTO_SECUNDARIO));
            hora.setIconTextGap(5);
            posicion = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_TENUE);

            JPanel detalles = transparente(new FlowLayout(FlowLayout.LEFT, 0, 0));
            detalles.add(hora);
            if (mesero != null && !mesero.isEmpty()) {
                detalles.add(Box.createHorizontalStrut(16));
                detalles.add(etiqueta("Mesero: " + mesero, Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO));
            }
            detalles.add(Box.createHorizontalStrut(16));
            detalles.add(posicion);

            JPanel info = transparente(new GridLayout(2, 1, 0, 4));
            info.add(lineaNombre);
            info.add(detalles);

            Insignia insigniaMesa = new Insignia("Mesa " + mesa, Tema.SUPERFICIE_ALTA, Tema.TEXTO, Tema.BORDE);
            insigniaMesa.setFont(Tema.fuente(Font.BOLD, 13));
            insigniaMesa.setBorder(BorderFactory.createEmptyBorder(5, 12, 5, 12));
            JPanel celdaMesa = transparente(new GridBagLayout());
            celdaMesa.setPreferredSize(new Dimension(ANCHO_MESA_COCINA, insigniaMesa.getPreferredSize().height + 4));
            celdaMesa.add(insigniaMesa);

            Boton completado = new Boton("Completado", new Icono(Icono.Tipo.CHECK, 16, Color.WHITE), Boton.Variante.EXITO);
            completado.setFont(Tema.fuente(Font.BOLD, 13));
            completado.setBorder(BorderFactory.createEmptyBorder(8, 14, 8, 14));
            completado.setRadio(10);
            completado.addActionListener((ActionEvent evento) -> {
                listaPedidosCocina.remove(this);
                filasCocina.remove(this);
                actualizarResumenCocina();
                listaPedidosCocina.revalidate();
                listaPedidosCocina.repaint();

                if (pedidoCompletadoListener != null) {
                    pedidoCompletadoListener.actionPerformed(
                            new ActionEvent(Ventana.this, ActionEvent.ACTION_PERFORMED, plato + ";" + mesa));
                }
            });
            JPanel celdaAccion = transparente(new FlowLayout(FlowLayout.RIGHT, 0, 0));
            celdaAccion.setPreferredSize(new Dimension(ANCHO_ACCION_COCINA, completado.getPreferredSize().height));
            celdaAccion.add(completado);

            GridBagConstraints c = new GridBagConstraints();
            c.gridy = 0;
            c.fill = GridBagConstraints.HORIZONTAL;
            c.gridx = 0;
            c.weightx = 1;
            add(info, c);
            c.weightx = 0;
            c.gridx = 1;
            add(celdaMesa, c);
            c.gridx = 2;
            add(celdaAccion, c);
        }

        void marcarPosicion(int indice) {
            boolean esPrimero = indice == 0;
            siguiente.setVisible(esPrimero);
            posicion.setText("Posición en cola #" + (indice + 1));
            setFondo(esPrimero ? new Color(0x1C1A17) : null);
            setColorBorde(esPrimero ? new Color(0x4A3410) : null);
            setFranja(esPrimero ? Tema.ACENTO : null);
        }

        @Override
        public Dimension getMaximumSize() {
            return new Dimension(Integer.MAX_VALUE, getPreferredSize().height);
        }
    }

    private void actualizarResumenCocina() {
        int cantidad = filasCocina.size();
        for (int i = 0; i < cantidad; i++) {
            filasCocina.get(i).marcarPosicion(i);
        }
        resumenCocina.setText("<html>Total en preparación: <b style='color:#E5E7EB'>" + cantidad
                + "</b> plato" + (cantidad == 1 ? "" : "s") + "</html>");
        tarjetasCocina.show(contenedorCocina, cantidad == 0 ? "vacio" : "lista");
        if (navCocina != null) {
            navCocina.setContador(String.valueOf(cantidad));
        }
    }


    // ============================ PANEL ESTRUCTURAS ===========================

    private void iniciarPanelEstructuras() {
        panelEstructuras = transparente(new BorderLayout(0, 16));
        panelEstructuras.setBorder(BorderFactory.createEmptyBorder(20, 24, 20, 24));

        // --- Cola ---
        arregloCola = new ArregloVisual();
        arregloCola.setColorOcupada(Tema.EXITO_HOVER);
        datosCola = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
        listaCola = listaVertical();
        JComponent tarjetaCola = crearTarjetaEstructura(
                Tema.EXITO_TEXTO,
                "Cola circular (FIFO) — Pedidos de cocina",
                "<html>El primer pedido en entrar es el primero en ser despachado (<b>FIFO</b>). "
                        + "Encolar y desencolar: <b>O(1)</b>.</html>",
                datosCola, arregloCola, "ELEMENTOS EN LA COLA (DE FRENTE A FIN)", listaCola);

        // --- Pila ---
        arregloPila = new ArregloVisual();
        arregloPila.setColorOcupada(Tema.ACENTO);
        datosPila = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
        listaPila = listaVertical();
        JComponent tarjetaPila = crearTarjetaEstructura(
                Tema.ACENTO,
                "Pila (LIFO) — Facturas y reversión",
                "<html>La última factura generada queda en el tope y es la primera en revertirse (<b>LIFO</b>). "
                        + "Push y pop: <b>O(1)</b>.</html>",
                datosPila, arregloPila, "ELEMENTOS EN LA PILA (DESDE EL TOPE)", listaPila);

        JPanel fila = transparente(new GridLayout(1, 2, 16, 0));
        fila.add(tarjetaCola);
        fila.add(tarjetaPila);

        // --- Historial ---
        Tarjeta historial = new Tarjeta(new BorderLayout(0, 10), Tema.SUPERFICIE, Tema.BORDE, 16, 18);
        JLabel tituloHistorial = etiqueta("Registro histórico de facturas emitidas", Font.BOLD, 16, Tema.TEXTO);
        tituloHistorial.setIcon(new Icono(Icono.Tipo.FACTURA, 18, Tema.EXITO_TEXTO));
        tituloHistorial.setIconTextGap(10);
        resumenHistorial = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);
        JPanel cabeceraHistorial = transparente(new BorderLayout());
        cabeceraHistorial.add(tituloHistorial, BorderLayout.WEST);
        cabeceraHistorial.add(resumenHistorial, BorderLayout.EAST);

        JPanel columnas = filaHistorial(new String[]{"NO.", "MESA", "MESERO", "PLATOS", "HORA", "TOTAL", "ESTADO", ""}, true, false, -1);
        columnas.setOpaque(true);
        columnas.setBackground(Tema.FONDO);

        listaHistorial = listaVertical();
        JPanel envoltura = transparente(new BorderLayout());
        envoltura.add(listaHistorial, BorderLayout.NORTH);
        JScrollPane scroll = new JScrollPane(envoltura);
        EstiloScroll.aplicar(scroll);

        JPanel tabla = transparente(new BorderLayout());
        tabla.add(columnas, BorderLayout.NORTH);
        tabla.add(scroll, BorderLayout.CENTER);

        historial.add(cabeceraHistorial, BorderLayout.NORTH);
        historial.add(tabla, BorderLayout.CENTER);
        historial.setPreferredSize(new Dimension(100, 230));

        panelEstructuras.add(fila, BorderLayout.CENTER);
        panelEstructuras.add(historial, BorderLayout.SOUTH);

        mostrarCola(new String[0], new String[0], new String[2], new String[2], 0, 0);
        mostrarPila(new String[0], new String[0], new String[0], new String[2], new String[2], -1);
        mostrarHistorial(new String[0][]);
    }

    private JComponent crearTarjetaEstructura(Color color, String titulo, String descripcion, JLabel datos,
                                              ArregloVisual arreglo, String tituloLista, JPanel lista) {
        Tarjeta tarjeta = new Tarjeta(new BorderLayout(0, 12), Tema.SUPERFICIE, Tema.BORDE, 16, 18);

        JLabel etiquetaTitulo = etiqueta(titulo, Font.BOLD, 15, Tema.TEXTO);
        etiquetaTitulo.setIcon(new Icono(Icono.Tipo.PILA, 18, color));
        etiquetaTitulo.setIconTextGap(10);
        JLabel etiquetaDescripcion = etiqueta(descripcion, Font.PLAIN, 12, Tema.TEXTO_SECUNDARIO);

        JPanel cabecera = transparente(new BorderLayout(0, 6));
        JPanel lineaTitulo = transparente(new BorderLayout());
        lineaTitulo.add(etiquetaTitulo, BorderLayout.WEST);
        lineaTitulo.add(datos, BorderLayout.EAST);
        cabecera.add(lineaTitulo, BorderLayout.NORTH);
        cabecera.add(etiquetaDescripcion, BorderLayout.CENTER);
        cabecera.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(0, 0, 1, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(0, 0, 12, 0)));

        JPanel bloqueArreglo = transparente(new BorderLayout(0, 6));
        bloqueArreglo.add(etiqueta("ARREGLO INTERNO", Font.BOLD, 11, Tema.TEXTO_SECUNDARIO), BorderLayout.NORTH);
        bloqueArreglo.add(arreglo, BorderLayout.CENTER);

        JPanel envoltura = transparente(new BorderLayout());
        envoltura.add(lista, BorderLayout.NORTH);
        JScrollPane scroll = new JScrollPane(envoltura);
        EstiloScroll.aplicar(scroll);

        JPanel bloqueLista = transparente(new BorderLayout(0, 8));
        bloqueLista.add(etiqueta(tituloLista, Font.BOLD, 11, Tema.TEXTO_SECUNDARIO), BorderLayout.NORTH);
        bloqueLista.add(scroll, BorderLayout.CENTER);

        JPanel cuerpo = transparente(new BorderLayout(0, 14));
        cuerpo.add(bloqueArreglo, BorderLayout.NORTH);
        cuerpo.add(bloqueLista, BorderLayout.CENTER);

        tarjeta.add(cabecera, BorderLayout.NORTH);
        tarjeta.add(cuerpo, BorderLayout.CENTER);
        return tarjeta;
    }

    private static JPanel listaVertical() {
        JPanel lista = transparente(null);
        lista.setLayout(new BoxLayout(lista, BoxLayout.Y_AXIS));
        return lista;
    }

    private static String textoDatos(int tamagno, int capacidad) {
        return "<html><span style='color:#94A3B8'>Tamaño:</span> <b style='color:#FBBF24'>" + tamagno
                + "</b> &nbsp; <span style='color:#94A3B8'>Capacidad:</span> <b style='color:#818CF8'>"
                + capacidad + "</b></html>";
    }

    /** Elemento de la lista de una estructura: marca a la izquierda, texto y valor a la derecha. */
    private static JComponent elementoEstructura(String marca, boolean destacado, Color colorMarca,
                                                 String titulo, String subtitulo, String valor, Color colorValor) {
        Tarjeta caja = new Tarjeta(new BorderLayout(12, 0), Tema.FONDO,
                destacado ? new Color(0x4A3410) : Tema.BORDE, 10, 0);
        caja.setBorder(BorderFactory.createEmptyBorder(9, 10, 9, 12));
        if (destacado) {
            caja.setFranja(colorMarca);
        }

        Insignia insignia = new Insignia(marca,
                destacado ? Tema.ACENTO_SUAVE : Tema.SUPERFICIE_ALTA,
                destacado ? Tema.ACENTO_HOVER : Tema.TEXTO_SECUNDARIO,
                destacado ? new Color(0x7A4E0A) : null);
        insignia.setFont(Tema.fuenteMono(Font.BOLD, 11));
        JPanel celdaInsignia = transparente(new GridBagLayout());
        celdaInsignia.add(insignia);

        JPanel textos = transparente(new GridLayout(subtitulo == null ? 1 : 2, 1, 0, 2));
        textos.add(etiqueta(titulo, Font.BOLD, 13, Tema.TEXTO));
        if (subtitulo != null) {
            textos.add(etiqueta(subtitulo, Font.PLAIN, 11, Tema.TEXTO_TENUE));
        }

        JLabel etiquetaValor = etiqueta(valor, Font.BOLD, 13, colorValor);
        if (valor.startsWith("$")) {
            etiquetaValor.setFont(Tema.fuenteMono(Font.BOLD, 13));
        }

        caja.add(celdaInsignia, BorderLayout.WEST);
        caja.add(textos, BorderLayout.CENTER);
        caja.add(etiquetaValor, BorderLayout.EAST);

        JPanel fila = transparente(new BorderLayout()) ;
        fila.setBorder(BorderFactory.createEmptyBorder(0, 0, 8, 4));
        fila.add(caja, BorderLayout.CENTER);
        fila.setMaximumSize(new Dimension(Integer.MAX_VALUE, fila.getPreferredSize().height));
        return fila;
    }

    private static JComponent mensajeListaVacia(String texto) {
        JLabel etiqueta = etiqueta(texto, Font.ITALIC, 13, Tema.TEXTO_TENUE);
        etiqueta.setBorder(BorderFactory.createEmptyBorder(6, 4, 6, 4));
        etiqueta.setAlignmentX(Component.LEFT_ALIGNMENT);
        return etiqueta;
    }

    // No. | Mesa | Mesero | Platos (se estira) | Hora | Total | Estado | Ver
    private static final int[] ANCHOS_HISTORIAL = {110, 70, 110, 0, 120, 110, 100, 44};

    /** @param indice posicion de la fila (0 = mas reciente) o -1 para el encabezado */
    private JPanel filaHistorial(String[] valores, boolean encabezado, boolean revertida, int indice) {
        JPanel fila = transparente(new GridBagLayout());
        fila.setBorder(BorderFactory.createCompoundBorder(
                BorderFactory.createMatteBorder(0, 0, 1, 0, Tema.BORDE),
                BorderFactory.createEmptyBorder(encabezado ? 9 : 6, 12, encabezado ? 9 : 6, 8)));
        GridBagConstraints c = new GridBagConstraints();
        c.gridy = 0;
        c.fill = GridBagConstraints.HORIZONTAL;
        for (int i = 0; i < valores.length; i++) {
            JComponent celda;
            boolean alDerecha = (i == 5);
            if (encabezado) {
                celda = encabezadoColumna(valores[i], alDerecha ? SwingConstants.RIGHT : SwingConstants.LEFT);
            } else if (i == 6) {
                Insignia estado = revertida
                        ? new Insignia("Anulada", new Color(0x3B1322), Tema.PELIGRO_TEXTO, null)
                        : new Insignia("Emitida", Tema.EXITO_SUAVE, Tema.EXITO_TEXTO, null);
                JPanel contenedor = transparente(new FlowLayout(FlowLayout.LEFT, 0, 0));
                contenedor.add(estado);
                celda = contenedor;
            } else if (i == 7) {
                Boton ver = new Boton("", new Icono(Icono.Tipo.FACTURA, 16, Tema.TEXTO_SECUNDARIO), Boton.Variante.FANTASMA);
                ver.setBorder(BorderFactory.createEmptyBorder(6, 6, 6, 6));
                ver.setRadio(8);
                ver.setToolTipText("Ver / imprimir factura");
                ver.addActionListener(e -> {
                    if (verFacturaListener != null) {
                        verFacturaListener.actionPerformed(
                                new ActionEvent(Ventana.this, ActionEvent.ACTION_PERFORMED, String.valueOf(indice)));
                    }
                });
                JPanel contenedor = transparente(new FlowLayout(FlowLayout.CENTER, 0, 0));
                contenedor.add(ver);
                celda = contenedor;
            } else {
                Color color;
                if (i == 5) {
                    color = revertida ? Tema.TEXTO_TENUE : Tema.EXITO_TEXTO;
                } else if (i == 0) {
                    color = revertida ? Tema.TEXTO_TENUE : Tema.ACENTO_HOVER;
                } else if (i == 1) {
                    color = Tema.TEXTO;
                } else {
                    color = Tema.TEXTO_SECUNDARIO;
                }
                JLabel l = etiqueta(valores[i], (i <= 1 || i == 5) ? Font.BOLD : Font.PLAIN, 13, color);
                if (i == 0 || i == 4 || i == 5) {
                    l.setFont(Tema.fuenteMono((i == 4) ? Font.PLAIN : Font.BOLD, 13));
                }
                l.setHorizontalAlignment(alDerecha ? SwingConstants.RIGHT : SwingConstants.LEFT);
                l.setToolTipText(i == 3 ? valores[i] : null);
                celda = l;
            }
            c.gridx = i;
            c.weightx = ANCHOS_HISTORIAL[i] == 0 ? 1 : 0;
            int alto = Math.max(celda.getPreferredSize().height, 30);
            if (ANCHOS_HISTORIAL[i] > 0) {
                int ancho = ANCHOS_HISTORIAL[i];
                celda.setPreferredSize(new Dimension(ancho, alto));
                celda.setMinimumSize(new Dimension(ancho, alto));
            } else {
                celda.setPreferredSize(new Dimension(50, alto));
            }
            c.insets = new Insets(0, (i == 6) ? 16 : 0, 0, (i == 3) ? 16 : 0);
            fila.add(celda, c);
        }
        fila.setMaximumSize(new Dimension(Integer.MAX_VALUE, fila.getPreferredSize().height));
        return fila;
    }

    private static Insignia insigniaEstado(String estado) {
        Insignia insignia;
        if ("EN_COCINA".equals(estado)) {
            insignia = new Insignia("EN COCINA", Tema.ACENTO_SUAVE, Tema.ACENTO_HOVER, new Color(0x7A4E0A));
        } else if ("SERVIDO".equals(estado)) {
            insignia = new Insignia("SERVIDO", Tema.EXITO_SUAVE, Tema.EXITO_TEXTO, new Color(0x14532D));
        } else {
            insignia = new Insignia("PENDIENTE", new Color(0x1E2142), Tema.INFO, new Color(0x3730A3));
        }
        insignia.setFont(Tema.fuente(Font.BOLD, 10));
        return insignia;
    }

    // ============================ AYUDAS VISUALES =============================

    private static JPanel transparente(java.awt.LayoutManager layout) {
        JPanel panel = (layout == null) ? new JPanel() : new JPanel(layout);
        panel.setOpaque(false);
        return panel;
    }

    private static JLabel etiqueta(String texto, int estilo, float tamano, Color color) {
        JLabel etiqueta = new JLabel(texto);
        etiqueta.setFont(Tema.fuente(estilo, tamano));
        etiqueta.setForeground(color);
        return etiqueta;
    }

    private static JLabel encabezadoColumna(String texto, int alineacion) {
        JLabel etiqueta = etiqueta(texto, Font.BOLD, 11, Tema.TEXTO_SECUNDARIO);
        etiqueta.setHorizontalAlignment(alineacion);
        return etiqueta;
    }

    /** Fila de 3 columnas: la primera se estira y las otras dos tienen ancho fijo. */
    private static JPanel filaColumnas(JComponent primera, JComponent segunda, JComponent tercera,
                                       int anchoSegunda, int anchoTercera) {
        JPanel fila = transparente(new GridBagLayout());
        GridBagConstraints c = new GridBagConstraints();
        c.gridy = 0;
        c.fill = GridBagConstraints.HORIZONTAL;
        c.anchor = GridBagConstraints.CENTER;

        c.gridx = 0;
        c.weightx = 1;
        fila.add(primera, c);

        c.weightx = 0;
        c.gridx = 1;
        segunda.setPreferredSize(new Dimension(anchoSegunda, segunda.getPreferredSize().height));
        fila.add(segunda, c);

        c.gridx = 2;
        tercera.setPreferredSize(new Dimension(anchoTercera, tercera.getPreferredSize().height));
        fila.add(tercera, c);
        return fila;
    }

    private static JComponent crearEstadoVacio(Icono.Tipo tipoIcono, JLabel titulo, String detalle) {
        JLabel icono = new JLabel(new Icono(tipoIcono, 40, Tema.TEXTO_TENUE));
        JLabel texto = etiqueta(detalle, Font.PLAIN, 13, Tema.TEXTO_TENUE);
        for (JLabel l : new JLabel[]{icono, titulo, texto}) {
            l.setAlignmentX(Component.CENTER_ALIGNMENT);
        }
        JPanel columna = transparente(null);
        columna.setLayout(new BoxLayout(columna, BoxLayout.Y_AXIS));
        columna.add(icono);
        columna.add(Box.createVerticalStrut(14));
        columna.add(titulo);
        columna.add(Box.createVerticalStrut(6));
        columna.add(texto);

        JPanel centrado = transparente(new GridBagLayout());
        centrado.add(columna);
        return centrado;
    }

    /** Actualiza el resaltado de los chips y los textos que dependen de la mesa actual. */
    private void sincronizarMesaSeleccionada() {
        int indice = mesaBtn.getSelectedIndex();
        for (int i = 0; i < chipsMesas.size(); i++) {
            chipsMesas.get(i).setSeleccionado(i == indice);
        }
        int numero = (indice >= 0) ? indice + 1 : 1;
        tituloOrden.setText("Orden de la Mesa " + numero);
        textoOrdenVacia.setText("No hay platos agregados a la Mesa " + numero);
    }

    private void reconstruirChipsMesas(String[] opciones) {
        filaChipsMesas.removeAll();
        chipsMesas.clear();
        for (int i = 0; i < opciones.length; i++) {
            final int indice = i;
            Boton chip = new Boton("Mesa " + (i + 1), null, Boton.Variante.PASTILLA);
            chip.setFont(Tema.fuente(Font.BOLD, 13));
            chip.setBorder(BorderFactory.createEmptyBorder(6, 14, 6, 14));
            chip.setRadio(10);
            chip.setToolTipText(opciones[i]);

            Matcher m = PATRON_PLATOS.matcher(opciones[i]);
            if (m.find()) {
                chip.setContador(m.group(1));       // mesa ocupada: muestra cantidad de platos
            }
            chip.addActionListener(e -> mesaBtn.setSelectedIndex(indice));
            chipsMesas.add(chip);
            filaChipsMesas.add(chip);
        }
        sincronizarMesaSeleccionada();
        filaChipsMesas.revalidate();
        filaChipsMesas.repaint();
    }

    private void actualizarVistaOrden() {
        int cantidad = listaPedidos.getComponentCount();
        for (int i = 0; i < cantidad; i++) {
            Component fila = listaPedidos.getComponent(i);
            if (fila instanceof FilaMesero) {
                ((FilaMesero) fila).numerar(i + 1);
            }
        }
        tarjetasOrden.show(contenedorOrden, cantidad == 0 ? "vacio" : "lista");
        listaPedidos.revalidate();
        listaPedidos.repaint();
    }

    /** Una fila de la orden del mesero. */
    private class FilaMesero extends JPanel {
        private final JLabel detalle;
        private final String textoDetalle;
        private boolean hover;

        FilaMesero(String plato, String precio, String estado, String textoDetalle) {
            super(new GridBagLayout());
            this.textoDetalle = textoDetalle;
            setOpaque(false);
            setBorder(BorderFactory.createCompoundBorder(
                    BorderFactory.createMatteBorder(0, 0, 1, 0, Tema.BORDE),
                    BorderFactory.createEmptyBorder(12, 8, 12, 4)));

            JLabel nombre = etiqueta(plato, Font.BOLD, 15, Tema.TEXTO);
            Insignia insigniaEstado = insigniaEstado(estado);
            JPanel lineaNombre = transparente(new FlowLayout(FlowLayout.LEFT, 0, 0));
            lineaNombre.add(nombre);
            lineaNombre.add(Box.createHorizontalStrut(10));
            lineaNombre.add(insigniaEstado);

            detalle = etiqueta("", Font.PLAIN, 12, Tema.TEXTO_TENUE);
            JPanel info = transparente(new GridLayout(2, 1, 0, 3));
            info.add(lineaNombre);
            info.add(detalle);

            JLabel etiquetaPrecio = etiqueta(Tema.formatearPrecio(precio), Font.BOLD, 15, Tema.ACENTO);
            etiquetaPrecio.setFont(Tema.fuenteMono(Font.BOLD, 15));
            etiquetaPrecio.setHorizontalAlignment(SwingConstants.RIGHT);

            JPanel celdaQuitar = transparente(new GridBagLayout());
            Boton quitar = null;
            if ("SERVIDO".equals(estado)) {
                JLabel servido = new JLabel(new Icono(Icono.Tipo.CHECK, 17, Tema.EXITO_TEXTO));
                servido.setToolTipText("Plato servido");
                celdaQuitar.add(servido);
            } else {
                quitar = new Boton("", new Icono(Icono.Tipo.BASURA, 17, Tema.PELIGRO_TEXTO), Boton.Variante.ICONO_PELIGRO);
                quitar.setBorder(BorderFactory.createEmptyBorder(7, 7, 7, 7));
                quitar.setRadio(8);
                quitar.setToolTipText("EN_COCINA".equals(estado) ? "Cancelar plato (se retira de cocina)" : "Quitar plato");
                quitar.addActionListener((ActionEvent evento) -> {
                    // El controlador decide si se puede quitar y vuelve a dibujar la orden
                    int posicion = listaPedidos.getComponentZOrder(this);
                    if (quitarPedidoListener != null) {
                        quitarPedidoListener.actionPerformed(
                                new ActionEvent(Ventana.this, ActionEvent.ACTION_PERFORMED, String.valueOf(posicion)));
                    }
                });
                celdaQuitar.add(quitar);
            }

            JPanel fila = filaColumnas(info, etiquetaPrecio, celdaQuitar, ANCHO_PRECIO, ANCHO_ACCION);
            GridBagConstraints c = new GridBagConstraints();
            c.fill = GridBagConstraints.HORIZONTAL;
            c.weightx = 1;
            add(fila, c);

            MouseAdapter resaltar = new MouseAdapter() {
                @Override
                public void mouseEntered(MouseEvent e) {
                    hover = true;
                    repaint();
                }

                @Override
                public void mouseExited(MouseEvent e) {
                    java.awt.Point p = javax.swing.SwingUtilities.convertPoint(e.getComponent(), e.getPoint(), FilaMesero.this);
                    hover = contains(p);
                    repaint();
                }
            };
            addMouseListener(resaltar);
            if (quitar != null) {
                quitar.addMouseListener(resaltar);
            }
        }

        void numerar(int numero) {
            detalle.setText("Plato #" + numero + "  \u2022  " + textoDetalle);
        }

        @Override
        protected void paintComponent(Graphics g) {
            if (hover) {
                g.setColor(new Color(0x151E2E));
                g.fillRect(0, 0, getWidth(), getHeight() - 1);
            }
            super.paintComponent(g);
        }

        @Override
        public Dimension getMaximumSize() {
            return new Dimension(Integer.MAX_VALUE, getPreferredSize().height);
        }
    }

    //---------------------------------PARA CONTROLADOR----------------------------------

    public void cargarMeseros(String[] nombres) { //Poner las opciones de meseros
        meseroBtn.removeAllItems();
        for (String nombre : nombres) {
            meseroBtn.addItem(nombre);
        }
    }

    public void cargarMesas(int cantidad) { //Poner las opciones de mesas
        mesaBtn.removeAllItems();
        String[] opciones = new String[cantidad];
        for (int i = 1; i <= cantidad; i++) {
            mesaBtn.addItem(String.valueOf(i));
            opciones[i - 1] = "Mesa " + i;
        }
        reconstruirChipsMesas(opciones);
    }

    public void cargarMesas(String[] opcionesMesas) {
        int indiceActual = mesaBtn.getSelectedIndex();
        mesaBtn.removeAllItems();
        for (String opcion : opcionesMesas) {
            mesaBtn.addItem(opcion);
        }
        if (indiceActual >= 0 && indiceActual < opcionesMesas.length) {
            mesaBtn.setSelectedIndex(indiceActual);
        }
        reconstruirChipsMesas(opcionesMesas);
    }

    public int obtenerIndiceMesaSeleccionada() {
        return mesaBtn.getSelectedIndex();
    }

    public void seleccionarIndiceMesa(int indice) {
        if (indice >= 0 && indice < mesaBtn.getItemCount()) {
            mesaBtn.setSelectedIndex(indice);
        }
    }

    public void cargarPlatos(String[] nombres) { //Poner las opciones de platos
        selectorPlato.removeAllItems();
        for (String nombre : nombres) {
            selectorPlato.addItem(nombre);
        }
    }

    // Saber cual selecciono
    public String obtenerMeseroSeleccionado() {
        return (String) meseroBtn.getSelectedItem();
    }

    public String obtenerMesaSeleccionada() {
        return (String) mesaBtn.getSelectedItem();
    }

    public String obtenerPlatoSeleccionado() {
        return (String) selectorPlato.getSelectedItem();
    }

    public void actualizarTotal(String valor) {
        totalLabel.setText(Tema.formatearPrecio(valor));
    }

    public void agregarPedidoMesero(String plato, String precio) {
        agregarPedidoMesero(plato, precio, "PENDIENTE", "Pendiente de enviar a cocina");
    }

    /**
     * @param estado  "PENDIENTE", "EN_COCINA" o "SERVIDO"
     * @param detalle texto secundario de la fila (por ejemplo, la hora de envio)
     */
    public void agregarPedidoMesero(String plato, String precio, String estado, String detalle) {
        listaPedidos.add(new FilaMesero(plato, precio, estado, detalle));
        actualizarVistaOrden();
    }

    /** Cantidad de platos de la mesa en cada estado (se muestra junto al titulo). */
    public void actualizarResumenMesa(int pendientes, int enCocina, int servidos) {
        if (pendientes + enCocina + servidos == 0) {
            resumenMesa.setText("");
            return;
        }
        resumenMesa.setText("<html><span style='color:#818CF8'>\u25CF</span> Pendientes <b style='color:#E5E7EB'>"
                + pendientes + "</b> &nbsp;&nbsp;<span style='color:#F59E0B'>\u25CF</span> En cocina <b style='color:#E5E7EB'>"
                + enCocina + "</b> &nbsp;&nbsp;<span style='color:#34D399'>\u25CF</span> Servidos <b style='color:#E5E7EB'>"
                + servidos + "</b></html>");
    }

    /**
     * Habilita o bloquea los botones segun el estado de la mesa.
     * @param motivoFactura explicacion que aparece al pasar el mouse por "Generar Factura"
     */
    public void actualizarAcciones(boolean puedeEnviar, boolean puedeFacturar, String motivoFactura) {
        enviarCocina.setEnabled(puedeEnviar);
        descartarPendientes.setEnabled(puedeEnviar);
        generarFactura.setEnabled(puedeFacturar);
        generarFactura.setToolTipText(motivoFactura);
        enviarCocina.setToolTipText(puedeEnviar ? "Env\u00eda los platos pendientes a la cola de cocina"
                : "No hay platos pendientes por enviar");
    }

    public void limpiarPedidosMesero() { //Borra todos los platos de la pantalla
        listaPedidos.removeAll();
        actualizarVistaOrden();
    }

    public void agregarPedidoCocina(String plato, String mesa) {
        agregarPedidoCocina(plato, mesa, LocalTime.now().format(FORMATO_HORA), "");
    }

    public void agregarPedidoCocina(String plato, String mesa, String hora, String mesero) {
        FilaCocina fila = new FilaCocina(plato, mesa, hora, mesero);
        filasCocina.add(fila);
        listaPedidosCocina.add(fila);
        actualizarResumenCocina();
        listaPedidosCocina.revalidate();
        listaPedidosCocina.repaint();
    }

    public void limpiarPedidosCocina() {
        listaPedidosCocina.removeAll();
        filasCocina.clear();
        actualizarResumenCocina();
        listaPedidosCocina.revalidate();
        listaPedidosCocina.repaint();
    }

    // ---- Panel de estructuras (Cola y Pila) ----

    /**
     * Muestra el estado de la cola de cocina.
     * @param platos   platos en orden logico (del frente al fin)
     * @param mesas    mesa de cada plato, en el mismo orden
     * @param arreglo  texto corto por cada posicion del arreglo interno (null = vacia)
     * @param detallesArreglo texto completo de cada posicion (para el tooltip)
     * @param frente   indice del frente en el arreglo
     * @param fin      indice donde se insertara el proximo elemento
     */
    public void mostrarCola(String[] platos, String[] mesas, String[] arreglo, String[] detallesArreglo,
                            int frente, int fin) {
        datosCola.setText(textoDatos(platos.length, arreglo.length));
        arregloCola.setCeldas(arreglo, detallesArreglo);
        arregloCola.setPunteroArriba(frente, "frente", Tema.ACENTO);
        arregloCola.setPunteroAbajo(fin, "fin", Tema.EXITO_TEXTO);

        listaCola.removeAll();
        if (platos.length == 0) {
            listaCola.add(mensajeListaVacia("La cola está vacía."));
        }
        for (int i = 0; i < platos.length; i++) {
            String marca = (i == 0) ? "FRENTE" : "Pos " + (i + 1);
            listaCola.add(elementoEstructura(marca, i == 0, Tema.ACENTO, platos[i], null,
                    "Mesa " + mesas[i] + "  →", Tema.TEXTO_SECUNDARIO));
        }
        listaCola.revalidate();
        listaCola.repaint();
    }

    /**
     * Muestra el estado de la pila de facturas.
     * @param titulos  texto principal de cada factura, desde el tope hacia abajo
     * @param detalles linea secundaria de cada factura (mesero, platos, hora)
     * @param totales  total ya formateado o como numero
     * @param arreglo  texto corto por cada posicion del arreglo interno (null = vacia)
     * @param detallesArreglo texto completo de cada posicion (para el tooltip)
     * @param tope     indice del tope en el arreglo (-1 si esta vacia)
     */
    public void mostrarPila(String[] titulos, String[] detalles, String[] totales, String[] arreglo,
                            String[] detallesArreglo, int tope) {
        datosPila.setText(textoDatos(titulos.length, arreglo.length));
        arregloPila.setCeldas(arreglo, detallesArreglo);
        arregloPila.setPunteroArriba(tope, "tope", Tema.ACENTO);
        arregloPila.setPunteroAbajo(-1, "", Tema.ACENTO);

        listaPila.removeAll();
        if (titulos.length == 0) {
            listaPila.add(mensajeListaVacia("La pila está vacía: no hay facturas para revertir."));
        }
        for (int i = 0; i < titulos.length; i++) {
            String marca = (i == 0) ? "TOPE" : String.valueOf(titulos.length - 1 - i);
            listaPila.add(elementoEstructura(marca, i == 0, Tema.ACENTO, titulos[i], detalles[i],
                    Tema.formatearPrecio(totales[i]), Tema.EXITO_TEXTO));
        }
        listaPila.revalidate();
        listaPila.repaint();
    }

    /**
     * Cada fila: {codigo, mesa, mesero, platos, hora, total, estado}.
     * Estado "Revertida" (se muestra como Anulada) o "Emitida". La fila 0 es la mas reciente.
     */
    public void mostrarHistorial(String[][] filas) {
        listaHistorial.removeAll();
        if (filas.length == 0) {
            listaHistorial.add(mensajeListaVacia("A\u00fan no se han emitido facturas."));
        }
        int emitidas = 0;
        double totalVendido = 0;
        for (int i = 0; i < filas.length; i++) {
            String[] f = filas[i];
            boolean revertida = "Revertida".equalsIgnoreCase(f[6]);
            String[] valores = {f[0], f[1], f[2], f[3], f[4], Tema.formatearPrecio(f[5]), f[6], ""};
            listaHistorial.add(filaHistorial(valores, false, revertida, i));
            if (!revertida) {
                emitidas++;
                try {
                    totalVendido += Double.parseDouble(f[5].replace(',', '.'));
                } catch (NumberFormatException ignorada) {
                    // Si el total no es numerico no se suma al resumen
                }
            }
        }
        resumenHistorial.setText("<html>" + emitidas + " vigente" + (emitidas == 1 ? "" : "s")
                + " &nbsp;\u2022&nbsp; Total vendido: <b style='color:#34D399'>"
                + Tema.formatearPrecio(totalVendido) + "</b></html>");
        listaHistorial.revalidate();
        listaHistorial.repaint();
    }

    /** Abre la vista previa de una factura (con botones para imprimir o abrir en el navegador). */
    public void mostrarFactura(String titulo, String html, String rutaArchivo, boolean guardadaEnBD, boolean anulada) {
        new DialogoFactura(this, titulo, html, rutaArchivo, guardadaEnBD, anulada).setVisible(true);
    }

    /** Formato de dinero de la interfaz: $ 32.000 */
    public String formatearPrecio(double valor) {
        return Tema.formatearPrecio(valor);
    }

    /** Muestra el subtotal, el impuesto y el total de la mesa seleccionada. */
    public void actualizarTotales(double subtotal, double impuesto, double total, String etiquetaImpuesto) {
        totalLabel.setText(Tema.formatearPrecio(total));
        detalleTotales.setText("<html><div style='text-align:right'>Subtotal <b style='color:#E5E7EB'>"
                + Tema.formatearPrecio(subtotal) + "</b><br>" + etiquetaImpuesto + " <b style='color:#E5E7EB'>"
                + Tema.formatearPrecio(impuesto) + "</b></div></html>");
    }

    /** Muestra cuantas facturas hay en la pila en el boton "Revertir Factura". */
    public void actualizarContadorFacturas(int cantidad) {
        revertirFactura.setText("Revertir Factura (" + cantidad + ")");
        revertirFactura.setEnabled(cantidad > 0);
    }

    //Para que se definan funciones al presionar el boton:
    //(O seleccionar de un desplegable)

    public void alGenerarFactura(ActionListener listener) {
        generarFactura.addActionListener(listener);
    }

    public void alRevertirFactura(ActionListener listener) {
        revertirFactura.addActionListener(listener);
    }

    public void alEnviarACocina(ActionListener listener) {
        enviarCocina.addActionListener(listener);
    }

    public void alDescartarPendientes(ActionListener listener) {
        descartarPendientes.addActionListener(listener);
    }

    //añade el plato a la cuenta
    public void alAgregarPlato(ActionListener listener) { //este es el boton "+"
        agregarPlato.addActionListener(listener);
    }

    public void alSeleccionarPlato(ActionListener listener) {
        selectorPlato.addActionListener(listener);
    }

    public void alSeleccionarMesero(ActionListener listener) {
        meseroBtn.addActionListener(listener);
    }

    public void alSeleccionarMesa(ActionListener listener) {
        mesaBtn.addActionListener(listener);
    }

    public void alQuitarPedido(ActionListener listener) {
        quitarPedidoListener = listener;
    }

    public void alVerFactura(ActionListener listener) {
        verFacturaListener = listener;
    }

    public void alCompletarPedido(ActionListener listener) {
        pedidoCompletadoListener = listener;
    }
}
