#!/bin/bash
# Se ejecuta UNA vez, al crear el volumen por primera vez (entrypoint de la imagen oficial).
set -euo pipefail
APP_PASS="$(cat /run/secrets/mongo_app_password)" mongosh --quiet aegis /schema/schema.js
