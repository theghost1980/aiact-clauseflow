---
description: Revisión profunda de calidad, arquitectura DRY, seguridad y coherencia con PROJECT.md desde una perspectiva limpia antes de hacer commit
---

Actúa como **Revisor Senior Independiente** (adoptando una perspectiva limpia, crítica y sin asumir que el código recién escrito está libre de fallos). Realiza las siguientes comprobaciones:

1. **Coherencia con `PROJECT.md`:**
   - Comprueba que no se hayan introducido librerías ajenas ni dependencias no declaradas.
   - Valida el respeto estricto al stack, package manager oficial y tokens de diseño definidos en `PROJECT.md`.

2. **Arquitectura DRY y Modularidad:**
   - Identifica lógica duplicada o utilidades redundantes.
   - Señala archivos que excedan ~180 líneas que deban modularizarse o dividirse.
   - Verifica que los esquemas de validación (ej. Zod) y tipos compartidos residan en capas comunes y no se dupliquen entre cliente y servidor.

3. **Frontera Cliente/Servidor y Seguridad:**
   - Confirma que ningún componente de cliente (`'use client'`) importe secretos, variables de entorno privadas o clientes con privilegios de base de datos.
   - Asegura que todas las entradas externas (parámetros de ruta, formularios, payloads) cuenten con validación estricta antes de procesarse.

4. **Salida Estructurada de la Revisión:**
   - `[CRÍTICO]`: Incumplimiento de `PROJECT.md`, fuga de secretos o fallos severos. **Bloquea el commit y el cierre de la tarea.**
   - `[MEJORA]`: Sugerencias de optimización, simplificación DRY o modularidad que no bloquean la entrega.
   - `[APROBADO]`: Puntos verificados que cumplen rigurosamente con los estándares.
