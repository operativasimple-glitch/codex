# Clipbot: reglas de cada campaña — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Clipbot copia las «Content requirements» de cada campaña con la sesión del servidor y las enseña en la pestaña Clips, avisando si alguna habla de pagar promoción.

**Architecture:** `parse_detail` saca las reglas a `Detail.rules`, que ya se guarda en `detail_json`. El servidor marca cada regla en `campaign_json` y añade `POST /api/campaigns/{key}/rules`, que llama a `worker.read_rules` en un hilo. `app.js` pinta el desplegable, el aviso y el botón «Leer reglas».

**Tech Stack:** Python 3, FastAPI, SQLite, Playwright (sync), JS sin framework, pytest.

**Spec:** `docs/superpowers/specs/2026-12-15-clipbot-reglas-de-campana-design.md`

## Global Constraints

- La sesión de Content Rewards (`cr_session.json`) no sale del servidor.
- Textos de la app en español, como en el spec: «Reglas de la campaña», «Leer reglas», «Leer otra vez», «Ojo: alguna regla habla de pagar promoción, anuncios o visitas. Léelas antes de pagar a TikTok.», «Ninguna regla habla de promoción pagada. Si vas a pagar, pregunta antes a la campaña.»
- Como máximo 30 reglas de 500 letras.
- Sin migración de base de datos: los detalles antiguos sin `rules` cuentan como «aún no leídas».
- Tests: `cd clipbot && /tmp/claude-0/s/423758852186/scratchpad/venv/bin/python -m pytest -q`.

## Review Focus

1. Detalle guardado antes de este cambio (sin clave `rules`): la tarjeta dice «Aún no he leído las reglas» con «Leer reglas», no «No he encontrado las reglas». → Task 3 (servidor devuelve `rules: None`) y Task 4.
2. Regla que solo pide poner `#ad`: no se marca. → Task 1.
3. Sesión caducada o campaña no apuntada al pulsar «Leer reglas»: error claro y las reglas guardadas no se pisan. → Task 2.
4. Texto de regla con `<b>` o `<script>`: se ve como texto. → Task 4 (h() ya crea nodos de texto; el test lo fija).
5. Página apuntada con «4 rules» delante de las reglas: esa línea no sale como regla. → Task 1.

---

### Task 1: Reglas en `parse_detail`

**Files:**
- Modify: `clipbot/clipbot/detail.py`
- Test: `clipbot/tests/test_detail.py`

**Interfaces:**
- Produces: `Detail.rules: list[str] | None = None`; `talks_about_paying(rule: str) -> bool`.

- [ ] **Step 1: Write the failing tests**

```python
def test_joined_page_rules_skip_count_and_stop_at_next_section():
    text = ("Content requirements\n4 rules\nTag @acme in the caption.\n\nNo paid promotion or boosting.\n"
            "Reference materials\nPodcast ep 12")
    assert parse_detail(text).rules == ["Tag @acme in the caption.", "No paid promotion or boosting."]

def test_locked_or_public_page_has_no_rules():
    assert parse_detail((FIX / "detail_fundingpips.txt").read_text(encoding="utf-8")).rules is None

def test_joined_page_without_rules_section_gives_empty_list():
    assert parse_detail("Acme pays creators $2.00 per 1,000 views.").rules == []

def test_rules_are_capped():
    d = parse_detail("Content requirements\n" + "\n".join("x" * 900 for _ in range(40)) + "\nBrief")
    assert len(d.rules) == 30 and all(len(r) == 500 for r in d.rules)

@pytest.mark.parametrize("rule,flag", [
    ("No paid promotion.", True), ("Do not boost posts", True), ("No Spark Ads", True),
    ("Buying views is banned", True), ("No bots or fake engagement", True),
    ("Use #ad in the caption", False), ("Tag @acme", False)])
def test_talks_about_paying(rule, flag):
    assert talks_about_paying(rule) is flag
```

- [ ] **Step 2: Run to see them fail** — `python -m pytest tests/test_detail.py -q` → FAIL (`rules` / `talks_about_paying` no existen).
- [ ] **Step 3: Implement.** En `parse_detail`: si `d.locked`, `rules = None`; si no, busca la línea «content requirements» (sin mayúsculas), salta una línea que case `^\d+\s+rules?$`, copia las no vacías hasta `_SECTION_END` (añadir `creator requirements` a la lista) o una línea «Visible once you join», corta a 30 × 500; sin apartado → `[]`. `talks_about_paying` usa una regex con límites de palabra para: `paid|promot\w*|boost\w*|ads|advertis\w*|spark|buy\w*|bought|purchas\w*|bots?|botting|botted|fake|artificial\w*|inflat\w*`, sin mayúsculas.
- [ ] **Step 4: Run** `python -m pytest tests/test_detail.py -q` → PASS.
- [ ] **Step 5: Commit** `clipbot: read each campaign's content rules from its page`.

### Task 2: `worker.read_rules`

**Files:**
- Modify: `clipbot/clipbot/worker.py`
- Test: `clipbot/tests/test_worker.py`

**Interfaces:**
- Consumes: `parse_detail` (Task 1).
- Produces: `read_rules(cid: str, store: Store, settings: Settings, fetch_page=None) -> list[str]`; lanza `RulesError(str)` (mensaje para la app) si falta la sesión, si ha caducado o si la página sale bloqueada. Solo guarda el detalle cuando la página no está bloqueada.

- [ ] **Step 1: Write the failing tests**

```python
def test_read_rules_saves_detail_with_rules(tmp_path):  # sesión presente, página JOINED con reglas
    ... assert read_rules(CID, store, s, fetch_page=fake) == ["Tag @acme and use #acme in the caption."]
    ... assert store.get_campaign(CID)["detail"]["rules"] == [...] and fake recibió storage_state=s.session_file

def test_read_rules_needs_session(tmp_path):        # sin cr_session.json → RulesError("Conecta tu cuenta de Content Rewards en Ajustes.")
def test_read_rules_expired_session_keeps_old_detail(tmp_path):  # página con "Sign in" arriba → RulesError que contiene "caducado"; detail sin cambios
def test_read_rules_locked_page_keeps_old_detail(tmp_path):      # FP (bloqueada) → RulesError que contiene "apuntado"; detail sin cambios
```

- [ ] **Step 2: Run** → FAIL (ImportError `read_rules`).
- [ ] **Step 3: Implement.** Saca la comprobación de «sign in» de `process_campaign` a `_signed_out(text: str) -> bool` y úsala en los dos. Mensajes: sin sesión «Conecta tu cuenta de Content Rewards en Ajustes.»; caducada «Tu sesión de Content Rewards ha caducado. Vuelve a conectarla en Ajustes.»; bloqueada «Content Rewards dice que no estás apuntado a esta campaña.» Guarda el HTML en `debug_dir/<short_id>.html`, como `process_campaign`.
- [ ] **Step 4: Run** `python -m pytest tests/test_worker.py -q` → PASS.
- [ ] **Step 5: Commit** `clipbot: read a campaign's rules on demand with the saved session`.

### Task 3: Servidor

**Files:**
- Modify: `clipbot/clipbot/server.py`, `clipbot/clipbot/cli.py` (nada que cambiar si `fetch_page` tiene valor por defecto)
- Test: `clipbot/tests/test_server.py`

**Interfaces:**
- Consumes: `read_rules`, `RulesError` (Task 2), `talks_about_paying` (Task 1).
- Produces: en `campaign_json`, `out["rules"]`: `None` si `detail` es nulo o no tiene lista de reglas; si no, `[{"text": str, "paid": bool}]`. `create_app(..., fetch_page=None)`. `POST /api/campaigns/{key}/rules` → `{"rules": [...]}` con la misma forma; `RulesError` → 400 con su mensaje; clave desconocida → 404.

- [ ] **Step 1: Write the failing tests**

```python
def test_rules_route_reads_and_marks(tmp_path):   # create_app(..., fetch_page=fake) con sesión creada
    assert client.get("/api/clips").json()[0]["rules"] is None
    r = client.post(f"/api/campaigns/{key}/rules")
    assert r.json() == {"rules": [{"text": "Tag @acme.", "paid": False}, {"text": "No paid promotion.", "paid": True}]}
    assert client.get("/api/clips").json()[0]["rules"][1]["paid"] is True

def test_rules_route_reports_missing_session(env):  # 400, detail "Conecta tu cuenta de Content Rewards en Ajustes."; clave "nope" → 404
```

- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** con `await run_in_threadpool(read_rules, row["id"], store, settings, fetch_page)`.
- [ ] **Step 4: Run** `python -m pytest tests/test_server.py -q` → PASS.
- [ ] **Step 5: Commit** `clipbot: rules route and per-rule paid-promotion flag`.

### Task 4: Pestaña Clips

**Files:**
- Modify: `clipbot/clipbot/web/app.js`, `clipbot/clipbot/web/index.html` (estilos)
- Test: `clipbot/tests/test_web.py`

**Interfaces:**
- Consumes: `g.rules` y `POST /api/campaigns/{key}/rules` (Task 3).

- [ ] **Step 1: Write the failing tests** (navegador, fixture `live`):
  - `test_rules_warn_about_paid_promotion`: READY con `Detail(rules=["Tag @fp.", "No paid promotion or <b>boost</b>."])` → el grupo enseña el aviso «Ojo: alguna regla habla de pagar promoción…»; al abrir «Reglas de la campaña» hay 2 reglas, la segunda marcada (`.paid`) y con el texto literal `<b>boost</b>`.
  - `test_rules_quiet_note_when_nothing_about_paying`: reglas sin nada de pagar → sin aviso; dentro, «Ninguna regla habla de promoción pagada…».
  - `test_read_rules_button`: FAILED sin reglas (detalle antiguo) → «Aún no he leído las reglas» y botón «Leer reglas»; con `fetch_page` falso y sesión, al pulsarlo aparecen las reglas. Con `rules=[]` → «No he encontrado las reglas en la página», enlace «Abrir campaña» y botón «Leer otra vez».
- [ ] **Step 2: Run** `python -m pytest tests/test_web.py -q` → FAIL.
- [ ] **Step 3: Implement** `rulesBlock(g)` en `app.js`, llamado desde `clipGroup` debajo de la cabecera y del mensaje: aviso rojo `p.warn` si alguna `paid`; `details.rules > summary` «Reglas de la campaña (N)» + nota + `ol > li` (`.paid` si toca); sin reglas, `p.msg` + botones. El botón usa `busy(…, "Leyendo…", …)` y luego `renderClips()`. Estilos en `index.html` con los colores de `.pill.bad`.
- [ ] **Step 4: Run** `python -m pytest -q` (todo) → PASS.
- [ ] **Step 5: Commit** `clipbot: show each campaign's rules in Clips`; actualizar `clipbot/TRASPASO.md` en el mismo commit; push.
