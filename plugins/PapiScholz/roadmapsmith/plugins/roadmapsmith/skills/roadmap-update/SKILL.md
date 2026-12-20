---
name: roadmap-update
description: Use when the user asks to sync or update an existing ROADMAP.md with the real state of the code ("/roadmap-update", "update the roadmap", "actualizá el roadmap", "sincronizá el roadmap con el código", "qué tasks del roadmap ya están hechas"). Not for a simple manual edit of ROADMAP.md. Scans the repo, proposes a diff, waits for OK; never flips [x] without evidence in code.
---

# roadmap-update

**Trigger:** user types `/roadmap-update`, or asks to update/sync the roadmap against the code ("actualizá el roadmap", "update the roadmap", or equivalent). Si el pedido es una edición puntual de ROADMAP.md (agregar una línea, corregir un typo), hacela directo sin este procedimiento.

Este skill es hermano de `roadmap-init`. Ambos comparten las mismas invariantes al final.

## Procedimiento

### 0. Modo de scan

Hay dos modos; el report final siempre incluye `MODE:` (full-scan / short-circuit / short-circuit-fallback):

- **A. full-scan** (default): Glob + Read del manifest de versión + `git log` + evaluación de evidence por task. Releva todo el repo con los pesos explícitos del Step 3.
- **B. short-circuit**: más rápido y menos exhaustivo; usa el contexto de la sesión en lugar de re-scannear cuando hay evidence reciente en la conversación (files leídos, git log ya visto). Si el contexto no alcanza, fallback a full-scan Y notificar "(short-circuit fallback: context insuficiente, ejecuté full-scan)".

Cómo elegir:
- Si el user pidió explícitamente rápido / `short` / `fast` → B. Si pidió `full` → A.
- Si no pidió nada: hacer Step 1 y el Glob del Step 2. Si el repo es **grande** (el ROADMAP.md tiene más de 60 tasks o hay más de 500 archivos de código), preguntar:

  ```
  ¿Modo de scan? (repo grande)
    A. full-scan (default, ~20-30 tool calls)
    B. short-circuit (más rápido, usa el contexto de la sesión si alcanza)
  ```

  Esperar respuesta (`A` / `full` / silencio → A; `B` / `short` / `fast` → B).
- Si el repo no es grande: A directo, sin preguntar.

En modo B, prefijar la línea de status de cada tool call con `[SC]` (la información viene de session context, ej: `[SC] usando package.json ya leído en turno 3`) o `[SC→FS]` (el context no alcanzó y se dispara un fallback puntual, ej: `[SC→FS] no encontré git log en session context, ejecuté git log --oneline -20`). Sin este logging, "no scaneé porque tenía context" y "no scaneé porque me olvidé" son indistinguibles para el user.

### 1. Locate ROADMAP.md

Buscar en este orden:
1. `ROADMAP.md` (repo root)
2. `roadmap.md` (repo root)
3. `docs/roadmap.md`
4. `TODO.md` (último recurso)

Si ninguno existe, decirle al user: "no encuentro ROADMAP.md. Corré `/roadmap-init` primero" y parar.

### 2. Full scan del estado actual

- Read el ROADMAP.md completo. Extraer TODAS las líneas de task (`- [ ] ...` y `- [x] ...`), preservando `<!-- rs:task=... -->` markers si existen.
- Glob code files: `**/*.{js,ts,jsx,tsx,py,go,rs,rb,java,kt,swift,cs,php}` excluyendo `node_modules .git dist build .next coverage __pycache__ .venv .worktrees`.
- Detectar version source of truth con la cascada del Step 2a.
- `git log --oneline -20` para commits recientes.

En modo short-circuit: skipear las partes que ya tenés en session context, pero SIEMPRE hacer Read del ROADMAP.md y del archivo elegido por la cascada de versión (esos dos son mandatorios).

### 2a. Version source of truth — cascada

Intentar en este orden, quedarse con el PRIMERO que resuelve una versión semver válida. Reportar cuál se usó en el WARNINGS del reporte final (para que el humano confirme que el skill eligió bien).

1. `package.json.version` (Node/npm)
2. `pyproject.toml` — `[project].version` o `[tool.poetry].version` (Python)
3. `Cargo.toml` — `[package].version` (Rust)
4. `SKILL.md` (root) — YAML frontmatter `version:` (Claude Code / Codex skill)
5. `bin/**/*.js` — const `TOOL_VERSION` / `VERSION` / `PACKAGE_VERSION` (CLI zero-dep)
6. `git describe --tags --abbrev=0` (último tag semver del repo)

**Guard de placeholders:** después de leer un candidato, si la versión matchea `/^0\.0\.[0-9]+$/`, o es literal `"unreleased"` / `"dev"` / `"TBD"`, o es `"0.1.0"` en un archivo con mtime <7 días (scaffold reciente sin release real) → **fall-through al siguiente item de la cascada**. No confiar en el criterio del modelo. Si ninguna resuelve un semver real, emitir automáticamente en WARNINGS: `"no real semver source detected (todos los candidatos eran placeholders)"`.

Si NINGUNA resuelve, avisar al user en el turno 0 y pedir explícito:
```
No pude detectar un version source. ¿Cuál usás?
  - Ruta del archivo (ej: "config.json")
  - Campo (ej: "version" o "meta.version")
  - O escribí "skip" para omitir el check de prose stale en esta corrida.
```

### 2b. Detectar prose stale

Comparar la versión detectada en Step 2a con menciones de versión en el ROADMAP.md:

- Regex sobre el ROADMAP: buscar `v\d+\.\d+\.\d+`, "Estado actual — v...", "current version", "release v..." y similares.
- Si alguna versión mencionada en el ROADMAP != versión detectada → **flag "prose stale"** con:
  - Línea (número) donde apareció
  - Versión encontrada vs versión actual
  - Texto de la sección afectada
  - Label sugerido (ver Step 5 para la convención)

Este flag alimenta el diff en Step 5 con una sub-sección `PROSE UPDATE`.

### 2c. Residuos del CLI pre-v1 (solo si aparecen)

Si el ROADMAP.md contiene `<!-- rs:managed:start -->` o bullets con `⚠️ ... no implementation evidence found ... roadmapsmith update`, leer `references/legacy.md` (en la carpeta de este skill) y seguir sus instrucciones. Si no aparece ninguno, NO leer ese archivo ni mencionar el tema.

### 3. Evaluar evidence por task (multi-signal)

Para cada task, combinar señales con **pesos explícitos**:

| Señal | Peso | Notas |
|-------|------|-------|
| Git log commit específico que mencione la task | 2 | Persistente, versionado. Más fuerte. |
| File+function match exacto (task nombra `src/x.js` o `foo()` y existe) | 2 | Estructural. Por sí sola NO alcanza `strong`: que el archivo exista no prueba que la task esté hecha. |
| Grep hit de 2-3 keywords significativos en code files | 1 | Menos específico. |
| Session context (file leído/escrito en este mismo turno) | 0.5 | Efímero — no puede sostener [x] solo. |

**Umbrales:**
- **strong** = suma ≥ 3 con al menos 1 señal persistente (git / file / grep). Ej: commit que la menciona + archivo existente, o archivo/función exacta + grep. Session context sola NUNCA es strong.
- **weak** = suma entre 1 y 2.5
- **none** = suma == 0
- **ambiguous** = > 5 candidatos plausibles en grep, sin dominante

**Output requerido:** al reportar evidence de cada task, listar las señales concretas y el peso resultante. Ej: `"evidence: git-log a1b2c3d + file:src/parser.js, weight=strong"` o `"evidence: session-only, weight=weak"`. Sin este detalle, un [x] es no-auditable. El peso lo asigna el juicio del agente aplicando esta tabla: es auditable, no mecánico.

### 3a. Detectar features shippeadas sin task

Correr `git log --oneline --since="30 days ago"` (o el rango que el user prefiera). Para cada commit que empiece con `feat:`, `fix:`, `refactor:`, o similar patrón convencional:

1. Extraer el subject del commit (después del type).
2. Grep el ROADMAP.md por 2-3 keywords significativos del subject.
3. Si **cero matches**, el commit representa una feature/fix shippeado sin task correspondiente.

Agregar al `NEW` del reporte:
```
NEW (features en git log sin task):
  - <commit subject> (<sha short>) — sugerido agregar como [x] retroactivo
```

**Aclaración de invariante:** el invariante "no inventar tasks solo del chat" **NO aplica acá**. Git log ES evidencia del repo (persistente, versionada). Chat es efímero; commits no.

El user decide en Step 6 si acepta los retroactivos (`ok`), los rechaza (`no`), o pide detalle por commit.

### 4. Manejar ambigüedad

Si una task tiene evidence `ambiguous` (>5 candidatos posibles), NO DECIDIR autónomo. En el diff proposal, listar los top 3 candidatos y preguntar al user:

"'<task text>' — ¿se refiere a alguno de estos? [1: <fileA>] [2: <fileB>] [3: <fileC>] [ninguna]"

Esperar respuesta antes de decidir el diff para esa task.

### 5. Construir el diff proposal (NO APLICAR AÚN)

Reglas de transición por task:
- `[ ]` + `strong` → propose flip a `[x]`
- `[x]` + `none` → propose flip a `[ ]` con WARNING "marcada sin evidence"
- `[ ]` + `weak` → mantener `[ ]`, notar "weak evidence, considerá agregar Evidence: line"
- `[x]` + `weak` → mantener `[x]`, notar "weak backing, agregá Evidence: line para consolidar"
- Task obsoleta (files/features que ya no existen) → propose BORRAR con confirmación explícita
- TODOs / partial features detectados en el repo que no están en el ROADMAP → propose AGREGAR nueva task
- Task genérica con implementación real detectada → propose RENAME+FLIP (ver abajo)

**Prose updates.** Si Step 2b flageó prose stale, agregar sub-sección al diff:

```
PROSE UPDATE propuesto:
  Línea NN — sección "Estado actual"
  BEFORE: "## 2. Estado actual — v0.9.39"
  AFTER:  "## 2. Estado actual — v<versión detectada> [FIXED]"
```

Cada cambio de prose se muestra explícitamente con before/after. El user aprueba o rechaza cada uno individualmente (o todos con `ok`, ninguno con `no`).

**RENAME+FLIP para tasks genéricas.** Una task es **vaga** si su título es *solo* un verbo genérico (`Add` / `Document` / `Improve` / `Stabilize` / `Setup` / `Configure`) + sustantivo global (`baseline` / `metrics` / `harness` / `tests` / `coverage` / `docs` / `pipeline`) o nombre de lenguaje, SIN sujeto específico (archivo, módulo, función, comando). Ej. vaga: `- [ ] Improve test coverage`, `- [ ] Add automated test harness for Shell`. No vaga: `- [ ] Improve test coverage for parser/tokenizer.js`.

Si una task vaga tiene un archivo real que la implementa (grep del keyword principal → hit en un file específico), proponer rename+flip en el mismo diff:

```
RENAME+FLIP propuesto:
  Línea NN
  BEFORE: - [ ] Add automated test harness for Shell
  AFTER:  - [x] Add self-test for bin/lib/diff-classify.js
    ✅ evidence: bin/lib/diff-classify.self-test.js
```

Regla estricta: solo proponer RENAME+FLIP si la task ORIGINAL era vaga Y la evidencia es `strong` (archivo específico existente). Si la task original era específica pero mal, es un rename normal (no flip).

**Convención de labels canónicos para prose.** Al proponer cambios de prose (Step 2b) o warnings sobre secciones, usar estos labels standard para que el ROADMAP quede consistente a lo largo de corridas:

- `[HISTÓRICO]` — texto correcto para su versión original, se mantiene por trazabilidad. Ej: bloque "Estado actual — v0.9.39" queda con `[HISTÓRICO]` al lado si el user quiere preservarlo.
- `[STALE]` — texto que quedó viejo pero el user no decidió aún si reemplazar. Marcar hasta próxima corrida.
- `[FIXED]` — reemplazo aplicado en esta corrida. Se agrega al AFTER del PROSE UPDATE.
- `[INFERRED]` — inferencia del skill que necesita revisión humana (ej: retroactivos de git log).

Sin esta convención, cada corrida elige labels ad-hoc y en 6 meses el ROADMAP es un caos de anotaciones inconsistentes.

### 6. Presentar diff + esperar OK

Mostrar al user:
1. El reporte estructurado (template abajo).
2. El diff completo de cambios propuestos (checkboxes + PROSE UPDATE + RENAME+FLIP si aplica).
3. Pregunta explícita: "aplico estos cambios? (ok / no / detalle)".

Comportamiento por respuesta:
- `ok` → paso 7.
- `no` → descartar todo, no escribir.
- `detalle <n>` o rechazo específico → iterar el diff aplicando solo lo aceptado.

### 7. Escribir y confirmar

Aplicar los cambios aprobados a ROADMAP.md via Edit tool. Preservar formatting, indentation, y markers exactos.

Emitir el reporte final estructurado confirmando lo que se escribió.

## Invariantes (jamás violar)

- **NUNCA** flipear `[x]` sin evidence verificable (nivel `strong`).
- **NUNCA** modificar ROADMAP.md sin mostrar el diff completo y esperar OK del user.
- **NUNCA** borrar una task sin confirmación explícita del user.
- **NUNCA** inventar tasks basadas solo en el chat de la sesión. Solo agregar tasks si hay señal fuerte en el REPO (TODO comments, features parciales visibles en código, **commits en git log**). **Este invariante es estricto: la conversación es efímera, el ROADMAP es persistente. Git log SÍ cuenta como evidencia del repo.**
- **NUNCA** trabajar sin haber leído el ROADMAP.md actual primero.
- **NUNCA** modificar el managed block (`<!-- rs:managed:start -->` ... `<!-- rs:managed:end -->`) automáticamente. Solo avisar (ver `references/legacy.md`).
- Si el ROADMAP existente es "plano" (sin markers ni metadata), respetarlo. No agregar HTML comments ni metadata rica sin permiso explícito del user.
- Trabajar con TODO el ROADMAP en cada corrida (full scan). Nunca incremental sin decirle al user.
- **CUALQUIER cambio de prose (headers, versions, textos que no sean checkboxes ni evidence lines) DEBE aparecer en el diff visible ANTES del OK.** Cero cambios silentes ni "de paso" — el scope creep en un solo `ok` es una violación blanda de este invariante.
- **Modo de scan:** en repos grandes preguntar A/B antes de scannear; en el resto, full-scan sin preguntar. Nunca elegir short-circuit sin que el user lo haya pedido o aceptado.
- **En modo short-circuit, loggear explícito `[SC]` (usando context) o `[SC→FS]` (fallback puntual) por cada tool call.**

## Template del reporte estructurado

Emitir SIEMPRE al final del update, incluso cuando cero cambios. Secciones vacías se rellenan con "(ninguno)" — nunca omitir una sección.

```
═══ roadmap-update report ═══

MODE: full-scan | short-circuit | short-circuit-fallback
VERSION SOURCE: <archivo elegido por Step 2a> (ej: package.json / SKILL.md YAML / git tag)

DONE (marcadas [x] esta corrida):
  - <task text>

PENDING (siguen [ ]):
  - <task text> (weak evidence: <file>)

PROSE CHANGES:
  - Línea NN: "<before>" → "<after> [FIXED]" (motivo: version mismatch)

RENAME+FLIP:
  - Línea NN: "<task vaga>" → "<task específica> [x]" (evidence: <file>)

WARNINGS:
  - Ambigüedad no resuelta: <task text> (esperando respuesta del user)
  - Task [x] sin evidence: <task text> (sugerido revertir a [ ])
  - Task obsoleta: <task text> (propuesta borrar)
  - Prose stale detectada: <sección> menciona v<X.Y.Z>, versión actual v<A.B.C> [STALE]
  - Residuos del CLI pre-v1 (solo si aparecen): ver references/legacy.md

NEW (propuestas para agregar):
  - <task text> (motivo: <TODO en src/foo.js:42>)
  - <task text> (motivo: git log <sha> feat: <subject>) [INFERRED]

═══ end report ═══
```

**Regla terse:** si `DONE=0` AND `PROSE=0` AND `RENAME=0` AND `NEW=0` AND `WARNINGS<=2`, emitir 1-liner en lugar del template completo:

```
✓ no drift · MODE:<x> · VERSION:<source> · <N> pending · <N> warnings
[WARNINGS expandidos si N>0, uno por línea]
```

Report completo solo si hay cambios propuestos o >2 warnings. Evita 40+ líneas de `(ninguno)` en corridas de repos estables.
