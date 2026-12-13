package controlador;

import vista.Ventana;
import modelo.entidades.Factura;
import modelo.entidades.Pedido;
import modelo.entidades.Plato;
import modelo.estructuras.Cola;
import modelo.estructuras.Pila;
import bd.ProductosBD;
import bd.UsuariosBD;
import java.util.ArrayList;
import java.text.Collator;
import java.util.Locale;

public class RestauranteControlador {

    private Ventana ventanaPrincipal;
    private PanelMeseroControlador meseroControlador;
    private PanelCocinaControlador cocinaControlador;

    private Cola<Pedido> colaCocina;
    private Pila<Factura> historialFacturas;

    public RestauranteControlador(Ventana ventanaPrincipal,
            boolean mostrarMesero, boolean mostrarCocina) {
        this.ventanaPrincipal = ventanaPrincipal;
        this.colaCocina = new Cola<>();
        this.historialFacturas = new Pila<>();

        inicializarDatosBase(mostrarMesero, mostrarCocina);
    }

    private void inicializarDatosBase(boolean mostrarMesero, boolean mostrarCocina) {
        int cantidadMesas = 5;
        if (mostrarMesero) {
            ArrayList<String> meseros = new UsuariosBD().obtenerMeseros();
            ventanaPrincipal.cargarMeseros(meseros.toArray(new String[0]));
            ventanaPrincipal.cargarMesas(cantidadMesas);

            ArrayList<Plato> productos = new ProductosBD().cargarProductos();
            Collator ordenAlfabetico = Collator.getInstance(new Locale("es", "CO"));
            productos.sort((a, b) ->
                    ordenAlfabetico.compare(a.getNombre(), b.getNombre()));

            String[] nombresPlatos = new String[productos.size()];
            for (int i = 0; i < productos.size(); i++) {
                nombresPlatos[i] = productos.get(i).getNombre();
            }
            ventanaPrincipal.cargarPlatos(nombresPlatos);

            this.meseroControlador = new PanelMeseroControlador(
                this.ventanaPrincipal,
                productos,
                colaCocina,
                historialFacturas,
                cantidadMesas
            );
        }

        if (mostrarCocina) {
            this.cocinaControlador = new PanelCocinaControlador(
                this.ventanaPrincipal,
                colaCocina,
                () -> {
                    if (meseroControlador != null) {
                        meseroControlador.refrescarDesplegableMesas();
                        meseroControlador.refrescarVistaMesa();
                        meseroControlador.refrescarPanelEstructuras();
                    }
                }
            );
        }
    }
}