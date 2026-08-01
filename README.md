# Customer Support MAS

Sistema multiagente de soporte al cliente construido con LangGraph. El proyecto coordina agentes especializados para clasificar solicitudes, recuperar políticas con RAG, consultar órdenes, validar acciones financieras, aplicar controles de seguridad y generar una respuesta final trazable.

La documentación técnica de referencia está en [docs/documentation.pdf](docs/documentation.pdf).

## Demo

<video controls width="100%">
  <source src="docs/video.mov" type="video/quicktime">
  Tu navegador no soporta la reproducción de video MOV.
</video>

Si GitHub no muestra el reproductor en el README, abre el video directamente: [docs/video.mov](docs/video.mov).

## Arquitectura

El flujo principal está definido en `graphs/graph.py` y usa un `StateGraph` con checkpoint en memoria. Cada turno empieza en `main.py`, donde se construye el estado inicial y se invoca `support_graph` con un `thread_id` para trazabilidad.

Componentes principales:

| Componente | Archivo | Responsabilidad |
| --- | --- | --- |
| Intake | `agents/intake.py` | Registra la solicitud del usuario y reinicia campos operativos del turno. |
| Supervisor | `agents/supervisor_agent.py` | Decide la ruta entre triage, RAG, financiero y respuesta. |
| Triage | `agents/triage.py` | Clasifica intención, confianza y necesidad de políticas o acción financiera. |
| RAG | `agents/rag_agent.py` | Recupera políticas desde memoria vectorial ChromaDB. |
| Financiero | `graphs/financial_graph.py` | Coordina razonamiento, crítico, identidad, aprobación, tools, auditoría y observación. |
| Response | `agents/response_agent.py` | Produce o conserva la respuesta final para el cliente. |

## Flujo de ejecución

```text
Usuario
  -> Intake
  -> Supervisor
  -> Triage
  -> RAG, cuando aplica
  -> Financial, cuando aplica
  -> Response
```

El subgrafo financiero ejecuta controles adicionales:

```text
Reason
  -> Critic
  -> Identity
  -> Human Approval
  -> Tool Executor
  -> Audit
  -> Observe
```

## Capacidades

- Clasificación de intenciones como consulta de política, consulta de orden y solicitud de reembolso.
- Recuperación de políticas simuladas: `POL-001` a `POL-005`.
- Tools estrictas para `consultar_orden` y `procesar_reembolso`.
- Validación de identidad antes de operaciones financieras sensibles.
- Human-in-the-Loop antes de procesar reembolsos.
- Auditoría persistente en `logs/audit.jsonl`.
- Trazabilidad por `thread_id`.
- Cliente web local para probar flujos de agentes desde el navegador.

## Datos simulados

El proyecto trae una base de órdenes falsa en `tools/order_tools.py`:

| Orden | Cliente | Estado | Entrega | Elegible para reembolso |
| --- | --- | --- | --- | --- |
| `ORD-1001` | `CLI-001` | `entregado` | `entrega_incompleta` | Si |
| `ORD-1002` | `CLI-002` | `en_transito` | `pendiente` | No |

## Requisitos

- Python 3.14 o compatible con las dependencias instaladas.
- Entorno virtual del proyecto en `path/to/venv`.
- Variable `OPENAI_API_KEY` configurada.
- Opcional: `OPENAI_MODEL`; si no se define, el código usa `gpt-4o`.

Ejemplo de `.env`:

```bash
OPENAI_API_KEY=tu_api_key
OPENAI_MODEL=gpt-4o
```

## Instalación

Si el entorno virtual ya existe:

```bash
source path/to/venv/bin/activate
```

Si necesitas recrearlo:

```bash
python3 -m venv path/to/venv
source path/to/venv/bin/activate
pip install -r requirements.txt
```

## Probar por consola

Ejecuta las pruebas manuales incluidas en `main.py`:

```bash
path/to/venv/bin/python main.py
```

Durante el flujo de reembolso elegible aparecerá una aprobación manual:

```text
approve / reject :
```

Responde `approve` para simular aprobación del operador o `reject` para cancelar la operación.

También puedes invocar un turno desde Python:

```python
from main import run_turn

result = run_turn(
    user_input="Consulta la orden ORD-1001. Mi identificador es CLI-001.",
    thread_id="demo-orden-001",
    operator="admin",
)

print(result["final_response"])
```

## Arrancar el client web

El cliente está en `client/` y no requiere dependencias adicionales como FastAPI o React. Usa `http.server` de Python y llama directamente a `run_turn(...)` dentro del mismo proceso.

Desde la raíz del proyecto:

```bash
path/to/venv/bin/python client/server.py --port 8080
```

Abre:

```text
http://127.0.0.1:8080
```

La interfaz permite:

- Enviar mensajes al sistema multiagente.
- Definir `thread_id` y operador.
- Activar `auto_approve` para que los reembolsos no queden esperando input de consola.
- Ver ruta de agentes, intención, confianza, herramienta usada, seguridad, auditoría, estado JSON y logs de consola.

## Probar el client por HTTP

Health check:

```bash
curl -s http://127.0.0.1:8080/api/health
```

Consulta de orden:

```bash
curl -s -X POST http://127.0.0.1:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "Consulta la orden ORD-1001. Mi identificador es CLI-001.",
    "thread_id": "web-demo-001",
    "operator": "web-operator",
    "auto_approve": false
  }'
```

Reembolso elegible con aprobación automática:

```bash
curl -s -X POST http://127.0.0.1:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "Registra una solicitud de reembolso por pedido incompleto para ORD-1001, cliente CLI-001, por 40 USD.",
    "thread_id": "web-refund-001",
    "operator": "web-operator",
    "auto_approve": true
  }'
```

Reembolso no elegible:

```bash
curl -s -X POST http://127.0.0.1:8080/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "Registra un reembolso por cancelación para ORD-1002, cliente CLI-002, por 50 USD.",
    "thread_id": "web-ineligible-001",
    "operator": "web-operator",
    "auto_approve": false
  }'
```

## Endpoints del client

| Endpoint | Método | Uso |
| --- | --- | --- |
| `/` | `GET` | Interfaz web. |
| `/api/health` | `GET` | Verifica que el cliente está activo. |
| `/api/chat` | `POST` | Ejecuta un turno del grafo multiagente. |
| `/api/history` | `GET` | Devuelve historial en memoria por `thread_id`. |

## Estructura del proyecto

```text
.
├── agents/                 # Agentes especializados
├── audit/                  # Registro de auditoría
├── chroma_db/              # Base vectorial local
├── client/                 # Cliente web local
├── docs/                   # Documentación y video demo
├── graphs/                 # Grafo principal y subgrafo financiero
├── memory/                 # Políticas y vector store
├── prompts/                # Prompts del sistema
├── security/               # Identidad y aprobación humana
├── tests/                  # Evaluaciones
├── tools/                  # Tools simuladas de órdenes y reembolsos
├── main.py                 # Punto de entrada
└── state.py                # Estado compartido del grafo
```

## Notas de operación

- Usa un `thread_id` nuevo para pruebas independientes.
- Si cambias código Python mientras el client está activo, reinicia el servidor.
- Si una llamada falla con errores de tool-calling, revisa que el historial no contenga `AIMessage` con `tool_calls` sin su `ToolMessage` correspondiente.
- Si el navegador no reproduce `docs/video.mov`, convierte el archivo a MP4 y cambia el `source` del video:

```bash
ffmpeg -i docs/video.mov docs/video.mp4
```

```html
<video controls width="100%">
  <source src="docs/video.mp4" type="video/mp4">
</video>
```
