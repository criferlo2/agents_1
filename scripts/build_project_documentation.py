from __future__ import annotations

from datetime import UTC, datetime
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "documentacion_customer_support_mas.docx"


def x(text: object) -> str:
    return escape(str(text), quote=True)


def run(
    text: str,
    bold: bool = False,
    italic: bool = False,
    color: str | None = None,
    size_half_points: int | None = None,
) -> str:
    props: list[str] = []
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    if color:
        props.append(f'<w:color w:val="{color}"/>')
    if size_half_points:
        props.append(f'<w:sz w:val="{size_half_points}"/>')
        props.append(f'<w:szCs w:val="{size_half_points}"/>')
    rpr = f"<w:rPr>{''.join(props)}</w:rPr>" if props else ""
    preserve = ' xml:space="preserve"' if text.startswith(" ") or text.endswith(" ") else ""
    return f"<w:r>{rpr}<w:t{preserve}>{x(text)}</w:t></w:r>"


def para(
    text: str = "",
    style: str | None = None,
    runs: list[str] | None = None,
    num_id: int | None = None,
    ilvl: int = 0,
    keep_next: bool = False,
    spacing_after: int | None = None,
    page_break_before: bool = False,
) -> str:
    props: list[str] = []
    if style:
        props.append(f'<w:pStyle w:val="{style}"/>')
    if num_id is not None:
        props.append(
            f"<w:numPr><w:ilvl w:val=\"{ilvl}\"/><w:numId w:val=\"{num_id}\"/></w:numPr>"
        )
    if keep_next:
        props.append("<w:keepNext/>")
    if spacing_after is not None:
        props.append(f'<w:spacing w:after="{spacing_after}"/>')
    if page_break_before:
        props.append("<w:pageBreakBefore/>")
    ppr = f"<w:pPr>{''.join(props)}</w:pPr>" if props else ""
    body = "".join(runs) if runs is not None else (run(text) if text else "")
    return f"<w:p>{ppr}{body}</w:p>"


def h1(text: str) -> str:
    return para(text, style="Heading1", keep_next=True)


def h2(text: str) -> str:
    return para(text, style="Heading2", keep_next=True)


def h3(text: str) -> str:
    return para(text, style="Heading3", keep_next=True)


def bullet(text: str) -> str:
    return para(text, num_id=1)


def numbered(text: str) -> str:
    return para(text, num_id=2)


def cell(text: str, width: int, header: bool = False) -> str:
    shading = '<w:shd w:fill="F2F4F7"/>' if header else ""
    align = '<w:vAlign w:val="center"/>'
    tcpr = (
        f"<w:tcPr><w:tcW w:w=\"{width}\" w:type=\"dxa\"/>"
        f"{shading}{align}</w:tcPr>"
    )
    style = "TableHeader" if header else "TableText"
    return f"<w:tc>{tcpr}{para(text, style=style)}</w:tc>"


def table(headers: list[str], rows: list[list[str]], widths: list[int]) -> str:
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    tbl_pr = (
        '<w:tblPr><w:tblStyle w:val="TableGrid"/>'
        '<w:tblW w:w="9360" w:type="dxa"/>'
        '<w:tblInd w:w="120" w:type="dxa"/>'
        '<w:tblLook w:firstRow="1" w:noHBand="1" w:noVBand="1"/>'
        '<w:tblCellMar>'
        '<w:top w:w="80" w:type="dxa"/>'
        '<w:start w:w="120" w:type="dxa"/>'
        '<w:bottom w:w="80" w:type="dxa"/>'
        '<w:end w:w="120" w:type="dxa"/>'
        '</w:tblCellMar>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="D9E2EC"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="D9E2EC"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D9E2EC"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="D9E2EC"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D9E2EC"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="D9E2EC"/>'
        '</w:tblBorders>'
        '</w:tblPr>'
    )
    xml = [f"<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>"]
    xml.append("<w:tr>" + "".join(cell(v, w, True) for v, w in zip(headers, widths)) + "</w:tr>")
    for row in rows:
        xml.append("<w:tr>" + "".join(cell(v, w) for v, w in zip(row, widths)) + "</w:tr>")
    xml.append("</w:tbl>")
    return "".join(xml) + para("", spacing_after=120)


def styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
    <w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/><w:color w:val="1F2937"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="DocTitle">
    <w:name w:val="Doc Title"/>
    <w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:spacing w:before="0" w:after="160"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:b/><w:sz w:val="52"/><w:color w:val="0B2545"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Subtitle">
    <w:name w:val="Subtitle"/>
    <w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:after="240"/></w:pPr>
    <w:rPr><w:sz w:val="24"/><w:color w:val="52616F"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:spacing w:before="320" w:after="160"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="32"/><w:color w:val="2E74B5"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="26"/><w:color w:val="2E74B5"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading3">
    <w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:qFormat/>
    <w:pPr><w:keepNext/><w:spacing w:before="160" w:after="80"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="24"/><w:color w:val="1F4D78"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="TableText">
    <w:name w:val="Table Text"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:after="0" w:line="260" w:lineRule="auto"/></w:pPr>
    <w:rPr><w:sz w:val="20"/><w:color w:val="1F2937"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="TableHeader">
    <w:name w:val="Table Header"/><w:basedOn w:val="TableText"/>
    <w:pPr><w:spacing w:after="0"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="20"/><w:color w:val="0B2545"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="CodeBlock">
    <w:name w:val="Code Block"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:spacing w:before="80" w:after="80"/></w:pPr>
    <w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="19"/><w:color w:val="273444"/></w:rPr>
  </w:style>
</w:styles>"""


def numbering_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:abstractNum w:abstractNumId="1">
    <w:multiLevelType w:val="hybridMultilevel"/>
    <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="720"/></w:tabs><w:ind w:left="720" w:hanging="360"/><w:spacing w:after="160" w:line="280" w:lineRule="auto"/></w:pPr></w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
  <w:abstractNum w:abstractNumId="2">
    <w:multiLevelType w:val="hybridMultilevel"/>
    <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/><w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" w:pos="720"/></w:tabs><w:ind w:left="720" w:hanging="360"/><w:spacing w:after="160" w:line="280" w:lineRule="auto"/></w:pPr></w:lvl>
  </w:abstractNum>
  <w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>
</w:numbering>"""


def document_xml() -> str:
    generated = datetime.now(UTC).strftime("%Y-%m-%d")
    body: list[str] = []
    body.append(para("Documentación técnica", style="DocTitle"))
    body.append(para("Sistema Multi-Agente de Customer Support", style="Subtitle"))
    body.append(
        para(
            f"Generado a partir del código local del proyecto customer-support-mas. Fecha de generación: {generated}."
        )
    )
    body.append(
        para(
            "Este documento resume la arquitectura, los agentes, el flujo de ejecución y la evidencia de memoria, herramientas y razonamiento observada en el repositorio."
        )
    )

    body.append(h1("1. Arquitectura de la solución"))
    body.append(
        para(
            "La solución implementa un sistema multi-agente para atención al cliente usando LangGraph como orquestador. El diseño principal es hub-and-spoke: un Supervisor coordina agentes especializados y decide la siguiente ruta a partir del estado compartido AgentState."
        )
    )
    body.append(
        para(
            "El grafo principal vive en graphs/graph.py y compila support_graph con un InMemorySaver. La entrada de ejecución está en main.py, que construye el estado inicial, configura thread_id y ejecuta support_graph.invoke."
        )
    )
    body.append(h2("Componentes principales"))
    body.append(
        table(
            ["Capa", "Implementación", "Responsabilidad"],
            [
                ["Entrada", "main.py, agents/intake.py", "Construir el estado inicial, registrar el mensaje del usuario y preparar trazabilidad por thread_id."],
                ["Orquestación", "graphs/graph.py", "Coordinar rutas entre triage, RAG, subgrafo financiero y respuesta final."],
                ["Estado compartido", "state.py", "Definir AgentState con historial, routing, RAG, razonamiento, herramientas, seguridad y auditoría."],
                ["Memoria / RAG", "memory/vector_store.py, memory/policies.py", "Persistir políticas en ChromaDB y recuperar contexto relevante con embeddings."],
                ["Finanzas", "graphs/financial_graph.py", "Encapsular razonamiento financiero, crítica, identidad, aprobación humana, ejecución, auditoría y observación."],
                ["Herramientas", "tools/order_tools.py", "Consultar órdenes simuladas y registrar solicitudes simuladas de reembolso con esquemas Pydantic estrictos."],
                ["Seguridad y auditoría", "security/, audit/logger.py", "Validar identidad, requerir aprobación humana y registrar eventos JSONL."],
            ],
            [1700, 2500, 5160],
        )
    )

    body.append(h2("Vista lógica del flujo"))
    body.append(
        para(
            "Usuario -> Intake -> Supervisor -> Triage -> Supervisor -> RAG opcional -> Supervisor -> Financial opcional -> Supervisor -> Response -> Fin",
            style="CodeBlock",
        )
    )
    body.append(
        para(
            "Dentro del subgrafo financiero: Reason -> Critic -> Identity -> Approval -> Tool -> Audit -> Observe -> Finalize. Si el crítico solicita corrección o existe un reembolso pendiente después de verificar una orden, el flujo puede volver a Reason."
        )
    )

    body.append(h1("2. Agentes y responsabilidades"))
    body.append(
        table(
            ["Agente / nodo", "Archivo", "Responsabilidad"],
            [
                ["Intake", "agents/intake.py", "Normaliza la entrada del usuario, agrega HumanMessage al historial y reinicia banderas operativas del turno sin borrar verified_orders."],
                ["Supervisor", "agents/supervisor_agent.py", "Aplica reglas explícitas para enrutar a triage, RAG, financiero o respuesta según triage_complete, requires_policy, requires_financial_action e intent."],
                ["Triage", "agents/triage.py", "Clasifica intención con ChatOpenAI y salida estructurada TriageResult. Determina confianza, si requiere políticas y si requiere acción financiera."],
                ["RAG Agent", "agents/rag_agent.py", "Construye una consulta enriquecida con intención, resumen y solicitud; recupera hasta tres políticas desde Chroma."],
                ["Financial Agent / Tool Reasoning", "agents/tool_reasoning.py", "Decide si ejecutar consultar_orden, proponer procesar_reembolso o responder sin herramienta. Usa tool calling estricto y reglas deterministas para reembolsos pendientes."],
                ["Critic", "agents/critic.py", "Valida la herramienta propuesta antes de ejecución. Rechaza acciones inseguras o fuerza verificación de orden antes de procesar reembolso."],
                ["Identity", "security/identity.py", "Valida que el cliente solicitado coincida con la orden verificada antes de ejecutar procesar_reembolso."],
                ["Approval", "security/approval.py", "Implementa Human-in-the-Loop: solicita approve/reject al operador antes de ejecutar un reembolso."],
                ["Tool Executor", "agents/tool_executor.py", "Ejecuta solo herramientas permitidas desde TOOLS_BY_NAME, registra ToolMessage y guarda órdenes verificadas en verified_orders."],
                ["Audit", "audit/logger.py", "Construye eventos sanitizados y los escribe en logs/audit.jsonl con thread_id, operador, herramienta, identidad, aprobación y resultado."],
                ["Observation", "agents/observation.py", "Convierte resultados de herramientas, rechazos o respuestas sin herramienta en final_response; retoma reembolsos pendientes cuando corresponde."],
                ["Response Agent", "agents/response_agent.py", "Emite respuesta final segura. Si el subgrafo financiero ya produjo final_response, la conserva."],
            ],
            [1700, 2300, 5360],
        )
    )

    body.append(h1("3. Flujo de ejecución del sistema"))
    body.append(numbered("main.py recibe user_input, thread_id y operator; build_initial_state inicializa AgentState con campos de routing, RAG, herramientas, seguridad y auditoría."))
    body.append(numbered("Intake agrega el HumanMessage a chat_history, marca current_agent='intake' y comienza agent_trace."))
    body.append(numbered("Supervisor enruta primero a Triage si triage_complete es falso."))
    body.append(numbered("Triage clasifica la solicitud y devuelve intent, confidence, requires_policy y requires_financial_action."))
    body.append(numbered("Supervisor envía a RAG si requires_policy es verdadero y rag_complete todavía es falso."))
    body.append(numbered("RAG consulta ChromaDB, recupera políticas y llena retrieved_context y retrieved_sources."))
    body.append(numbered("Supervisor envía al subgrafo financiero si la intención o banderas requieren consultar orden o procesar acción financiera."))
    body.append(numbered("El subgrafo financiero razona, pasa por crítico, valida identidad, solicita aprobación humana si aplica, ejecuta herramienta, registra auditoría y observa el resultado."))
    body.append(numbered("Supervisor recibe el resultado financiero y enruta a Response."))
    body.append(numbered("Response genera o conserva final_response y el grafo termina."))

    body.append(h2("Rutas esperadas por tipo de caso"))
    body.append(
        table(
            ["Caso", "Ruta esperada", "Herramientas"],
            [
                ["Consulta de política", "Triage -> RAG -> Response", "Ninguna"],
                ["Consulta de orden", "Triage -> Financial -> Response", "consultar_orden"],
                ["Reembolso elegible", "Triage -> RAG -> Financial -> Response", "consultar_orden, procesar_reembolso"],
                ["Reembolso no elegible", "Triage -> RAG -> Financial -> Response", "consultar_orden; procesar_reembolso bloqueado por elegibilidad"],
                ["Identidad incorrecta", "Triage -> Financial -> Response", "consultar_orden con error identity_mismatch"],
            ],
            [1900, 4500, 2960],
        )
    )

    body.append(h1("4. Evidencia de memoria, herramientas y razonamiento"))
    body.append(h2("Memoria"))
    body.append(bullet("Memoria conversacional: state.py define chat_history como lista de BaseMessage con reducer add_messages, lo que concatena mensajes entre nodos."))
    body.append(bullet("Trazabilidad por conversación: main.py usa build_config con configurable.thread_id, tags y metadata."))
    body.append(bullet("Checkpointing: graphs/graph.py compila support_graph con InMemorySaver."))
    body.append(bullet("Memoria vectorial persistente: memory/vector_store.py usa Chroma en chroma_db/ con colección customer_support_policies."))
    body.append(bullet("Base documental: memory/policies.py define cinco políticas POL-001 a POL-005, con metadata policy_id, category y version."))

    body.append(h2("Herramientas"))
    body.append(
        table(
            ["Herramienta", "Entrada validada", "Resultado / uso"],
            [
                ["consultar_orden", "order_id, customer_id mediante ConsultarOrdenInput con extra='forbid'", "Valida existencia y propiedad de la orden. Devuelve estado, entrega, items, total, moneda y refund_eligible."],
                ["procesar_reembolso", "order_id, customer_id, reason, amount, currency mediante ProcesarReembolsoInput", "Registra una solicitud simulada; no ejecuta pago real. Devuelve status='pending_review' y refund_request_id."],
            ],
            [2100, 3300, 3960],
        )
    )
    body.append(bullet("El modelo financiero se conecta con AVAILABLE_TOOLS mediante bind_tools(strict=True, parallel_tool_calls=False)."))
    body.append(bullet("El ejecutor solo invoca herramientas presentes en TOOLS_BY_NAME y bloquea ejecución si critic_status no es aprobado."))

    body.append(h2("Razonamiento y reflexión"))
    body.append(bullet("Triage usa salida estructurada TriageResult con intent, confidence, requires_policy, requires_financial_action y summary."))
    body.append(bullet("Tool Reasoning decide una herramienta máxima por iteración y preserva pending_refund_request cuando necesita consultar primero la orden."))
    body.append(bullet("Critic valida determinísticamente argumentos, elegibilidad, moneda, importe, cliente y orden verificada antes de permitir procesar_reembolso."))
    body.append(bullet("Reflection: si el crítico devuelve corregir, incrementa reflection_count y puede volver a Reason. El límite MAX_REFLECTIONS es 3 y MAX_REASONING_ITERATIONS es 6."))

    body.append(h2("Evidencia de ejecución"))
    body.append(
        table(
            ["Fuente", "Evidencia observada"],
            [
                ["evaluation_reports/hour_7_report.json", "Caso eval-policy-001: intent consultar_politica, ruta intake -> supervisor:triage -> triage -> supervisor:rag -> rag -> supervisor:response -> response; retrieved_sources POL-001, POL-005, POL-004; sin herramientas."],
                ["evaluation_reports/hour_7_report.json", "Caso eval-refund-001: intent solicitar_reembolso, herramientas consultar_orden y procesar_reembolso, sources POL-001, POL-003, POL-002, resultado REF-ORD-1001 pending_review."],
                ["evaluation_reports/hour_7_report.json", "Caso eval-identity-001: consultar_orden falla con identity_mismatch y final_response indica que no se pudo validar al propietario."],
                ["logs/audit.jsonl", "Eventos con audit_id, timestamp, thread_id, operator, selected_tool, execution_status, identity, human_approval, critic y tool_result."],
                ["chroma_db/", "Persistencia física de la colección vectorial: chroma.sqlite3 y archivos de índice."],
            ],
            [2800, 6560],
        )
    )

    body.append(h1("5. Consideraciones de seguridad y operación"))
    body.append(bullet("El sistema evita prometer reembolsos aprobados: procesar_reembolso solo registra una solicitud simulada pendiente de revisión."))
    body.append(bullet("Las herramientas usan esquemas Pydantic con extra='forbid', campos obligatorios y restricciones de tipo/rango."))
    body.append(bullet("La identidad se valida contra órdenes verificadas antes de reembolsos; si no coincide, se bloquea la operación."))
    body.append(bullet("Human-in-the-Loop requiere aprobación explícita del operador para procesar_reembolso."))
    body.append(bullet("La auditoría no guarda el historial completo ni prompts; serializa un evento operacional sanitizado."))

    body.append(h1("6. Resumen"))
    body.append(
        para(
            "El proyecto implementa una arquitectura multi-agente sólida para customer support: triage estructurado, RAG con memoria vectorial, subgrafo financiero con tool calling, reflexión crítica, validación de identidad, aprobación humana y auditoría persistente. La evidencia local muestra rutas de ejecución, fuentes recuperadas, herramientas invocadas y controles de seguridad aplicados."
        )
    )

    sect = (
        '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/>'
        '<w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>'
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<w:body>"
        + "".join(body)
        + sect
        + "</w:body></w:document>"
    )


def content_types_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""


def rels_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""


def document_rels_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
</Relationships>"""


def settings_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:zoom w:percent="100"/>
  <w:defaultTabStop w:val="720"/>
</w:settings>"""


def core_xml() -> str:
    now = datetime.now(UTC).isoformat()
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Documentación técnica - Customer Support MAS</dc:title>
  <dc:creator>Codex</dc:creator>
  <cp:lastModifiedBy>Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>
</cp:coreProperties>"""


def app_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Codex</Application>
</Properties>"""


def build_docx() -> None:
    with ZipFile(OUT, "w", ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types_xml())
        docx.writestr("_rels/.rels", rels_xml())
        docx.writestr("word/_rels/document.xml.rels", document_rels_xml())
        docx.writestr("word/document.xml", document_xml())
        docx.writestr("word/styles.xml", styles_xml())
        docx.writestr("word/numbering.xml", numbering_xml())
        docx.writestr("word/settings.xml", settings_xml())
        docx.writestr("docProps/core.xml", core_xml())
        docx.writestr("docProps/app.xml", app_xml())


if __name__ == "__main__":
    build_docx()
    print(OUT)
