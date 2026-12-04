---
name: numeric-integrity
description: Verificación de invariantes numéricos en cálculos monetarios, tasas de cambio y disponibilidad horaria.
---

# Integridad Numérica & Horaria

1. **Dinero y Tasas:** Evita aritmética flotante sin redondeo explícito; almacena o valida montos con precisión decimal controlada y registra siempre la moneda (`USD`, `EUR`, `VES`) junto al importe.
2. **Fechas y Zonas Horarias:** Persiste marcas de tiempo en **UTC (ISO-8601)** en base de datos y convierte a la zona horaria declarada en `PROJECT.md` únicamente en la capa de presentación.
3. **Solapamiento de Citas:** Antes de confirmar una reserva, verifica siempre en servidor la condición `existing.starts_at < new.ends_at && existing.ends_at > new.starts_at`.
