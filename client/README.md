# Cliente web para Customer Support MAS

Este cliente sirve una interfaz web y una API JSON para probar el grafo multiagente del proyecto.

## Ejecutar

Desde la raíz del proyecto:

```bash
path/to/venv/bin/python client/server.py --port 8080
```

Luego abre:

```text
http://127.0.0.1:8080
```

## Endpoints

- `GET /api/health`: estado del cliente.
- `POST /api/chat`: ejecuta un turno del grafo.
- `GET /api/history`: historial en memoria por `thread_id`.

Ejemplo de `POST /api/chat`:

```json
{
  "message": "Consulta la orden ORD-1001. Mi identificador es CLI-001.",
  "thread_id": "web-demo-001",
  "operator": "web-operator",
  "auto_approve": false
}
```

La opción `auto_approve` responde automáticamente el paso Human-in-the-Loop de reembolsos con `approve` o `reject`, evitando que el servidor quede esperando entrada por consola.
