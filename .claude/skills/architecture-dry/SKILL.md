---
name: architecture-dry
description: Principios DRY, auditoría previa de paquetes externos (Build vs. Install), validación única con Zod y frontera cliente/servidor.
---

# Arquitectura DRY & Auditoría de Dependencias

1. **Auditar antes de instalar (Regla de Oro):**
   - Antes de añadir cualquier dependencia externa (`pnpm add` / `npm install`), evalúa:
     1. ¿Tiene vulnerabilidades conocidas (CVE), mantenimiento activo y buen soporte TypeScript?
     2. ¿Realmente aporta valor frente a escribir una utilidad propia de 30-60 líneas?
   - **Preferencia por código propio:** Para componentes UI a medida, animaciones Canvas, clientes HTTP/REST simples (ej. `fetch` tipado hacia una API) o formateadores de fecha/moneda, **constrúyelos a mano** en `src/lib/` o `src/components/` en lugar de inflar `node_modules`.
   - Si surge duda o contradicción con `PROJECT.md`, **detente y consulta al Human Dev**.

2. **Single Source of Truth (DRY):**
   - Cada entidad del dominio define su schema **Zod** una sola vez en `src/lib/validations/` y exporta su tipo inferido (`z.infer<typeof Schema>`) para formularios cliente y Server Actions / API Routes.

3. **Frontera Cliente / Servidor:**
   - Variables sin prefijo público y clientes con privilegios administrativos viven exclusivamente en módulos `server-only`.
