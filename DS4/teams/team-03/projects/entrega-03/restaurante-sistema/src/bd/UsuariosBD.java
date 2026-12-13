package bd;

import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;

import modelo.estructuras.AVL;

public class UsuariosBD {

    public AVL<Usuario> cargarUsuariosEnAVL() {
        AVL<Usuario> usuarios = new AVL<>();
        ArrayList<Rol> rolesDisponibles = obtenerRoles();

        String sql = "SELECT id, username, password_hash, rol_id FROM usuarios";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql);
                ResultSet rs = pstmt.executeQuery()) {

                while (rs.next()) {
                    int rolId = rs.getInt("rol_id");
                    Rol rolAsignado = null;

                    if (!rs.wasNull()) {
                        for (Rol r : rolesDisponibles) {
                            if (r.getId() == rolId) {
                                rolAsignado = r;
                                break;
                            }
                        }
                    }

                    Usuario usuario = new Usuario(
                        rs.getInt("id"),
                        rs.getString("username"),
                        rs.getString("password_hash"),
                        rolAsignado
                    );
                    usuarios.insertar(usuario);
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudieron cargar los usuarios.", e);
        }

        return usuarios;
    }

    public boolean guardarUsuario(Usuario usuario) {
        String sql = "INSERT INTO usuarios (id, username, password_hash, rol_id) VALUES (?, ?, ?, ?)";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setInt(1, usuario.getId());
                pstmt.setString(2, usuario.getUsername());
                pstmt.setString(3, usuario.getPasswordHash());
                pstmt.setInt(4, usuario.getRol().getId());

                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo guardar el usuario.", e);
        }
    }

    public boolean existeUsuario(int usuarioId) {
        return existeRegistro("usuarios", usuarioId);
    }

    public boolean existeRol(int rolId) {
        return existeRegistro("roles", rolId);
    }

    public boolean existePermiso(int permisoId) {
        return existeRegistro("permisos", permisoId);
    }

    private boolean existeRegistro(String tabla, int id) {
        String sql = "SELECT 1 FROM " + tabla + " WHERE id = ?";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setInt(1, id);
                try (ResultSet rs = pstmt.executeQuery()) {
                    return rs.next();
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo verificar el registro.", e);
        }
    }

    public boolean actualizarNombreUsuario(int usuarioId, String username) {
        String sql = "UPDATE usuarios SET username = ? WHERE id = ?";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, username);
                pstmt.setInt(2, usuarioId);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo actualizar el nombre del usuario.", e);
        }
    }

    public boolean actualizarPasswordUsuario(int usuarioId, String passwordHash) {
        String sql = "UPDATE usuarios SET password_hash = ? WHERE id = ?";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, passwordHash);
                pstmt.setInt(2, usuarioId);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo actualizar la contraseña del usuario.", e);
        }
    }

    public ArrayList<Rol> obtenerRoles() {
        ArrayList<Rol> roles = new ArrayList<>();
        String sql = """
            SELECT r.id AS rol_id, r.nombre_rol, p.id AS permiso_id, p.nombre AS nombre_permiso
            FROM roles r
            LEFT JOIN rol_permisos rp ON r.id = rp.rol_id
            LEFT JOIN permisos p ON rp.permiso_id = p.id
            ORDER BY r.id
            """;

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql);
                ResultSet rs = pstmt.executeQuery()) {

                while (rs.next()) {
                    int rolId = rs.getInt("rol_id");
                    Rol rolEncontrado = null;

                    // Buscamos si el rol ya fue agregado a la lista
                    for (Rol r : roles) {
                        if (r.getId() == rolId) {
                            rolEncontrado = r;
                            break;
                        }
                    }

                    // Si no existe en la lista, lo creamos y lo agregamos
                    if (rolEncontrado == null) {
                        rolEncontrado = new Rol(rolId, rs.getString("nombre_rol"));
                        roles.add(rolEncontrado);
                    }

                    // Si la fila trae un permiso asociado, lo añadimos a ese rol
                    int permisoId = rs.getInt("permiso_id");
                    if (!rs.wasNull()) {
                        rolEncontrado.agregarPermiso(new Permiso(permisoId, rs.getString("nombre_permiso")));
                    }
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudieron cargar los roles y permisos.", e);
        }

        return roles;
    }

    public ArrayList<Usuario> obtenerUsuarios() {
        ArrayList<Usuario> usuarios = new ArrayList<>();
        String sql = """
            SELECT u.id, u.username, r.id AS rol_id, r.nombre_rol
            FROM usuarios u
            LEFT JOIN roles r ON u.rol_id = r.id
            ORDER BY u.id
            """;

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql);
                 ResultSet rs = pstmt.executeQuery()) {
                while (rs.next()) {
                    int rolId = rs.getInt("rol_id");
                    Rol rol = rs.wasNull() ? null : new Rol(rolId, rs.getString("nombre_rol"));
                    usuarios.add(new Usuario(
                        rs.getInt("id"),
                        rs.getString("username"),
                        null,
                        rol
                    ));
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudieron cargar los usuarios.", e);
        }

        return usuarios;
    }

    public ArrayList<String> obtenerMeseros() {
        ArrayList<String> meseros = new ArrayList<>();
        String sql = """
            SELECT u.username, LOWER(u.username) AS username_sort
            FROM usuarios u
            JOIN roles r ON u.rol_id = r.id
            WHERE LOWER(r.nombre_rol) = LOWER(?)
            ORDER BY username_sort, u.username
            """;

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, "Mesero");
                try (ResultSet rs = pstmt.executeQuery()) {
                    while (rs.next()) {
                        meseros.add(rs.getString("username"));
                    }
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudieron cargar los meseros.", e);
        }

        return meseros;
    }

    public ArrayList<Permiso> obtenerPermisos() {
        ArrayList<Permiso> permisos = new ArrayList<>();
        String sql = "SELECT id, nombre FROM permisos ORDER BY id";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql);
                 ResultSet rs = pstmt.executeQuery()) {
                while (rs.next()) {
                    permisos.add(new Permiso(rs.getInt("id"), rs.getString("nombre")));
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudieron cargar los permisos.", e);
        }

        return permisos;
    }

    public boolean actualizarNombreRol(int rolId, String nombreRol) {
        String sql = "UPDATE roles SET nombre_rol = ? WHERE id = ?";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, nombreRol);
                pstmt.setInt(2, rolId);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo actualizar el nombre del rol.", e);
        }
    }

    public boolean actualizarNombrePermiso(int permisoId, String nombrePermiso) {
        String sql = "UPDATE permisos SET nombre = ? WHERE id = ?";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, nombrePermiso);
                pstmt.setInt(2, permisoId);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo actualizar el nombre del permiso.", e);
        }
    }

    public int guardarRol(String nombreRol) {
        String sql = """
            INSERT INTO roles (nombre_rol) VALUES (?)
            ON CONFLICT (nombre_rol) DO UPDATE SET nombre_rol = EXCLUDED.nombre_rol
            RETURNING id
            """;
        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, nombreRol);
                try (ResultSet rs = pstmt.executeQuery()) {
                    if (rs.next()) return rs.getInt("id");
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo guardar el rol.", e);
        }
        return -1;
    }

    // Guarda un permiso y devuelve su ID; los errores SQL se reportan como IllegalStateException.
    public int guardarPermiso(String nombrePermiso) {
        String sql = """
            INSERT INTO permisos (nombre) VALUES (?)
            ON CONFLICT (nombre) DO UPDATE SET nombre = EXCLUDED.nombre
            RETURNING id
            """;

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setString(1, nombrePermiso);
                try (ResultSet rs = pstmt.executeQuery()) {
                    if (rs.next()) {
                        return rs.getInt("id");
                    }
                }
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo guardar el permiso.", e);
        }
        return -1;
    }

    // Asocia un permiso existente a un rol existente en la tabla rol_permisos
    public boolean asignarPermisoARol(int rolId, int permisoId) {
        String sql = "INSERT INTO rol_permisos (rol_id, permiso_id) VALUES (?, ?) ON CONFLICT DO NOTHING";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setInt(1, rolId);
                pstmt.setInt(2, permisoId);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo asignar el permiso al rol.", e);
        }
    }

    // Asigna o actualiza el rol de un usuario usando sus IDs
    public boolean asignarRol(int usuarioId, int rolId) {
        String sql = "UPDATE usuarios SET rol_id = ? WHERE id = ?";

        try {
            Connection conn = ConexionBD.obtenerConexion();
            try (PreparedStatement pstmt = conn.prepareStatement(sql)) {
                pstmt.setInt(1, rolId);
                pstmt.setInt(2, usuarioId);
                return pstmt.executeUpdate() > 0;
            }
        } catch (SQLException e) {
            throw new IllegalStateException("No se pudo asignar el rol al usuario.", e);
        }
    }
}