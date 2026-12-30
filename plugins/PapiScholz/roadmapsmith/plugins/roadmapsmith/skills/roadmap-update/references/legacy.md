# Residuos del CLI pre-v1 (roadmap-update)

Cargar este archivo SOLO si el ROADMAP.md contiene `<!-- rs:managed:start -->` o bullets con `⚠️ ... no implementation evidence found ... roadmapsmith update`. Son residuos del CLI `roadmapsmith` (npm pre-v1.0, hoy archivado en el tag `v1.4.0` del repo, https://github.com/PapiScholz/roadmapsmith/tree/v1.4.0/legacy). El skill los **preserva** por compatibilidad pero **no los emite** en tasks nuevas, y **nunca** los borra ni modifica sin diff visible + OK del user.

Los markers `<!-- rs:task=... -->` y el bloque `<!-- rs:managed:start -->` ... `<!-- rs:managed:end -->` vienen de ese CLI. Si un bullet trae un warning con `roadmapsmith update --task <id>`, lo generó el CLI viejo; el skill actual no lo produce.

## A. Managed block basura

Si hay un bloque `<!-- rs:managed:start -->` ... `<!-- rs:managed:end -->`, evaluar si es boilerplate genérico. Contar las tasks del bloque que:

- contengan (case-insensitive) `"Stabilize <X> baseline"` / `"project baseline"`, `"Document measurable"` / `"north star metrics"`, `"Add automated test harness for <Language>"`, o `"Document <X> public API"` / `"Add test coverage for <X>"` sin nombre específico de módulo; o
- sean "vagas" según la definición del Step 5 de `SKILL.md` (verbo genérico + sustantivo global, sin sujeto específico).

Si **>50%** de las tasks del bloque matchean, agregar este WARNING al reporte:

```
MANAGED BLOCK STALE: el bloque <!-- rs:managed --> parece boilerplate legacy
del generator pre-v1.0. Considerá:
  (a) Borrar el bloque completo y dejar solo la parte human-authored, o
  (b) Reescribir las tasks a mano (el generator ya no se distribuye).
No modifico el managed block automáticamente.
```

Cero acción automática: el skill nunca borra el bloque. Solo avisa.

## B. Warnings legacy del CLI

Buscar líneas que matcheen `/⚠️.*no implementation evidence found.*roadmapsmith update/`. Cada match va a WARNINGS con esta acción:

```
Bullet legacy del CLI roadmapsmith pre-v1.0 detectado en línea NN.
El skill ya evalúa evidence en cada corrida — este bullet es ruido.
Sugerido: (a) eliminar el bullet, (b) reemplazarlo por Evidence: line humana,
o (c) marcarlo como task de evaluación explícita si el objetivo es rastrear
algo que aún no tiene código.
```

El skill NUNCA borra estos bullets automático — solo warnea.
