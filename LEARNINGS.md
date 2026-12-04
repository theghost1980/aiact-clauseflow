# LEARNINGS.md — Registro de Aprendizaje Continuo ("Instincts")

> **Propósito:** Documentar trampas de entorno (OS/PowerShell/SSR/DB), bugs complejos o decisiones técnicas críticas resueltas durante el desarrollo.
> **Regla de oro:** Máximo 3 líneas por lección, concisa y directamente accionable, para persistir el conocimiento entre sesiones limpias y alimentar el Harness central (`Current-Using`).

---

## 1. Entorno & Herramientas
- **PowerShell / Sandbox en Windows:** Los accesos o comandos a directorios fuera del workspace (ej. sincronizaciones upstream) requieren elevación explícita (`BypassSandbox: true`), mientras que las tareas locales permanecen en sandbox estándar.
- **Harness `guard-bash`:** detecta el package manager leyendo `PROJECT.md` (soporta pnpm/npm/yarn/bun/uv); si falta `PROJECT.md` cae a `pnpm`. Añadidos guardrails de borrado destructivo y `curl|sh`/`iwr|iex`.

## 2. Arquitectura & Stack
- **FastAPI 0.165 + OpenTelemetry:** la telemetría nativa está activa por defecto y rompe con `opentelemetry-api` 1.46 (`TypeError: get_logger() takes 1 positional argument`). Si no se usa, desactivar: `FastAPI(telemetry={"tracing": False, "metrics": False, "logs": False})`.
