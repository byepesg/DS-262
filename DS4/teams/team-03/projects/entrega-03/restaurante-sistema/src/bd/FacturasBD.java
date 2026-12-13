package bd;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.sql.Timestamp;
import java.sql.Types;
import modelo.entidades.Factura;
import modelo.entidades.Pedido;

/** Persistencia de las facturas en Neon: tablas facturas y detalle_factura. */
public class FacturasBD {

    private static boolean tablasListas = false;

    private void crearTablasSiNoExisten(Connection conn) throws SQLException {
        if (tablasListas) {
            return;
        }
        String sqlFacturas = """
            CREATE TABLE IF NOT EXISTS facturas (
                id SERIAL PRIMARY KEY,
                numero_mesa INT NOT NULL,
                mesero VARCHAR(80),
                fecha TIMESTAMP NOT NULL,
                subtotal NUMERIC(12, 2) NOT NULL,
                impuesto NUMERIC(12, 2) NOT NULL,
                total NUMERIC(12, 2) NOT NULL,
                estado VARCHAR(20) NOT NULL DEFAULT 'EMITIDA',
                fecha_anulacion TIMESTAMP
            );
            """;
        String sqlDetalle = """
            CREATE TABLE IF NOT EXISTS detalle_factura (
                id SERIAL PRIMARY KEY,
                factura_id INT NOT NULL REFERENCES facturas(id) ON DELETE CASCADE,
                producto_id INT,
                nombre_plato VARCHAR(100) NOT NULL,
                precio NUMERIC(10, 2) NOT NULL
            );
            """;
        try (Statement stmt = conn.createStatement()) {
            stmt.execute(sqlFacturas);
            stmt.execute(sqlDetalle);
        }
        tablasListas = true;
    }

    /**
     * Guarda la factura y sus platos en una sola transaccion.
     * @return el id asignado por la BD (sirve como consecutivo), o 0 si fallo.
     */
    public int guardarFactura(Factura factura) {
        String sqlFactura = """
            INSERT INTO facturas (numero_mesa, mesero, fecha, subtotal, impuesto, total, estado)
            VALUES (?, ?, ?, ?, ?, ?, 'EMITIDA') RETURNING id
            """;
        String sqlDetalle =
            "INSERT INTO detalle_factura (factura_id, producto_id, nombre_plato, precio) VALUES (?, ?, ?, ?)";

        Connection conn = null;
        try {
            conn = ConexionBD.obtenerConexion();
            crearTablasSiNoExisten(conn);
            conn.setAutoCommit(false);

            int idFactura;
            try (PreparedStatement pstmt = conn.prepareStatement(sqlFactura)) {
                pstmt.setInt(1, factura.getNumeroMesa());
                pstmt.setString(2, factura.getMesero());
                pstmt.setTimestamp(3, Timestamp.valueOf(factura.getFechaHora()));
                pstmt.setDouble(4, factura.getSubtotal());
                pstmt.setDouble(5, factura.getImpuesto());
                pstmt.setDouble(6, factura.getTotalPagado());
                try (ResultSet rs = pstmt.executeQuery()) {
                    rs.next();
                    idFactura = rs.getInt(1);
                }
            }

            try (PreparedStatement pstmt = conn.prepareStatement(sqlDetalle)) {
                for (Pedido pedido : factura.getOrden()) {
                    pstmt.setInt(1, idFactura);
                    if (pedido.getPlato().getId() > 0) {
                        pstmt.setInt(2, pedido.getPlato().getId());
                    } else {
                        pstmt.setNull(2, Types.INTEGER);   // plato de prueba sin id en la BD
                    }
                    pstmt.setString(3, pedido.getPlato().getNombre());
                    pstmt.setDouble(4, pedido.getPlato().getPrecio());
                    pstmt.addBatch();
                }
                pstmt.executeBatch();
            }

            conn.commit();
            return idFactura;
        } catch (SQLException e) {
            System.err.println("Error al guardar la factura: " + e.getMessage());
            if (conn != null) {
                try {
                    conn.rollback();
                } catch (SQLException ignorada) {
                    // La conexion ya no esta disponible
                }
            }
            return 0;
        } finally {
            if (conn != null) {
                try {
                    conn.setAutoCommit(true);
                } catch (SQLException ignorada) {
                    // La conexion ya no esta disponible
                }
            }
        }
    }

    /** Marca la factura como ANULADA (las facturas emitidas no se borran). */
    public boolean anularFactura(int idFactura) {
        String sql = "UPDATE facturas SET estado = 'ANULADA', fecha_anulacion = NOW() WHERE id = ?";
        try {
            Connection conn = ConexionBD.obtenerConexion();
            crearTablasSiNoExisten(conn);
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setInt(1, idFactura);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            System.err.println("Error al anular la factura: " + e.getMessage());
            return false;
        }
    }
}
