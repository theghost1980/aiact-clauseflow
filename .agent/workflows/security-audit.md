---
description: Auditoría rápida de seguridad, dependencias y exposición de secretos antes de desplegar
---

1. Verifica que `.gitignore` excluya `.env*`, claves privadas y carpetas de build.
2. Comprueba que ningún componente cliente importe credenciales o claves privadas sin prefijo público.
3. Revisa `package.json` para asegurar que no haya dependencias innecesarias o con vulnerabilidades conocidas.
4. Si el proyecto usa base de datos con RLS o endpoints Cron, verifica políticas de acceso y validación de cabecera `Authorization`.
5. Entrega un informe breve con hallazgos y correcciones sin imprimir valores de entorno.
6. *(Opcional)* Auditoría de configuración del Harness con **ECC AgentShield**:
   - Ejecuta un escaneo temporal sin instalar paquetes permanentes, usando el runner del package manager declarado en `PROJECT.md` (ej. `<pm> dlx ecc-agentshield scan` o `npx ecc-agentshield scan`) para verificar `CLAUDE.md`, `.claude/settings.json`, hooks y reglas.
