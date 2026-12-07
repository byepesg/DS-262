# Arquitectura de Parchapp (Entrega 3)

## Módulos y dependencias

```mermaid
flowchart LR
    subgraph app["app (Android)"]
        UI["Activities · Fragments · Adapters"]
        EST["Estado + ParchappApp"]
    end
    subgraph consola["consola"]
        MENU["App · Vistas · Pantalla"]
        SES["Sesion"]
    end
    subgraph core["core (Java 17 puro)"]
        SERV["servicio<br/>CatalogoLugares · GestorParches · HistorialVistas<br/>RutaDelDia · Recomendador · NavegacionMaps"]
        DOM["dominio<br/>Lugar · Parche · Usuario · Ubicacion · Etiqueta…"]
        DAT["datos<br/>DatosDemo · Almacen"]
        ESTR["estructuras<br/>ListaEnlazada · Cola · MonticuloMax · TablaHash · Nodo"]
    end
    UI --> EST --> SERV
    MENU --> SES --> SERV
    EST --> DAT
    SES --> DAT
    SERV --> DOM
    SERV --> ESTR
    DOM --> ESTR
    DAT --> SERV
    DAT --> ESTR
```

`core` no conoce Android ni la consola; `estructuras` no depende de nada. Así cada estructura y cada regla
se escribe y se prueba una sola vez.

## Dónde vive cada estructura

```mermaid
classDiagram
    class CatalogoLugares {
        ListaEnlazada~Lugar~ lugares
        TablaHash~String,Lugar~ porId
        buscar(texto, categoria)
        buscarPorId(id)
    }
    class GestorParches {
        ListaEnlazada~Parche~ parches
        TablaHash~String,Parche~ porId
        crear(...)
        restaurar(parche)
        buscarPorId(id)
        activos(ahora)
    }
    class Parche {
        ListaEnlazada~Usuario~ participantes
        Cola~Usuario~ listaEspera
        EstadoParche estado
        unirse(usuario)
        salir(usuario)
        cancelar(usuario)
    }
    class HistorialVistas {
        ListaEnlazada~Lugar~ vistos
        registrarVista(lugar)
    }
    class Recomendador {
        recomendar(lugares, preferencias, desde, k)
    }
    class Almacen {
        guardar(...)
        cargar(...)
    }
    GestorParches "1" o-- "*" Parche
    Recomendador ..> MonticuloMax : construir (Floyd)
    Almacen ..> TablaHash : usuarios por id
    Almacen ..> CatalogoLugares : lugares por id
    Almacen ..> GestorParches : restaurar
```

## Flujo: unirse a un parche

```mermaid
flowchart TD
    A["unirse(usuario)"] --> B{"¿estado ABIERTO o LLENO?"}
    B -- no --> R1["NO_DISPONIBLE"]
    B -- sí --> C{"¿ya participa? (lista, O(c))"}
    C -- sí --> R2["YA_PARTICIPA"]
    C -- no --> D{"¿ya está en espera? (cola, O(w))"}
    D -- sí --> R3["YA_EN_ESPERA"]
    D -- no --> E{"¿participantes < capacidad?"}
    E -- sí --> F["agregarAlFinal O(1)"] --> G{"¿se llenó?"}
    G -- sí --> H["estado = LLENO"] --> R4["UNIDO"]
    G -- no --> R4
    E -- no --> I["encolar en lista de espera O(1)"] --> R5["EN_LISTA_DE_ESPERA"]
```

## Flujo: guardar y cargar

```mermaid
sequenceDiagram
    participant UI as Android (ParchappApp) / Consola (App)
    participant E as Estado / Sesion
    participant A as Almacen
    participant F as Archivo de texto
    Note over UI,F: Al abrir
    UI->>E: crear
    E->>A: cargarDeArchivo(...)
    A->>F: leer líneas
    A->>A: resolver ids con TablaHash; reconstruir cada parche con unirse/cancelar
    alt archivo válido
        A-->>E: gestor, historial, usuario, ubicación
    else no existe
        A-->>E: null → datos de demostración
    else dañado
        A-->>E: ArchivoInvalido → se aparta como .danado y se usan datos de demostración
    end
    Note over UI,F: Al pausar una pantalla (Android) o tras cada acción del menú (consola)
    UI->>E: guardar
    E->>A: guardarEnArchivo(...)
    A->>F: escribir .tmp y renombrar (no deja un archivo a medias)
```

## Tabla de complejidad

n = elementos de la estructura · c = participantes de un parche (≤ 30) · w = personas en espera ·
L, U, P = lugares, usuarios y parches · k = recomendaciones pedidas (5) · m = casillas de la tabla hash.

| Operación | Estructura | Tiempo | Espacio extra |
|---|---|---|---|
| Insertar al inicio / al final | ListaEnlazada | Θ(1) peor caso | Θ(1) |
| Buscar, contiene, eliminar por valor | ListaEnlazada | Θ(n) peor caso | Θ(1) |
| Ordenar (merge sort de nodos) | ListaEnlazada | Θ(n log n) peor caso | Θ(log n) pila de recursión |
| Encolar / desencolar / ver frente | Cola | Θ(1) peor caso | Θ(1) |
| Insertar | MonticuloMax | O(log n) peor caso; O(1) amortizado el crecimiento del arreglo | Θ(1) amortizado |
| Extraer máximo | MonticuloMax | O(log n) peor caso | Θ(1) |
| Construir (Floyd) | MonticuloMax | Θ(n) peor caso | Θ(n) el arreglo |
| Poner / obtener / eliminar | TablaHash | O(1 + α) esperado = O(1) con α ≤ 0.75; Θ(n) peor caso | Θ(1) |
| Redimensionar (m → 2m) | TablaHash | Θ(n + m) esa vez; O(1) amortizado por inserción | Θ(m) arreglo nuevo |
| Buscar lugar o parche por id | TablaHash (índice) | O(1) esperado (antes Θ(n)) | — |
| Buscar texto / filtrar categoría | ListaEnlazada | Θ(n · t) (t = largo del texto) | Θ(r) resultados |
| Registrar vista (historial de 10) | ListaEnlazada | Θ(10) = Θ(1) | Θ(1) |
| Unirse / salir de un parche | Lista + Cola | Θ(c + w) | Θ(1) |
| ¿Qué hacemos hoy? | bits + MonticuloMax | Θ(n + k log n) | Θ(n) candidatas |
| Guardar el archivo | — | Θ(P · c) | Θ(tamaño del archivo) |
| Cargar el archivo | TablaHash + reglas | Θ(L + U + P · c²); c ≤ 30 → lineal en el archivo | Θ(L + U + P · c) |
