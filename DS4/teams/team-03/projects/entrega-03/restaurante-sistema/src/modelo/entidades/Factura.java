package modelo.entidades;

import java.time.LocalDateTime;
import java.util.ArrayList;
public class Factura{
    private int numeroMesa;
    private double totalPagado;
    private ArrayList<Pedido> orden;
    private String mesero;
    private LocalDateTime fechaHora;
    private boolean revertida;
    private String codigo;          // FAC-000123 (o TMP-000001 si no se guardo en la BD)
    private int idBaseDatos;        // 0 si no se guardo en la BD
    private double subtotal;
    private double impuesto;
    private String rutaArchivo;
    
    public Factura(){
        this.numeroMesa=0;
        this.totalPagado=0;
        this.orden=null;
        this.mesero="";
        this.fechaHora=LocalDateTime.now();
        this.revertida=false;
        this.codigo="";
        this.idBaseDatos=0;
        this.subtotal=0;
        this.impuesto=0;
        this.rutaArchivo="";
    }
    
    public void setNumeroMesa(int NumeroMesa){
        numeroMesa=NumeroMesa;
    }
    
    public void setTotalPagado(double TotalPagado){
        totalPagado=TotalPagado;
    }
    
    public void setOrden(ArrayList<Pedido> Orden){
        orden=Orden;
    }
    
    public int getNumeroMesa(){
        return numeroMesa;
    }
    
    public double getTotalPagado(){
        return totalPagado;
    }
    
    public ArrayList<Pedido> getOrden(){
        return orden;
    }

    public void setMesero(String Mesero){
        mesero=Mesero;
    }

    public String getMesero(){
        return mesero;
    }

    public void setFechaHora(LocalDateTime FechaHora){
        fechaHora=FechaHora;
    }

    public LocalDateTime getFechaHora(){
        return fechaHora;
    }

    public void setRevertida(boolean Revertida){
        revertida=Revertida;
    }

    public boolean isRevertida(){
        return revertida;
    }

    public String getCodigo(){
        return codigo;
    }

    public void setCodigo(String Codigo){
        codigo=Codigo;
    }

    public int getIdBaseDatos(){
        return idBaseDatos;
    }

    public void setIdBaseDatos(int IdBaseDatos){
        idBaseDatos=IdBaseDatos;
    }

    public boolean estaGuardadaEnBD(){
        return idBaseDatos>0;
    }

    public double getSubtotal(){
        return subtotal;
    }

    public void setSubtotal(double Subtotal){
        subtotal=Subtotal;
    }

    public double getImpuesto(){
        return impuesto;
    }

    public void setImpuesto(double Impuesto){
        impuesto=Impuesto;
    }

    public String getRutaArchivo(){
        return rutaArchivo;
    }

    public void setRutaArchivo(String RutaArchivo){
        rutaArchivo=RutaArchivo;
    }

    /**
     * Calcula subtotal, impuesto y total a partir de los platos de la orden,
     * segun las reglas de DatosNegocio. El total queda en totalPagado.
     */
    public void calcularTotales(){
        double suma=0;
        if(orden!=null){
            for(Pedido p : orden){
                suma+=p.getPlato().getPrecio();
            }
        }
        double tasa=DatosNegocio.TASA_IMPUESTO;
        if(DatosNegocio.PRECIOS_INCLUYEN_IMPUESTO){
            totalPagado=redondear(suma);
            subtotal=redondear(suma/(1+tasa));
            impuesto=redondear(totalPagado-subtotal);
        }else{
            subtotal=redondear(suma);
            impuesto=redondear(suma*tasa);
            totalPagado=redondear(subtotal+impuesto);
        }
    }

    private static double redondear(double valor){
        return Math.round(valor*100.0)/100.0;
    }
}
