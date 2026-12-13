package controlador;

import vista.Ventana;
import modelo.entidades.DatosNegocio;
import modelo.entidades.Factura;
import modelo.entidades.Pedido;
import modelo.entidades.Pedido.Estado;
import modelo.entidades.Plato;
import modelo.estructuras.Cola;
import modelo.estructuras.Pila;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import javax.swing.JOptionPane;

/**
 * Flujo del mesero:
 *  1. Agrega platos a la mesa (quedan PENDIENTES).
 *  2. "Enviar a cocina": los pendientes pasan a EN_COCINA y entran a la Cola (FIFO).
 *     Se puede repetir cuantas veces se quiera (varias rondas por mesa).
 *  3. La cocina los marca como completados: pasan a SERVIDO.
 *  4. "Generar factura": solo si todos los platos de la mesa estan servidos.
 *     La factura entra a la Pila (LIFO) y la mesa queda libre.
 */
public class PanelMeseroControlador {

    private Ventana vista;
    private ArrayList<Plato> listaPlatosDisponibles;
    private Map<Integer, ArrayList<Pedido>> ordenesPorMesa;
    private Cola<Pedido> colaCocina;
    private Pila<Factura> historialFacturas;
    private int cantidadMesas;
    private boolean actualizandoVistaMesas;
    private ArrayList<Factura> registroFacturas; // historial completo (incluye revertidas)
    private FacturaControlador facturaControlador;

    private static final DateTimeFormatter FORMATO_HORA =
            DateTimeFormatter.ofPattern("hh:mm:ss a", new Locale("es", "CO"));
    private static final DateTimeFormatter FORMATO_HORA_CORTA =
            DateTimeFormatter.ofPattern("hh:mm a", new Locale("es", "CO"));

    public PanelMeseroControlador(
            Ventana vista,
            ArrayList<Plato> listaPlatosDisponibles,
            Cola<Pedido> colaCocina,
            Pila<Factura> historialFacturas,
            int cantidadMesas) {
        this.vista = vista;
        this.listaPlatosDisponibles = listaPlatosDisponibles;
        this.ordenesPorMesa = new HashMap<>();
        this.colaCocina = colaCocina;
        this.historialFacturas = historialFacturas;
        this.cantidadMesas = cantidadMesas;
        this.actualizandoVistaMesas = false;
        this.registroFacturas = new ArrayList<>();
        this.facturaControlador = new FacturaControlador();

        for (int i = 1; i <= cantidadMesas; i++) {
            ordenesPorMesa.put(i, new ArrayList<>());
        }

        inicializarEventos();
        refrescarDesplegableMesas();
        refrescarVistaMesa();
        refrescarPanelEstructuras();
    }

    private void inicializarEventos() {
        // Boton "+": agrega el plato seleccionado como PENDIENTE
        vista.alAgregarPlato(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                agregarPlato();
            }
        });

        // Icono de papelera de cada fila
        vista.alQuitarPedido(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                int posicion = Integer.parseInt(e.getActionCommand());
                quitarPlato(posicion);
            }
        });

        // Cambio de mesa en el desplegable o en los botones de mesa
        vista.alSeleccionarMesa(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                if (!actualizandoVistaMesas) {
                    refrescarVistaMesa();
                }
            }
        });

        vista.alEnviarACocina(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                enviarACocina();
            }
        });

        vista.alDescartarPendientes(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                descartarPendientes();
            }
        });

        vista.alGenerarFactura(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                generarFactura();
            }
        });

        vista.alRevertirFactura(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                revertirFactura();
            }
        });

        // Boton "Ver" del historial: el comando es la posicion (0 = la mas reciente)
        vista.alVerFactura(new ActionListener() {
            @Override
            public void actionPerformed(ActionEvent e) {
                int posicion = Integer.parseInt(e.getActionCommand());
                int indice = registroFacturas.size() - 1 - posicion;
                if (indice >= 0 && indice < registroFacturas.size()) {
                    mostrarFactura(registroFacturas.get(indice));
                }
            }
        });
    }

    // ================================ CONSULTAS ================================

    private int obtenerNumeroMesaActual() {
        int indice = vista.obtenerIndiceMesaSeleccionada();
        return (indice >= 0) ? indice + 1 : 1;
    }

    private ArrayList<Pedido> obtenerOrdenMesaActual() {
        return ordenesPorMesa.get(obtenerNumeroMesaActual());
    }

    private int contarPorEstado(ArrayList<Pedido> orden, Estado estado) {
        int contador = 0;
        for (Pedido p : orden) {
            if (p.getEstado() == estado) {
                contador++;
            }
        }
        return contador;
    }

    private Plato buscarPlatoPorNombre(String nombrePlato) {
        for (Plato plato : listaPlatosDisponibles) {
            if (plato.getNombre().equalsIgnoreCase(nombrePlato)) {
                return plato;
            }
        }
        return null;
    }

    // ================================ ACCIONES =================================

    private void agregarPlato() {
        String nombreSeleccionado = vista.obtenerPlatoSeleccionado();
        if (nombreSeleccionado == null || nombreSeleccionado.equals("Escoja el plato")) {
            return;
        }

        Plato platoObj = buscarPlatoPorNombre(nombreSeleccionado);
        if (platoObj != null) {
            Pedido nuevo = new Pedido();
            nuevo.setNumeroMesa(obtenerNumeroMesaActual());
            nuevo.setPlato(platoObj);
            nuevo.setMesero(vista.obtenerMeseroSeleccionado());
            nuevo.setEstado(Estado.PENDIENTE);
            obtenerOrdenMesaActual().add(nuevo);

            refrescarVistaMesa();
            refrescarDesplegableMesas();
        }
    }

    /** Pasa todos los platos PENDIENTES de la mesa a la cola de cocina. */
    private void enviarACocina() {
        ArrayList<Pedido> orden = obtenerOrdenMesaActual();
        int enviados = 0;
        LocalDateTime ahora = LocalDateTime.now();

        for (Pedido pedido : orden) {
            if (pedido.getEstado() == Estado.PENDIENTE) {
                pedido.setEstado(Estado.EN_COCINA);
                pedido.setHoraEnvio(ahora);
                pedido.setMesero(vista.obtenerMeseroSeleccionado());
                colaCocina.encolar(pedido);
                vista.agregarPedidoCocina(
                        pedido.getPlato().getNombre(),
                        String.valueOf(pedido.getNumeroMesa()),
                        ahora.format(FORMATO_HORA),
                        pedido.getMesero());
                enviados++;
            }
        }

        if (enviados == 0) {
            JOptionPane.showMessageDialog(vista, "No hay platos pendientes por enviar en esta mesa.");
            return;
        }
        refrescarVistaMesa();
        refrescarDesplegableMesas();
        refrescarPanelEstructuras();
    }

    /**
     * Quita un plato de la orden.
     * PENDIENTE: se elimina directamente.
     * EN_COCINA: pide confirmacion y lo retira tambien de la cola de cocina.
     * SERVIDO: no se puede quitar.
     */
    private void quitarPlato(int posicion) {
        ArrayList<Pedido> orden = obtenerOrdenMesaActual();
        if (posicion < 0 || posicion >= orden.size()) {
            return;
        }
        Pedido pedido = orden.get(posicion);

        if (pedido.getEstado() == Estado.SERVIDO) {
            JOptionPane.showMessageDialog(vista, "Este plato ya fue servido y no se puede quitar de la orden.");
            return;
        }

        if (pedido.getEstado() == Estado.EN_COCINA) {
            int respuesta = JOptionPane.showConfirmDialog(vista,
                    "\"" + pedido.getPlato().getNombre() + "\" ya está en cocina.\n"
                            + "¿Desea cancelarlo y retirarlo de la cola de cocina?",
                    "Cancelar plato en cocina", JOptionPane.YES_NO_OPTION, JOptionPane.WARNING_MESSAGE);
            if (respuesta != JOptionPane.YES_OPTION) {
                return;
            }
            retirarDeCola(pedido);
            redibujarCocina();
        }

        orden.remove(posicion);
        refrescarVistaMesa();
        refrescarDesplegableMesas();
        refrescarPanelEstructuras();
    }

    /** Elimina solo los platos que aun no se han enviado a cocina. */
    private void descartarPendientes() {
        ArrayList<Pedido> orden = obtenerOrdenMesaActual();
        int pendientes = contarPorEstado(orden, Estado.PENDIENTE);
        if (pendientes == 0) {
            JOptionPane.showMessageDialog(vista, "No hay platos pendientes para descartar.");
            return;
        }
        orden.removeIf(p -> p.getEstado() == Estado.PENDIENTE);
        refrescarVistaMesa();
        refrescarDesplegableMesas();
    }

    /** Solo se factura cuando todos los platos de la mesa estan SERVIDOS. */
    private void generarFactura() {
        ArrayList<Pedido> orden = obtenerOrdenMesaActual();
        if (orden.isEmpty()) {
            JOptionPane.showMessageDialog(vista, "La mesa no tiene platos para facturar.");
            return;
        }
        int pendientes = contarPorEstado(orden, Estado.PENDIENTE);
        int enCocina = contarPorEstado(orden, Estado.EN_COCINA);
        if (pendientes > 0 || enCocina > 0) {
            JOptionPane.showMessageDialog(vista,
                    "No se puede facturar todavía:\n"
                            + (pendientes > 0 ? "• " + pendientes + " plato(s) sin enviar a cocina.\n" : "")
                            + (enCocina > 0 ? "• " + enCocina + " plato(s) aún en preparación.\n" : ""));
            return;
        }

        Factura nuevaFactura = new Factura();
        nuevaFactura.setNumeroMesa(obtenerNumeroMesaActual());
        nuevaFactura.setOrden(new ArrayList<>(orden));
        nuevaFactura.setMesero(vista.obtenerMeseroSeleccionado());

        // Calcula totales con impuesto, guarda en la BD y escribe el archivo HTML
        facturaControlador.emitir(nuevaFactura);

        historialFacturas.push(nuevaFactura);
        registroFacturas.add(nuevaFactura);

        orden.clear();   // la mesa queda libre
        refrescarVistaMesa();
        refrescarDesplegableMesas();
        refrescarPanelEstructuras();

        mostrarFactura(nuevaFactura);
    }

    private void mostrarFactura(Factura factura) {
        String titulo = (factura.isRevertida() ? "Factura anulada " : "Factura ") + factura.getCodigo()
                + "  \u2022  Mesa " + factura.getNumeroMesa();
        vista.mostrarFactura(titulo, facturaControlador.generarHTML(factura),
                factura.getRutaArchivo(), factura.estaGuardadaEnBD(), factura.isRevertida());
    }

    /** Saca la ultima factura de la pila y devuelve sus platos (servidos) a la mesa. */
    private void revertirFactura() {
        if (historialFacturas.estaVacia()) {
            JOptionPane.showMessageDialog(vista, "No hay facturas recientes para revertir.");
            return;
        }

        Factura ultimaFactura = historialFacturas.pop();
        facturaControlador.anular(ultimaFactura);   // ANULADA en la BD y en el archivo

        int mesaRevertida = ultimaFactura.getNumeroMesa();
        ArrayList<Pedido> ordenMesa = ordenesPorMesa.get(mesaRevertida);
        if (ultimaFactura.getOrden() != null) {
            // Los platos facturados vuelven al inicio de la orden de la mesa
            ordenMesa.addAll(0, ultimaFactura.getOrden());
        }

        actualizandoVistaMesas = true;
        try {
            vista.seleccionarIndiceMesa(mesaRevertida - 1);
        } finally {
            actualizandoVistaMesas = false;
        }

        refrescarVistaMesa();
        refrescarDesplegableMesas();
        refrescarPanelEstructuras();

        JOptionPane.showMessageDialog(
            vista,
            "Factura " + ultimaFactura.getCodigo() + " de la Mesa " + mesaRevertida
                + " (" + vista.formatearPrecio(ultimaFactura.getTotalPagado()) + ") anulada.\n"
                + "Sus platos volvieron a la mesa: puede agregar m\u00e1s o volver a facturar."
        );
    }

    // ========================== OPERACIONES SOBRE LA COLA ==========================

    /** Retira un pedido especifico de la cola conservando el orden de los demas. */
    private void retirarDeCola(Pedido objetivo) {
        Cola<Pedido> colaAuxiliar = new Cola<>();
        boolean retirado = false;
        while (!colaCocina.estaVacia()) {
            Pedido actual = colaCocina.desencolar();
            if (!retirado && actual == objetivo) {
                retirado = true;
            } else {
                colaAuxiliar.encolar(actual);
            }
        }
        while (!colaAuxiliar.estaVacia()) {
            colaCocina.encolar(colaAuxiliar.desencolar());
        }
    }

    /** Vuelve a dibujar el panel de cocina a partir de la cola (sin modificarla). */
    private void redibujarCocina() {
        vista.limpiarPedidosCocina();
        for (int i = 0; i < colaCocina.getTamagno(); i++) {
            Pedido p = colaCocina.obtenerEnPosicion(i);
            vista.agregarPedidoCocina(
                    p.getPlato().getNombre(),
                    String.valueOf(p.getNumeroMesa()),
                    p.getHoraEnvio() == null ? "" : p.getHoraEnvio().format(FORMATO_HORA),
                    p.getMesero());
        }
    }

    // ============================ ACTUALIZAR LA VISTA ============================

    /** Dibuja la orden de la mesa seleccionada, su total y que botones se pueden usar. */
    public void refrescarVistaMesa() {
        ArrayList<Pedido> orden = obtenerOrdenMesaActual();
        vista.limpiarPedidosMesero();

        double subtotal = 0.0;
        for (Pedido pedido : orden) {
            String detalle;
            switch (pedido.getEstado()) {
                case EN_COCINA:
                    detalle = "Enviado a cocina a las " + pedido.getHoraEnvio().format(FORMATO_HORA_CORTA);
                    break;
                case SERVIDO:
                    detalle = "Servido";
                    break;
                default:
                    detalle = "Pendiente de enviar a cocina";
                    break;
            }
            vista.agregarPedidoMesero(pedido.getPlato().getNombre(),
                    String.format("%.2f", pedido.getPlato().getPrecio()),
                    pedido.getEstado().name(), detalle);
            subtotal += pedido.getPlato().getPrecio();
        }
        // Mismo calculo que la factura (ver Factura.calcularTotales)
        Factura estimada = new Factura();
        estimada.setOrden(orden);
        estimada.calcularTotales();
        vista.actualizarTotales(estimada.getSubtotal(), estimada.getImpuesto(), estimada.getTotalPagado(),
                DatosNegocio.etiquetaImpuesto());

        int pendientes = contarPorEstado(orden, Estado.PENDIENTE);
        int enCocina = contarPorEstado(orden, Estado.EN_COCINA);
        int servidos = contarPorEstado(orden, Estado.SERVIDO);
        vista.actualizarResumenMesa(pendientes, enCocina, servidos);

        boolean puedeFacturar = !orden.isEmpty() && pendientes == 0 && enCocina == 0;
        String motivo;
        if (orden.isEmpty()) {
            motivo = "La mesa no tiene platos.";
        } else if (pendientes > 0) {
            motivo = "Hay platos sin enviar a cocina.";
        } else if (enCocina > 0) {
            motivo = "Hay platos aún en preparación.";
        } else {
            motivo = "Todos los platos fueron servidos.";
        }
        vista.actualizarAcciones(pendientes > 0, puedeFacturar, motivo);
    }

    public void refrescarDesplegableMesas() {
        String[] opciones = new String[cantidadMesas];

        for (int i = 1; i <= cantidadMesas; i++) {
            ArrayList<Pedido> orden = ordenesPorMesa.get(i);
            int totalPlatos = orden.size();

            if (totalPlatos == 0) {
                opciones[i - 1] = "Mesa " + i + " (Libre)";
            } else if (contarPorEstado(orden, Estado.SERVIDO) == totalPlatos) {
                opciones[i - 1] = "Mesa " + i + " (Lista para facturar - " + totalPlatos
                        + (totalPlatos == 1 ? " plato)" : " platos)");
            } else {
                opciones[i - 1] = "Mesa " + i + " (Ocupada - " + totalPlatos
                        + (totalPlatos == 1 ? " plato)" : " platos)");
            }
        }

        actualizandoVistaMesas = true;
        try {
            vista.cargarMesas(opciones);
        } finally {
            actualizandoVistaMesas = false;
        }
    }

    /**
     * Envia a la vista el estado actual de la cola de cocina, la pila de facturas
     * y el historial. Solo lee las estructuras: no encola, desencola ni hace pop.
     */
    public void refrescarPanelEstructuras() {
        // ---- Cola (orden logico del frente al fin) ----
        int tamCola = colaCocina.getTamagno();
        String[] platosCola = new String[tamCola];
        String[] mesasCola = new String[tamCola];
        for (int i = 0; i < tamCola; i++) {
            Pedido p = colaCocina.obtenerEnPosicion(i);
            platosCola[i] = p.getPlato().getNombre();
            mesasCola[i] = String.valueOf(p.getNumeroMesa());
        }
        // Arreglo interno tal como esta en memoria
        int capCola = colaCocina.getCapacidad();
        String[] celdasCola = new String[capCola];
        String[] detallesCola = new String[capCola];
        for (int i = 0; i < capCola; i++) {
            Pedido p = colaCocina.getDato(i);
            if (p != null) {
                celdasCola[i] = "M" + p.getNumeroMesa();
                detallesCola[i] = p.getPlato().getNombre() + " (Mesa " + p.getNumeroMesa() + ")";
            }
        }
        vista.mostrarCola(platosCola, mesasCola, celdasCola, detallesCola,
                colaCocina.getIndiceFrente(), colaCocina.getIndiceFin());

        // ---- Pila (desde el tope hacia abajo) ----
        int tamPila = historialFacturas.getTamagno();
        String[] titulos = new String[tamPila];
        String[] detalles = new String[tamPila];
        String[] totales = new String[tamPila];
        for (int i = 0; i < tamPila; i++) {
            Factura f = historialFacturas.obtenerDesdeTope(i);
            int cantidadPlatos = (f.getOrden() == null) ? 0 : f.getOrden().size();
            titulos[i] = f.getCodigo() + "  \u2022  Mesa " + f.getNumeroMesa();
            detalles[i] = "Mesero: " + f.getMesero() + "  •  " + cantidadPlatos
                    + (cantidadPlatos == 1 ? " plato" : " platos") + "  •  " + f.getFechaHora().format(FORMATO_HORA);
            totales[i] = String.valueOf(f.getTotalPagado());
        }
        int capPila = historialFacturas.getCapacidad();
        String[] celdasPila = new String[capPila];
        String[] detallesPila = new String[capPila];
        for (int i = 0; i < capPila; i++) {
            Factura f = historialFacturas.getDato(i);
            if (f != null) {
                celdasPila[i] = "M" + f.getNumeroMesa();
                detallesPila[i] = f.getCodigo() + " (Mesa " + f.getNumeroMesa() + ") - "
                        + vista.formatearPrecio(f.getTotalPagado());
            }
        }
        vista.mostrarPila(titulos, detalles, totales, celdasPila, detallesPila,
                historialFacturas.getIndiceTope());

        // ---- Historial (mas reciente primero) ----
        String[][] filas = new String[registroFacturas.size()][];
        for (int i = 0; i < registroFacturas.size(); i++) {
            Factura f = registroFacturas.get(registroFacturas.size() - 1 - i);
            StringBuilder platos = new StringBuilder();
            if (f.getOrden() != null) {
                for (Pedido p : f.getOrden()) {
                    if (platos.length() > 0) {
                        platos.append(", ");
                    }
                    platos.append(p.getPlato().getNombre());
                }
            }
            filas[i] = new String[]{
                f.getCodigo(),
                "Mesa " + f.getNumeroMesa(),
                f.getMesero(),
                platos.toString(),
                f.getFechaHora().format(FORMATO_HORA),
                String.valueOf(f.getTotalPagado()),
                f.isRevertida() ? "Revertida" : "Emitida"
            };
        }
        vista.mostrarHistorial(filas);
        vista.actualizarContadorFacturas(tamPila);
    }
}
