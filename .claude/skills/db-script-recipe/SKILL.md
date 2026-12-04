---
name: db-script-recipe
description: Ejecución segura de scripts administrativos contra base de datos sin leer .env en el contexto de la IA.
---

# Receta Segura para Scripts de Base de Datos

1. Nunca leas `.env` ni `.env.local` para copiar credenciales.
2. Ejecuta scripts puntuales inyectando variables directamente desde Node 20+:
   ```powershell
   node --env-file=.env.local scripts/nombre-script.mjs
   ```
3. Todo script de escritura debe ser **idempotente** (`upsert` o verificación previa) y nunca ejecutar `DROP`, `TRUNCATE` ni `DELETE` masivos.
