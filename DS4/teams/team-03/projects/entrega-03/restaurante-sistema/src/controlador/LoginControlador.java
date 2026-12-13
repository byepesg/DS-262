package controlador;

import modelo.estructuras.AVL;
import modelo.estructuras.Cola;
import bd.Permiso;
import bd.Rol;
import bd.Usuario;
import bd.UsuariosBD;
import bd.ProductosBD;
import modelo.entidades.Plato;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

import java.util.ArrayList;
import java.util.Scanner;
import java.util.function.IntPredicate;

public class LoginControlador {
    private static final String SEPARADOR = "======================================================";
    private static final String SEPARADOR_PASO = "------------------------------------------------------";
    private AVL<Usuario> arbolUsuarios;
    private Cola<Long> intentosFallidos;
    private UsuariosBD usuariosBD;
    private Usuario usuarioActual;
    private boolean consolaActiva;

    //Scanner para las lecturas
    Scanner entrada = new Scanner(System.in);
    String escritura;


    public boolean iniciar(){
        //Inicialización de atributos
        this.usuariosBD = new UsuariosBD();
        this.intentosFallidos = new Cola<>();

        imprimirTitulo("INICIO DE SESIÓN");
        try {
            arbolUsuarios = usuariosBD.cargarUsuariosEnAVL();
        } catch (IllegalStateException e) {
            mostrarError(e.getMessage());
            return false;
        }

        if(arbolUsuarios.estaVacio()){ //no hay usuarios guardados
            System.out.println("Detectamos que es su primera vez usando este sistema, agregaremos al primer administrador.");
            int id =0;
            String usuario="";
            String password="";


            boolean verificacionID = true;
            imprimirPaso("IDENTIFICACIÓN DEL USUARIO");
            while(verificacionID){
                System.out.println("Escriba el ID (numérico):");
                escritura = entrada.nextLine();
                try {
                    id = Integer.parseInt(escritura);
                } catch (NumberFormatException e) {
                    System.out.println("Error, ingrese un ID numérico válido.");
                    continue;
                }
                System.out.println("Es correcto el ID "+id+" ?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = entrada.nextLine();
                try {
                    if(Integer.parseInt(escritura)==1){
                        verificacionID =false;
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
                
            }

            boolean verificacionContrasegna = true;
            imprimirPaso("CONTRASEÑA");
            while(verificacionContrasegna){
                System.out.println("Digite la contraseña: ");
                escritura = leerLineaConCancelacion();
                password = escritura;
                System.out.println("Vuelva a digitar la contraseña: ");
                escritura = leerLineaConCancelacion();
                if(password.equals(escritura)){
                    System.out.println("Contraseña ingresada con éxito!!! ");
                    verificacionContrasegna =false;
                }else{
                    System.out.println("Las contraseñas no coinciden, vuelva a ingresar su contraseña.");
                }
            }

            boolean verificacionUsuario = true;
            imprimirPaso("NOMBRE DEL USUARIO");
            while(verificacionUsuario){
                System.out.println("Digite el nombre del usuario:");
                escritura = leerLineaConCancelacion();
                usuario = escritura;
                System.out.println("Es correcto el usuario: "+usuario+" ?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = entrada.nextLine();
                try {
                    if(Integer.parseInt(escritura)==1){
                        verificacionUsuario =false;
                        
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }

            try {
                int idPermiso = usuariosBD.guardarPermiso("consola");
                int idRol = usuariosBD.guardarRol("Administrador");
                if (idPermiso <= 0 || idRol <= 0
                        || !usuariosBD.asignarPermisoARol(idRol, idPermiso)) {
                    mostrarError("No se pudo preparar el rol de administrador.");
                    return false;
                }

                Rol rolAdmin = new Rol(idRol, "Administrador");
                rolAdmin.agregarPermiso(new Permiso(idPermiso, "consola"));

                usuarioActual = new Usuario(id, usuario, generarHash(password), rolAdmin);
                if (usuariosBD.guardarUsuario(usuarioActual)) {
                    arbolUsuarios.insertar(usuarioActual);
                } else {
                    mostrarError("No se pudo registrar el administrador.");
                    return false;
                }
            } catch (IllegalStateException e) {
                mostrarError(e.getMessage());
                return false;
            }
            
        }else{ //Ya hay usuarios guardados!
            Usuario usuarioSupuesto = null;

            boolean verificacionID = true;
            while(verificacionID){
                System.out.println("Ingrese su ID (numérico): "); //ID podría ser el numero de documento
                escritura = entrada.nextLine();
                try {
                    int idBuscado = Integer.parseInt(escritura);
                    usuarioSupuesto = arbolUsuarios.buscar(new Usuario(idBuscado, null, null, null));

                    if (usuarioSupuesto == null) {
                        System.out.println("ID no encontrado");
                    } else {
                        verificacionID = false;
                    }
                } catch (NumberFormatException e) {
                    System.out.println("Error, ingrese un ID numérico válido.");
                }
            }

            boolean verificacionPassword=true;
            while(verificacionPassword==true){
                System.out.println("Ingrese su contraseña: ");
                escritura = entrada.nextLine();
                if(usuarioSupuesto.getPasswordHash().equals(generarHash(escritura))){
                    verificacionPassword=false;
                }else{
                    System.out.println("Eror, contraseña incorrecta");
                }
            }
            
            usuarioActual = usuarioSupuesto;
        }

        if (usuarioActual.getRol() != null
                && usuarioActual.getRol().tienePermiso("consola")) {
            menuConsola();
        } else {
            System.out.println("No tiene permiso para administrar por consola; continuará a la aplicación.");
        }
        return true;
    }

    public boolean autenticar(String username, String password){
        return false;
    }

    public boolean estaBloqueado(String username){
        return false;
    }

    public Usuario getUsuarioActual(){
        return usuarioActual;
    }

    public static String generarHash(String password) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hashBytes = digest.digest(password.getBytes(StandardCharsets.UTF_8));

            StringBuilder hexString = new StringBuilder();
            for (byte b : hashBytes) {
                hexString.append(String.format("%02x", b));
            }
            return hexString.toString();
        } catch (NoSuchAlgorithmException e) {
            throw new RuntimeException("Error al generar el hash SHA-256", e);
        }
    }

    public void agregarUsuario(){
        int id = 0;
        String usuario = "";
        String password = "";
        int rol = 0;
        Rol rolSeleccionado = null;
        ArrayList<Rol> roles = usuariosBD.obtenerRoles();

        if (roles.isEmpty()) {
            System.out.println("No hay roles disponibles. Cree un rol antes de agregar usuarios.");
            return;
        }

        boolean verificacionID = true;
        imprimirPaso("IDENTIFICACIÓN DEL USUARIO");
        while(verificacionID){
            System.out.println("Escriba el ID (numérico):");
            escritura = leerLineaConCancelacion();
            try {
                id = Integer.parseInt(escritura);
            } catch (NumberFormatException e) {
                System.out.println("Error, ingrese un ID numérico válido.");
                continue;
            }
            while(true){
                System.out.println("Es correcto el ID " + id + " ?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(escritura);
                    if(opcion == 1){
                        verificacionID = false;
                        break;
                    }
                    else if(opcion == 2){
                        break;
                    }
                    else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }
        }

        boolean verificacionContrasegna = true;
        imprimirPaso("CONTRASEÑA");
        while(verificacionContrasegna){
            System.out.println("Digite la contraseña: ");
            escritura = leerLineaConCancelacion();
            password = escritura;
            System.out.println("Vuelva a digitar la contraseña: ");
            escritura = leerLineaConCancelacion();
            if(password.equals(escritura)){
                System.out.println("Contraseña ingresada con éxito!!! ");
                verificacionContrasegna = false;
            }else{
                System.out.println("Las contraseñas no coinciden, vuelva a ingresar su contraseña.");
            }
        }

        boolean verificacionUsuario = true;
        imprimirPaso("NOMBRE DEL USUARIO");
        while(verificacionUsuario){
            System.out.println("Digite el nombre del usuario:");
            escritura = leerLineaConCancelacion();
            usuario = escritura;
            while(true){
                System.out.println("Es correcto el usuario: " + usuario + " ?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(escritura);
                    if(opcion == 1){
                        verificacionUsuario = false;
                        break;
                    }
                    else if(opcion == 2){
                        break;
                    }else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }
        }

        boolean verificacionRol = true;
        imprimirPaso("ASIGNACIÓN DEL ROL");
        listarRoles(roles);
        while(verificacionRol){
            imprimirSeparadorPaso();
            System.out.println("Digite el id del rol:");
            escritura = leerLineaConCancelacion();
            try {
                rol = Integer.parseInt(escritura);
            } catch (NumberFormatException e) {
                System.out.println("Error, ingrese un ID numérico válido.");
                continue;
            }

            rolSeleccionado = null;
            for (Rol r : roles) {
                if (r.getId() == rol) {
                    rolSeleccionado = r;
                    break;
                }
            }

            if(rolSeleccionado == null){
                System.out.println("El rol no existe.");
                continue;
            }

            while(true){
                System.out.println("Es correcto el rol " + rolSeleccionado.getNombreRol() + " con id " + rolSeleccionado.getId() + " ?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(escritura);
                    if(opcion == 1){
                        verificacionRol = false;
                        break;
                    }
                    else if(opcion == 2){
                        break;
                    }else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }
        }
        if (!usuariosBD.guardarUsuario(new Usuario(id, usuario, generarHash(password), rolSeleccionado))) {
            throw new IllegalStateException("No se pudo registrar el usuario.");
        }
        System.out.println("Usuario agregado con éxito!");
    }

    public void agregarRol(){
        int rolId = 0;
        String rolNombre = "";
        
        boolean verificacionNombre = true;
        imprimirPaso("NOMBRE DEL ROL");
        while(verificacionNombre){
            System.out.println("Ingrese el nombre del rol: ");
            escritura = leerLineaConCancelacion();
            rolNombre = escritura;
            while(true){
                System.out.println("Es correcto el nombre " + rolNombre + "?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(escritura);
                    if(opcion == 1){
                        verificacionNombre = false;
                        break;
                    }
                    else if(opcion == 2){
                        break;
                    }else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }
        }

        rolId = usuariosBD.guardarRol(rolNombre);
        if (rolId <= 0) {
            throw new IllegalStateException("No se pudo guardar el rol.");
        }

        boolean verificacionPermiso = true;
        imprimirPaso("PERMISOS DEL ROL");
        while(true){
            System.out.println("Desea agregar un permiso al rol " + rolNombre + "?");
            System.out.println("1.Sí");
            System.out.println("2.No");
            escritura = leerLineaConCancelacion();
            try {
                int opcion = Integer.parseInt(escritura);
                if(opcion == 1){
                    break;
                }
                else if(opcion == 2){
                    verificacionPermiso = false;
                    break;
                }else{
                    System.out.println("No ingresó un número válido.");
                }
            } catch (NumberFormatException e) {
                System.out.println("No ingresó un número válido.");
            } 
        }
        
        while(verificacionPermiso){
            int permisoIdTemp = 0;

            imprimirPaso("SELECCIÓN DEL PERMISO");
            listarPermisos();
            imprimirSeparadorPaso();
            System.out.println("Ingrese el ID del permiso para asignarle al rol: ");
            escritura = leerLineaConCancelacion();
            try {
                permisoIdTemp = Integer.parseInt(escritura);
            } catch (NumberFormatException e) {
                System.out.println("Error, ingrese un ID numérico válido.");
                continue;
            }

            boolean confirmado = false;
            while(true){
                System.out.println("Es correcto el id del permiso " + permisoIdTemp + "?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(escritura);
                    if(opcion == 1){
                        if (!usuariosBD.asignarPermisoARol(rolId, permisoIdTemp)) {
                            System.out.println("El permiso ya estaba asignado al rol.");
                        }
                        confirmado = true;
                        break;
                    }
                    else if(opcion == 2){
                        break;
                    }else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }

            if(!confirmado){
                continue;
            }

            while(true){
                System.out.println("Desea agregar otro permiso al rol " + rolNombre + "?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                escritura = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(escritura);
                    if(opcion == 2){
                        verificacionPermiso = false;
                        break;
                    }
                    else if(opcion == 1){
                        break;
                    }
                    else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                } 
            }
        }
        System.out.println("Rol agregado con éxito.");
    }

    public void agregarPermiso(){
        while(true){
            imprimirPaso("NOMBRE DEL PERMISO");
            System.out.println("Digite el nombre del permiso a añadir");
            String permiso = leerLineaConCancelacion();
            
            imprimirSeparadorPaso();
            while(true){
                System.out.println("Es correcto el nombre " + permiso + "?");
                System.out.println("1.Sí");
                System.out.println("2.No");
                String respuesta = leerLineaConCancelacion();
                try {
                    int opcion = Integer.parseInt(respuesta);
                    if(opcion == 1){
                        if (usuariosBD.guardarPermiso(permiso) <= 0) {
                            throw new IllegalStateException("No se pudo guardar el permiso.");
                        }
                        System.out.println("Permiso agregado con éxito.");
                        return;
                    }
                    else if(opcion == 2){
                        break;
                    }else{
                        System.out.println("No ingresó un número válido.");
                    }
                } catch (NumberFormatException e) {
                    System.out.println("No ingresó un número válido.");
                }
            }
        }
    }

    public void agregarProducto() {
        imprimirPaso("NOMBRE DEL PRODUCTO");
        String nombre = leerNombre("Nombre del producto: ");
        imprimirPaso("PRECIO DEL PRODUCTO");
        double precio = leerPrecio("Precio final del producto (IVA incluido): ");
        int productoId = new ProductosBD().guardarProducto(new Plato(0, nombre, precio));
        if (productoId <= 0) {
            throw new IllegalStateException("No se pudo guardar el producto.");
        }
        System.out.println("Producto agregado con éxito. ID: " + productoId);
    }

    private void modificarUsuario() {
        ArrayList<Usuario> usuarios = usuariosBD.obtenerUsuarios();
        listarUsuarios(usuarios);
        if (usuarios.isEmpty()) {
            return;
        }
        int usuarioId = leerIdExistente(
                "ID del usuario que desea modificar: ",
                "usuario",
                usuariosBD::existeUsuario);
        if (usuarioId < 0) {
            return;
        }
        imprimirPaso("CAMPO DEL USUARIO");
        System.out.println("¿Qué dato desea modificar?");
        System.out.println("1. Nombre de usuario");
        System.out.println("2. Contraseña");
        System.out.println("3. Rol");
        int opcion = leerOpcion(1, 3);
        if (opcion == 0) {
            throw new OperacionCancelada();
        }

        boolean actualizado;
        switch (opcion) {
            case 1:
                actualizado = usuariosBD.actualizarNombreUsuario(
                        usuarioId, leerNombre("Nuevo nombre de usuario: "));
                break;
            case 2:
                String password = leerPasswordConfirmada();
                actualizado = usuariosBD.actualizarPasswordUsuario(
                        usuarioId, generarHash(password));
                break;
            case 3:
                ArrayList<Rol> roles = usuariosBD.obtenerRoles();
                if (roles.isEmpty()) {
                    System.out.println("No hay roles disponibles para asignar.");
                    return;
                }
                imprimirPaso("ASIGNACIÓN DEL ROL");
                listarRoles(roles);
                int rolId = leerIdExistente(
                        "ID del nuevo rol: ",
                        "rol",
                        usuariosBD::existeRol);
                if (rolId < 0) {
                    return;
                }
                actualizado = usuariosBD.asignarRol(usuarioId, rolId);
                break;
            default:
                return;
        }

        confirmarActualizacion(actualizado, "usuario");
    }

    private void modificarPermiso() {
        ArrayList<Permiso> permisos = usuariosBD.obtenerPermisos();
        listarPermisos(permisos);
        if (permisos.isEmpty()) {
            return;
        }
        int permisoId = leerIdExistente(
                "ID del permiso que desea modificar: ",
                "permiso",
                usuariosBD::existePermiso);
        if (permisoId < 0) {
            return;
        }
        imprimirPaso("NUEVO NOMBRE DEL PERMISO");
        String nombre = leerNombre("Nuevo nombre del permiso: ");
        confirmarActualizacion(
                usuariosBD.actualizarNombrePermiso(permisoId, nombre), "permiso");
    }

    private void modificarRol() {
        ArrayList<Rol> roles = usuariosBD.obtenerRoles();
        listarRoles(roles);
        if (roles.isEmpty()) {
            return;
        }
        int rolId = leerIdExistente(
                "ID del rol que desea modificar: ",
                "rol",
                usuariosBD::existeRol);
        if (rolId < 0) {
            return;
        }
        imprimirPaso("NUEVO NOMBRE DEL ROL");
        String nombre = leerNombre("Nuevo nombre del rol: ");
        confirmarActualizacion(usuariosBD.actualizarNombreRol(rolId, nombre), "rol");
    }

    private void modificarProducto() {
        ProductosBD productosBD = new ProductosBD();
        ArrayList<Plato> productos = productosBD.cargarProductos();
        listarProductos(productos);
        if (productos.isEmpty()) {
            return;
        }
        int productoId = leerIdExistente(
                "ID del producto que desea modificar: ",
                "producto",
                productosBD::existeProducto);
        if (productoId < 0) {
            return;
        }
        imprimirPaso("NUEVOS DATOS DEL PRODUCTO");
        String nombre = leerNombre("Nuevo nombre del producto: ");
        double precio = leerPrecio("Nuevo precio final (IVA incluido): ");
        confirmarActualizacion(
                productosBD.actualizarProducto(productoId, nombre, precio), "producto");
    }

    private String leerPasswordConfirmada() {
        while (true) {
            System.out.print("Nueva contraseña: ");
            String password = leerLineaConCancelacion();
            System.out.print("Confirme la contraseña: ");
            String confirmacion = leerLineaConCancelacion();
            if (!password.isBlank() && password.equals(confirmacion)) {
                return password;
            }
            System.out.println(password.isBlank()
                    ? "La contraseña no puede estar vacía."
                    : "Las contraseñas no coinciden. Intente de nuevo.");
        }
    }

    private String leerNombre(String mensaje) {
        while (true) {
            System.out.print(mensaje);
            String nombre = leerLineaConCancelacion().trim();
            if (!nombre.isEmpty()) {
                return nombre;
            }
            mostrarError("El nombre no puede estar vacío.");
        }
    }

    private int leerEnteroPositivo(String mensaje) {
        while (true) {
            imprimirSeparadorPaso();
            System.out.print(mensaje);
            int valor;
            try {
                valor = Integer.parseInt(leerLineaConCancelacion().trim());
            } catch (NumberFormatException e) {
                mostrarError("Ingrese un número entero mayor que cero.");
                continue;
            }
            if (valor > 0) {
                return valor;
            }
            mostrarError("Ingrese un número entero mayor que cero.");
        }
    }

    private int leerIdExistente(String mensaje, String entidad, IntPredicate existe) {
        int id = leerEnteroPositivo(mensaje);
        if (!existe.test(id)) {
            mostrarError("No existe un " + entidad + " con ID " + id + ".");
            return -1;
        }
        return id;
    }

    private int leerOpcion(int minimo, int maximo) {
        while (true) {
            System.out.print("Seleccione una opción: ");
            int opcion;
            try {
                opcion = Integer.parseInt(entrada.nextLine().trim());
            } catch (NumberFormatException e) {
                mostrarError("Ingrese una opción numérica.");
                continue;
            }
            if (opcion == 0) {
                return 0;
            }
            if (opcion >= minimo && opcion <= maximo) {
                return opcion;
            }
            mostrarError("Seleccione una opción entre " + minimo + " y " + maximo + ".");
        }
    }

    private double leerPrecio(String mensaje) {
        while (true) {
            System.out.print(mensaje + " (0 para cancelar; 0.00 para precio gratis): ");
            double precio;
            try {
                precio = Double.parseDouble(
                        leerLineaConCancelacion().trim().replace(',', '.'));
            } catch (NumberFormatException e) {
                mostrarError("Ingrese un precio válido mayor o igual a cero.");
                continue;
            }
            if (Double.isFinite(precio) && precio >= 0) {
                return precio;
            }
            mostrarError("Ingrese un precio válido mayor o igual a cero.");
        }
    }

    private void confirmarActualizacion(boolean actualizado, String entidad) {
        if (!actualizado) {
            throw new IllegalStateException("No existe el registro o no se pudo actualizar.");
        }
        System.out.println("Datos del " + entidad + " actualizados con éxito.");
    }

    public void menuConsola(){
        consolaActiva = true;
        try {
            while (true) {
                System.out.println();
                System.out.println(SEPARADOR);
                System.out.println("             MENÚ DE ADMINISTRACIÓN");
                System.out.println(SEPARADOR);
                System.out.println("  1. Usuarios");
                System.out.println("  2. Permisos");
                System.out.println("  3. Roles");
                System.out.println("  4. Productos");
                System.out.println("  0. Continuar al programa");
                System.out.println(SEPARADOR);

                int opcion = leerOpcion(1, 4);

                switch(opcion){
                    case 1:
                        menuSeccion("USUARIOS", "usuario", "usuarios",
                                this::agregarUsuario, this::modificarUsuario, this::listarUsuarios);
                        continue;
                    case 2:
                        menuSeccion("PERMISOS", "permiso", "permisos",
                                this::agregarPermiso, this::modificarPermiso, this::listarPermisos);
                        continue;
                    case 3:
                        menuSeccion("ROLES", "rol", "roles",
                                this::agregarRol, this::modificarRol, this::listarRoles,
                                "Agregar permiso a rol", this::asignarPermisoARol);
                        continue;
                    case 4:
                        menuSeccion("PRODUCTOS", "producto", "productos",
                                this::agregarProducto, this::modificarProducto, this::listarProductos);
                        continue;
                    case 0:
                        System.out.println("Continuando al programa...");
                        System.out.println(SEPARADOR);
                        return;
                }
            }
        } finally {
            consolaActiva = false;
        }
    }

    private void menuSeccion(String titulo, String entidad, String plural, Runnable agregar,
            Runnable modificar, Runnable listar) {
        menuSeccion(titulo, entidad, plural, agregar, modificar, listar, null, null);
    }

    private void menuSeccion(String titulo, String entidad, String plural, Runnable agregar,
            Runnable modificar, Runnable listar, String textoExtra, Runnable accionExtra) {
        while (true) {
            System.out.println();
            System.out.println(SEPARADOR);
            System.out.println("  ADMINISTRACIÓN DE " + titulo);
            System.out.println(SEPARADOR);
            System.out.println("  1. Agregar " + entidad);
            System.out.println("  2. Modificar " + entidad);
            System.out.println("  3. Listar " + plural);
            if (accionExtra != null) {
                System.out.println("  4. " + textoExtra);
            }
            System.out.println("  0. Volver al menú principal");
            System.out.println(SEPARADOR);

            int maximo = accionExtra == null ? 3 : 4;
            switch (leerOpcion(1, maximo)) {
                case 1:
                    ejecutarOperacion("agregar " + entidad, agregar);
                    break;
                case 2:
                    ejecutarOperacion("modificar " + entidad, modificar);
                    break;
                case 3:
                    ejecutarOperacion("listar " + plural, listar);
                    break;
                case 4:
                    ejecutarOperacion("asignar permiso al rol", accionExtra);
                    break;
                case 0:
                    return;
                default:
                    throw new IllegalStateException("Opción de menú no reconocida.");
            }
        }
    }

    private void listarProductos() {
        listarProductos(new ProductosBD().cargarProductos());
    }

    private void listarProductos(ArrayList<Plato> productos) {
        if (productos.isEmpty()) {
            System.out.println("No hay productos registrados.");
            return;
        }

        System.out.printf("%-8s %-30s %s%n", "ID", "PRODUCTO", "PRECIO");
        System.out.println(SEPARADOR);
        for (Plato producto : productos) {
            System.out.printf("%-8d %-30s $%.2f%n",
                    producto.getId(), producto.getNombre(), producto.getPrecio());
        }
    }

    private void listarUsuarios() {
        listarUsuarios(usuariosBD.obtenerUsuarios());
    }

    private void listarUsuarios(ArrayList<Usuario> usuarios) {
        if (usuarios.isEmpty()) {
            System.out.println("No hay usuarios registrados.");
            return;
        }

        System.out.printf("%-12s %-30s %s%n", "ID", "USUARIO", "ROL");
        System.out.println(SEPARADOR);
        for (Usuario usuario : usuarios) {
            String nombreRol = usuario.getRol() == null
                    ? "Sin rol"
                    : usuario.getRol().getNombreRol();
            System.out.printf("%-12d %-30s %s%n",
                    usuario.getId(), usuario.getUsername(), nombreRol);
        }
    }

    private void listarRoles() {
        listarRoles(usuariosBD.obtenerRoles());
    }

    private void listarRoles(ArrayList<Rol> roles) {
        if (roles.isEmpty()) {
            System.out.println("No hay roles registrados.");
            return;
        }

        for (Rol rol : roles) {
            System.out.printf("%nID: %d | Rol: %s%n", rol.getId(), rol.getNombreRol());
            if (rol.getPermisos().isEmpty()) {
                System.out.println("  Permisos: Ninguno");
                continue;
            }
            System.out.println("  Permisos:");
            for (Permiso permiso : rol.getPermisos()) {
                System.out.printf("    - %s (ID: %d)%n",
                        permiso.getNombre(), permiso.getId());
            }
        }
    }

    private void listarPermisos() {
        listarPermisos(usuariosBD.obtenerPermisos());
    }

    private void listarPermisos(ArrayList<Permiso> permisos) {
        if (permisos.isEmpty()) {
            System.out.println("No hay permisos registrados.");
            return;
        }

        System.out.printf("%-8s %s%n", "ID", "PERMISO");
        System.out.println(SEPARADOR);
        for (Permiso permiso : permisos) {
            System.out.printf("%-8d %s%n", permiso.getId(), permiso.getNombre());
        }
    }

    private void asignarPermisoARol() {
        ArrayList<Rol> roles = usuariosBD.obtenerRoles();
        if (roles.isEmpty()) {
            System.out.println("No hay roles registrados.");
            return;
        }

        imprimirPaso("SELECCIÓN DEL ROL");
        listarRoles(roles);
        int rolId = leerIdExistente(
                "ID del rol al que desea agregar el permiso: ",
                "rol",
                usuariosBD::existeRol);
        if (rolId < 0) {
            return;
        }

        ArrayList<Permiso> permisos = usuariosBD.obtenerPermisos();
        if (permisos.isEmpty()) {
            System.out.println("No hay permisos registrados.");
            return;
        }

        imprimirPaso("SELECCIÓN DEL PERMISO");
        listarPermisos(permisos);
        int permisoId = leerIdExistente(
                "ID del permiso que desea asignar: ",
                "permiso",
                usuariosBD::existePermiso);
        if (permisoId < 0) {
            return;
        }

        imprimirSeparadorPaso();
        if (usuariosBD.asignarPermisoARol(rolId, permisoId)) {
            System.out.println("Permiso asignado al rol con éxito.");
        } else {
            System.out.println("El permiso ya estaba asignado al rol.");
        }
    }

    private void imprimirPaso(String titulo) {
        System.out.println();
        System.out.println(SEPARADOR_PASO);
        System.out.println("  " + titulo);
        System.out.println(SEPARADOR_PASO);
    }

    private void imprimirSeparadorPaso() {
        System.out.println(SEPARADOR_PASO);
    }

    private void imprimirTitulo(String titulo) {
        System.out.println();
        System.out.println(SEPARADOR);
        System.out.println("  " + titulo);
        System.out.println(SEPARADOR);
    }

    private void mostrarError(String mensaje) {
        System.err.println("ERROR: " + mensaje);
    }

    private void ejecutarOperacion(String operacion, Runnable accion) {
        imprimirTitulo(operacion.toUpperCase());
        try {
            System.out.println("Ingrese 0 en cualquier pregunta para cancelar toda la operación.");
            System.out.println(SEPARADOR);
            accion.run();
        } catch (OperacionCancelada e) {
            System.out.println("Operación cancelada.");
        } catch (IllegalStateException e) {
            mostrarError("No se pudo " + operacion + ": " + e.getMessage());
        }
    }

    private String leerLineaConCancelacion() {
        String valor = entrada.nextLine();
        if (consolaActiva && valor.trim().equals("0")) {
            throw new OperacionCancelada();
        }
        return valor;
    }

    private static final class OperacionCancelada extends RuntimeException {
        private static final long serialVersionUID = 1L;
    }

}
