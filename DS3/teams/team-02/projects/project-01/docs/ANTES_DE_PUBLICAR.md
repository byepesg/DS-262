# Lista antes de hacer público el repositorio

Este repo hoy es **privado**. Antes de cambiarlo a público, revisar cada punto (un repo público se copia y se indexa, y borrar después no lo quita):

1. **El historial de git conserva lo que ya se borró.** Quitar una frase del archivo no la quita de los commits viejos. Para publicar sin datos personales, crear un repositorio nuevo con un solo commit limpio (o reescribir el historial) en vez de solo cambiar la visibilidad.
2. **Datos personales y de terceros:** nombres reales, usuarios de GitHub, universidad, empresa, ciudad. Buscar: `grep -rInEi 'nombre|usuario|universidad|empresa' .` con los términos propios.
3. **Rutas de tu máquina:** `/home/<usuario>/...` en `integraciones/wazuh-docker/` (`desplegar.sh`, `docker-compose.override.yml`).
4. **Secretos:** `secrets/`, `data/` y los pesos siguen en `.gitignore`; confirmar que nunca se subieron (`git log --all -- secrets data`).
5. **Capturas** en `docs/capturas/`: ver que no muestren datos reales.
6. **Datos de entrenamiento** en `colab/`: confirmar que no incluyen texto privado y que se pueden redistribuir (algunos vienen de corpus con licencia).
7. **Código y datos de otras personas** (el grafo de Neo4j es de otra persona): pedir permiso antes de publicarlo.
8. **Licencia:** elegir una antes de publicar (sin licencia, nadie puede reutilizarlo legalmente).
