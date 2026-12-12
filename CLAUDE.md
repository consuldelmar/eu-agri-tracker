# Notas para Claude · EU Agri Tracker

Léelas antes de tocar nada. El README explica qué hace la web; aquí están las decisiones y lo aprendido.

## Qué es y para quién

- Web estática (GitHub Pages) que sigue los expedientes de la UE con AGRI, PECH y REGI (y el MFF), para un
  técnico de relaciones exteriores del DARP (Generalitat). Interfaz y textos en **castellano**.
- Todo corre en GitHub Actions (`update.yml`), sin servidor ni coste. El dueño quiere que funcione solo:
  **no añadas nada que necesite a Claude cada día** ni gaste tokens de forma recurrente.
- Solo datos públicos de la UE. Nunca documentos ni sistemas internos de la Generalitat (se lo ha
  prometido a su departamento).

## Decisiones del dueño (no las deshagas)

- Avisos por **issues de GitHub** con la etiqueta `follow` (GitHub los manda por correo). El envío por Gmail
  desde Actions falló (cuenta nueva sin teléfono); no lo reintentes.
- La lista de expedientes seguidos es **una sola, compartida y pública** (cualquiera con cuenta de GitHub
  puede añadir). Es intencionado y hay que decirlo así, no disimularlo.
- Tres niveles de cambio: importante (aviso inmediato), normal y trámite menor (resumen semanal).
- No quiere funciones tipo «ghost days» de eutrace.dk.
- Valora la honestidad: no digas que algo funciona sin haberlo comprobado.

## Fuentes y bloqueos

- Funcionan: API Open Data del PE, Cellar/EUR-Lex (API), RSS y registro de documentos del Consejo
  (se leen las primeras páginas de los PDF para encontrar el número de expediente).
- Bloquean la lectura automática: europarl.europa.eu (Legislative Train, páginas de comisiones), páginas
  web de EUR-Lex y del Consejo. Los enlaces sirven para personas, no para el robot.
- Las votaciones en comisión no están en datos abiertos.
- Expedientes «solo Consejo» (posibilidades de pesca, art. 43.3 TFUE…): entran cuando un documento del
  Consejo cita su número.

## Código

- `tracker/run.py` orquesta: `ep.py` (PE), `council.py` (Consejo), `plenary.py` (plenos), `changes.py`
  (comparar), `progress.py` (etapas «Dónde está»), `notify.py` (issues), `site.py` (web), `parte.py`
  (resumen para El Parte: `_site/parte.md` y `_site/data/parte.json`).
- Ajustes del dueño en `config.yml` (etiquetas, `also_track`, `follow`…).
- Datos guardados en `data/` (se hace commit en cada ejecución: eso mantiene vivas las tareas programadas,
  que GitHub desactiva tras 60 días sin actividad).

## Lo aprendido con Actions

- Versiones actuales: `actions/checkout@v6`, `setup-python@v6`, `configure-pages@v6`,
  `upload-pages-artifact@v5`, `deploy-pages@v5` (las v4 avisan de Node 20).
- `checkout` con `ref: main` y guardado con `git pull --rebase -X theirs` con reintentos: evita que una
  ejecución en cola trabaje con datos viejos o falle al subir.
- Disparar con `issues: [opened, reopened]` (no `labeled`) para no ejecutar dos veces.

## Problemas conocidos

- Los datos del PE a veces llegan sin el grupo político de un ponente. Arreglado (12/12/2026): `changes.py`
  compara a los ponentes por persona y comisión, no por grupo, y conserva el último grupo conocido; un
  cambio real de grupo sale como trámite menor («cambia de grupo»).

## Cómo probar

```bash
pip install -r requirements.txt
python3 -c "from tracker import parte"     # comprobación rápida de sintaxis
```
La ejecución completa necesita red hacia las fuentes de la UE: pruébala con Actions → Update tracker →
Run workflow y mira el registro (`gh api repos/consuldelmar/eu-agri-tracker/actions/runs`).
