// Esquema de MongoDB para AEGIS. Lo ejecuta init/01-init.sh (lee la contrasena de APP_PASS).
const NOMBRES_ROL = ["analista", "administrador"];

// ---------- colecciones con validacion (campos en espanol, ver docs/CONTRATO_IDS.md) ----------
db.createCollection("users", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["usuario", "hash_password", "rol", "fecha"],
    additionalProperties: false,
    properties: {
      _id: {},
      usuario: { bsonType: "string", minLength: 3, maxLength: 64 },
      hash_password: { bsonType: "string" },          // Argon2
      rol: { enum: NOMBRES_ROL },
      fecha: { bsonType: "date" }
    }
  }}
});
db.users.createIndex({ usuario: 1 }, { unique: true });

db.createCollection("alerts", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["wazuh_finding_id", "estado", "fecha"],
    properties: {
      wazuh_finding_id: { bsonType: "string" },        // evita procesar dos veces el mismo finding
      technique_id: { bsonType: "string", pattern: "^T[0-9]{4}(\\.[0-9]{3})?$" },
      cve_ids: { bsonType: "array", items: { bsonType: "string", pattern: "^CVE-[0-9]{4}-[0-9]{4,}$" } },
      puntaje: { bsonType: ["double", "int"], minimum: 0, maximum: 100 },
      estado: { enum: ["nueva", "en_analisis", "analizada", "descartada"] },
      fecha: { bsonType: "date" }
    }
  }}
});
db.alerts.createIndex({ wazuh_finding_id: 1 }, { unique: true });
db.alerts.createIndex({ estado: 1, fecha: -1 });

db.createCollection("conversations", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["usuario_id", "mensajes", "fecha"],
    properties: {
      usuario_id: { bsonType: "objectId" },
      mensajes: { bsonType: "array", items: {            // embebidos: siempre se leen juntos
        bsonType: "object",
        required: ["rol", "contenido", "fecha"],
        properties: {
          rol: { enum: ["usuario", "asistente"] },
          contenido: { bsonType: "string" },
          fuentes: { bsonType: "array", items: { bsonType: "string" } },  // entity_id citados
          fecha: { bsonType: "date" }
        }
      }},
      fecha: { bsonType: "date" }
    }
  }}
});
db.conversations.createIndex({ usuario_id: 1, fecha: -1 });

db.createCollection("audit_logs", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["accion", "bloqueado", "fecha"],
    properties: {
      usuario_id: { bsonType: "objectId" },
      accion: { bsonType: "string" },
      bloqueado: { bsonType: "bool" },
      detalle: { bsonType: "string" },
      fecha: { bsonType: "date" }
    }
  }}
});
db.audit_logs.createIndex({ fecha: 1 }, { expireAfterSeconds: 60 * 60 * 24 * 90 });  // TTL 90 dias

db.createCollection("incident_cases", {
  validator: { $jsonSchema: {
    bsonType: "object",
    required: ["incidente_id", "resultado", "cerrado", "rasgos"],
    properties: {
      incidente_id: { bsonType: "string" },
      resultado: { enum: ["falso_positivo", "confirmado", "mitigado"] },
      nota: { bsonType: "string", maxLength: 500 },
      rasgos: { bsonType: "array", items: { bsonType: "string" } },   // foto de los rasgos al cerrar (ver app/similares.py)
      cerrado: { bsonType: "date" }
    }
  }}
});
db.incident_cases.createIndex({ incidente_id: 1 }, { unique: true });

// ---------- rol de minimo privilegio: audit_logs es de solo insercion ----------
const crud = ["find", "insert", "update", "remove"];
db.createRole({
  role: "aegis_app_rol",
  roles: [],
  privileges: [
    { resource: { db: "aegis", collection: "users" },         actions: crud },
    { resource: { db: "aegis", collection: "alerts" },        actions: crud },
    { resource: { db: "aegis", collection: "conversations" }, actions: crud },
    { resource: { db: "aegis", collection: "incident_cases" }, actions: crud },
    { resource: { db: "aegis", collection: "rasgos_df" },      actions: crud },     // frecuencia de cada rasgo (IDF global de la memoria de incidentes)
    { resource: { db: "aegis", collection: "audit_logs" },    actions: ["find", "insert"] }
  ]
});
db.createUser({ user: "aegis_app", pwd: process.env.APP_PASS, roles: ["aegis_app_rol"] });
print("AEGIS: Mongo inicializado");
