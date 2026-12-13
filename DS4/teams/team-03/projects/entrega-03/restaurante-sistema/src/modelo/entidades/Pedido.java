package modelo.entidades;

import java.time.LocalDateTime;

public class Pedido{

    /** Ciclo de vida de un plato dentro de la orden de una mesa. */
    public enum Estado {
        PENDIENTE,   // agregado por el mesero, aun no enviado
        EN_COCINA,   // enviado: esta en la cola de cocina
        SERVIDO      // la cocina lo marco como completado
    }

    private int numeroMesa;
    private Plato plato;
    private Estado estado;
    private String mesero;
    private LocalDateTime horaEnvio;   // momento en que entro a la cola de cocina

    public Pedido(){
        this.numeroMesa=0;
        this.plato=null;
        this.estado=Estado.PENDIENTE;
        this.mesero="";
        this.horaEnvio=null;
    }

    public void setNumeroMesa(int NumeroMesa){
        numeroMesa=NumeroMesa;
    }

    public void setPlato(Plato inPlato){
        plato=inPlato;
    }

    public int getNumeroMesa(){
        return numeroMesa;
    }

    public Plato getPlato(){
        return plato;
    }

    public Estado getEstado(){
        return estado;
    }

    public void setEstado(Estado Estado){
        estado=Estado;
    }

    public String getMesero(){
        return mesero;
    }

    public void setMesero(String Mesero){
        mesero=Mesero;
    }

    public LocalDateTime getHoraEnvio(){
        return horaEnvio;
    }

    public void setHoraEnvio(LocalDateTime HoraEnvio){
        horaEnvio=HoraEnvio;
    }
}
