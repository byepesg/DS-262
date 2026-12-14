# Sistema de Procesamiento de Señales sEMG y Simulación Cinemática 3D para una Prótesis Transradial

**Asignatura:** Estructuras de Datos (2026-2) — Universidad Nacional de Colombia, Sede Bogotá  
**Docente:** Sebastián Yepes García | **Grupo:** `DS4` | **Equipo:** `team-05`  
**Hito:** Entrega 3 — Versión Final Consolidada y Evaluación Experimental  
**Ruta en el repositorio:** `DS4/teams/team-05/projects/`

---

## Integrantes del Equipo

| Integrante | Correo Institucional | Responsabilidad Principal |
| :--- | :--- | :--- |
| **Franklin Orlando Delgado Ramírez** | `frdelgado@unal.edu.co` | Módulo 5: Visor 3D concurrente con panel lateral interactivo (`visor_protesis_3d.py`), integración (`main.py`), pruebas y benchmarks (`tests/`) y gestión de repositorio GitHub. |
| **Yoseth Santiago Cárdenas Clavijo** | `yocardenasc@unal.edu.co` | Módulos 3 y 4: Tabla Hash con sinergias (`mapeador_hash.py`), álgebra matricial 4x4 zero-allocation (`matriz4x4.py`), Árbol N-ario cinemático y telemetría HUD (`nodo_articulacion.py`, `arbol_cinematico.py`). |
| **Camilo Andrés Triana Ortiz** | `ctrianao@unal.edu.co` | Módulos 1 y 2: Ingesta multicanal `.fif` (`LectorFIF.py`, `ValidadorFIF.py`, `inspeccionar_fif.py`), Cola Circular en $\Theta(1)$ (`ColaCircular.py`) y filtrado digital sEMG + RMS/MAV (`ProcesadorEMG.py`). |

---

## Evolución del Proyecto (Entrega 1 $\rightarrow$ Entrega 2 $\rightarrow$ Entrega 3 Final)

| Dimensión | Entrega 1 (MVP) | Entrega 2 (Sistema Funcional) | Entrega 3 (Versión Final) |
| :--- | :--- | :--- | :--- |
| **Ingesta y Validación (RF-01)** | Arreglos simulados de prueba. | Lectura multicanal `.fif` (`LectorFIF.py`) y filtrado Notch + pasa-banda (`ProcesadorEMG.py`). | Validación anatómica automática de metadatos `.fif` por puntaje (`ValidadorFIF.py`) y selector gráfico aislado + soporte CLI. |
| **Gestión Temporal (RF-02)** | Cola circular básica en Java. | `ColaCircular.py` sobre arreglo estático en $\Theta(1)$ por canal (sin `dict`/`set`). | Integración con paso de bloque dinámico ajustable en vivo desde la interfaz (1 a 150 muestras). |
| **Mapeo Lógico (RF-03)** | Tabla Hash estática 1-a-1. | `mapeador_hash.py` con rehashing a números primos ($\alpha \le 0.75$) y sinergias 1-a-$k$. | Autocalibración RMS por percentiles (reposo vs. contracción) sincronizada por canal EMG. |
| **Cinemática 3D (RF-04)** | Suma escalar de ángulos. | Matrices homogéneas $4 \times 4$ (`matriz4x4.py`) y Árbol N-ario de 17 nodos en $\Theta(V)$. | Estimación de fuerza por dedo (N), barras de carga y detección de falanges activas en $\Theta(V)$ (`actualizar_hud_3d`). |
| **Interfaz Gráfica 3D (RF-05)** | Trazas por consola. | Visor OpenGL ligero en VisPy con doble búfer concurrente y fallback *headless*. | **Pantalla dividida profesional:** panel lateral 2D con recuadros estancos, telemetría thread-safe y controles interactivos (pausa, velocidad `0.25x–4.00x`, paso de bloque y reinicio de cámara). |
| **Pruebas y Evaluación** | Ejecución manual básica. | Suite inicial de 6 pruebas `pytest`. | Suite ampliada de **8 pruebas** (`test_visor_3d.py`) + **benchmark experimental** de tiempos y memoria (`benchmark_complejidad.py`). |

---

## Estructuras de Datos y Complejidad Asintótica

| Estructura | Archivo | Operación Principal | Promedio | Peor Caso | Espacio |
| :--- | :--- | :--- | :---: | :---: | :---: |
| **Cola Circular** | `src/ColaCircular.py` | `encolar` / `desencolar` | $\Theta(1)$ | $\Theta(1)$ | $\Theta(w)$ |
| **Cola Circular** | `src/ColaCircular.py` | `obtener_ventana` | $\Theta(w)$ | $\Theta(w)$ | $\Theta(w)$ |
| **Tabla Hash** | `src/mapeador_hash.py` | `registrar_canal` | $\mathcal{O}(1)$ amort. | $\mathcal{O}(m)$ | $\Theta(m)$ |
| **Tabla Hash** | `src/mapeador_hash.py` | `procesar_y_actualizar_articulaciones` | $\mathcal{O}(1 + k)$ | $\mathcal{O}(m + k)$ | $\Theta(1)$ |
| **Árbol N-ario** | `src/arbol_cinematico.py` | `actualizar_topologia` (preorden) | $\Theta(V)$ | $\Theta(V)$ | $\mathcal{O}(h)$ |
| **Árbol N-ario** | `src/arbol_cinematico.py` | `generar_reporte_por_niveles` (BFS) | $\Theta(V)$ | $\Theta(V)$ | $\Theta(V)$ |
| **Doble Búfer 3D** | `src/visor_protesis_3d.py` | `producir_frame` / *pointer swap* | $\Theta(V)$ / $\Theta(1)$ | $\Theta(V)$ / $\Theta(1)$ | $\Theta(V)$ |

---

## Instalación y Configuración (Python 3.10+)

```bash
git clone [https://github.com/byepesg/DS-262.git](https://github.com/byepesg/DS-262.git)
cd DS-262/DS4/teams/team-05/projects