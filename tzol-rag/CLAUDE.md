# TZOL — Documento Maestro del Proyecto

> **Este archivo es leído automáticamente por Claude Code en cada sesión.**
> Antes de hacer cualquier cambio en este proyecto, lee este documento completo.
> El módulo activo es el RAG (`tzol-rag/`). Stack: Python 3.12 + PostgreSQL 16 + pgvector + OpenAI (embeddings) + Claude (chunking y Cora). BD: `rag_db`, usuario `rag_user`. Entorno virtual: `../entorno/`.

---

> **Tzol. Tu contabilidad fiscal en orden.**
>
> Documento maestro y fuente única de verdad del proyecto. Define qué es Tzol, qué hace, cómo está construido, qué calcula, quién lo opera, sus alcances y sus límites. Sirve tanto como contexto para Claude Code como para que cualquier persona del equipo entienda el proyecto completo.

---

## 0. Índice

1. Resumen ejecutivo
2. El problema que resolvemos
3. La solución: qué es Tzol
4. Objetivo del producto
5. A quién sirve (usuarios objetivo)
6. Las tres capas del producto
7. Arquitectura técnica general
8. El flujo completo del usuario (de principio a fin)
9. Módulo de lectura de documentos
10. Módulo de clasificación y validación
11. Motor de cálculo fiscal
12. Módulo de emisión de CFDI
13. Módulo de autofacturación de tickets
14. El RAG (base de conocimiento fiscal)
15. Cora (asistente conversacional)
16. Sistema de consejos y notificaciones
17. Declaraciones (mensual y anual)
18. Reportes
19. Qué hace el frontend
20. Qué hace el backend
21. Qué hace la IA
22. Quién opera el producto (rol humano)
23. Qué espera el cliente
24. Alcances del producto
25. Límites del producto
26. Stack tecnológico
27. Modelo de negocio
28. Diferenciadores vs. competencia
29. Estado actual y roadmap
30. Glosario de términos del proyecto

---

## 1. Resumen ejecutivo

Tzol es una plataforma SaaS (Software como Servicio) de contabilidad fiscal inteligente para **personas físicas en México**. Automatiza el cumplimiento fiscal mensual y anual mediante inteligencia artificial, respaldada por contadores públicos certificados.

El usuario sube sus facturas (XML del SAT), tickets de compra (fotos) y estados de cuenta bancarios. La plataforma los lee automáticamente, extrae los datos, los clasifica contablemente, calcula los impuestos del periodo (ISR, IVA e IEPS cuando aplica), detecta errores e inconsistencias, gestiona la autofacturación de tickets, emite CFDIs a clientes con timbrado integrado, prepara declaraciones, y ofrece un asistente conversacional (Cora) que responde dudas y da consejos en lenguaje claro.

El nombre **Tzol** proviene del maya yucateco y significa "ordenar" — la raíz del Tzolkin, el calendario sagrado maya, símbolo de orden y precisión matemática.

**Regímenes soportados en el primer release:** RESICO (Régimen Simplificado de Confianza), PFAE (Persona Física con Actividad Empresarial y Profesional), y Arrendamiento.

---

## 2. El problema que resolvemos

Cumplir con las obligaciones fiscales en México es uno de los principales dolores de los pequeños empresarios, freelancers, profesionistas independientes y arrendadores. Cada mes deben:

- Acumular y organizar sus facturas de ingresos y gastos
- Identificar qué gastos son deducibles
- Calcular IVA, ISR e IEPS
- Presentar declaraciones mensuales
- Emitir CFDIs a sus clientes
- Facturar sus tickets de compra (que requieren entrar a portales distintos por cada comercio)
- Vigilar que no haya errores que el SAT pueda observar
- Preparar la declaración anual

Esto les consume entre uno y tres días de trabajo cada mes. Las alternativas actuales son insuficientes:

- **Contratar un contador**: cuesta entre $1,500 y $8,000 MXN mensuales, y la atención personalizada es limitada.
- **Software contable tradicional**: requiere conocimientos contables previos.
- **Plataformas existentes (Konta, SinConta, Heru)**: tienen deficiencias notorias en atención al cliente, contadores saturados, y autofacturación de tickets que no funciona bien.
- **Hacerlo solos**: riesgoso, los errores generan multas y recargos.

---

## 3. La solución: qué es Tzol

Tzol combina **inteligencia artificial de última generación** con **supervisión profesional contable real**. La IA hace el trabajo pesado (leer, clasificar, calcular, sugerir), y una contadora pública certificada (socia del proyecto) valida la lógica fiscal y supervisa la calidad.

El modelo es **invertido respecto a la competencia**: en lugar de tener contadores saturados atendiendo a cada cliente uno por uno, la IA es la protagonista (disponible 24/7), y los contadores actúan como capa de supervisión, calidad y respaldo profesional. Esto resuelve el principal dolor de la competencia: la mala atención por saturación.

---

## 4. Objetivo del producto

**Que el usuario tenga su contabilidad fiscal en orden, perfecta, mes con mes — sin estrés, sin conocimientos técnicos, sin perder tiempo, y sin riesgo de errores con el SAT.**

Objetivos secundarios:

- Reducir el tiempo dedicado a contabilidad mensual de días a minutos.
- Democratizar el acceso a asesoría fiscal de calidad (que hoy solo tienen quienes pagan un contador personal).
- Educar al usuario sobre su situación fiscal en cada interacción.
- Optimizar legalmente la carga fiscal del usuario (que no pague de más, que no pierda deducciones legítimas).

---

## 5. A quién sirve (usuarios objetivo)

- **Freelancers y profesionistas independientes** en RESICO o PFAE (diseñadores, consultores, desarrolladores, médicos, abogados, contadores, etc.).
- **Pequeños negocios** de persona física (tiendas, talleres, restaurantes, cafeterías, etc.).
- **Arrendadores** de inmuebles (casa habitación o local comercial).
- **Trabajadores de plataformas digitales** (Uber, DiDi, Rappi, Airbnb, etc.).

**Visión futura:** personas morales, y expansión a Latinoamérica (Colombia, Chile, Argentina, Perú) con regulaciones fiscales similares.

---

## 6. Las tres capas del producto

Tzol se entiende como tres capas que trabajan juntas:

### Capa 1 — El motor automático (lo que pasa solo)
Lee documentos, clasifica gastos, calcula impuestos, detecta errores, emite CFDIs, autofactura tickets, genera reportes. El usuario no tiene que hacer nada más que subir sus documentos.

### Capa 2 — La interfaz visual (lo que el usuario ve)
Tablero con sus números, listas de facturas, botones para subir documentos, reportes, declaraciones. La cara visible del producto.

### Capa 3 — Cora (la conversación)
El asistente conversacional de IA, siempre disponible. Responde dudas, explica resultados, da consejos proactivos, deriva casos complejos a contadores humanos.

Las tres capas se complementan. Cora no reemplaza al motor ni a la interfaz: los hace comprensibles y cercanos.

---

## 7. Arquitectura técnica general

```
┌─────────────────────────────────────────────────────────────┐
│                        FRONTEND (Web SPA)                     │
│         Next.js 15 + React 19 + TypeScript + Tailwind         │
│   Dashboard · Documentos · Impuestos · Cora · Configuración   │
└────────────────────────────┬────────────────────────────────┘
                             │ API REST (/v1/)
┌────────────────────────────┴────────────────────────────────┐
│                         BACKEND (API)                         │
│              Python 3.11 + FastAPI + SQLAlchemy               │
│  ┌──────────────┬──────────────┬──────────────┬───────────┐  │
│  │  Lectura de  │ Clasificación│   Motor de    │  Emisión  │  │
│  │  documentos  │ y validación │    cálculo    │   CFDI    │  │
│  └──────────────┴──────────────┴──────────────┴───────────┘  │
│  ┌──────────────┬──────────────┬──────────────┬───────────┐  │
│  │ Autofactura  │     RAG      │     Cora     │ Reportes y │  │
│  │   tickets    │   fiscal     │   (chat IA)  │ declarac.  │  │
│  └──────────────┴──────────────┴──────────────┴───────────┘  │
└──────┬───────────────┬──────────────┬───────────────┬───────┘
       │               │              │               │
┌──────┴──────┐ ┌──────┴──────┐ ┌────┴─────┐  ┌──────┴───────┐
│ PostgreSQL  │ │  pgvector   │ │  Redis   │  │  Servicios   │
│  (datos)    │ │  (RAG)      │ │ (colas)  │  │  externos    │
└─────────────┘ └─────────────┘ └──────────┘  └──────────────┘
                                               OpenAI · Claude
                                               Document AI · PAC
                                               SAT · Playwright
```

**Principios de arquitectura:**
- **API-first**: el backend expone una API REST versionada (`/v1/`). El frontend web es el primer cliente; la app móvil (React Native + Expo) es fase 2.
- **Procesamiento asíncrono**: tareas pesadas (OCR, autofacturación) corren en colas (Celery + Redis) para no bloquear la interfaz.
- **Multi-tenant**: cada usuario (u organización) tiene sus datos aislados.
- **Modular**: cada módulo es independiente y se comunica vía contratos definidos (Pydantic).

---

## 8. El flujo completo del usuario (de principio a fin)

1. **Registro y onboarding**: el usuario crea cuenta, indica su régimen fiscal, sube su Constancia de Situación Fiscal (de la que se extraen sus datos), define su giro, y conecta sus credenciales del SAT (CIEC para descargar facturas, e.firma para declarar, CSD para emitir).

2. **Ingesta de documentos**: el usuario sube facturas (XML), tickets (fotos), facturas en PDF y estados de cuenta. Alternativamente, con la CIEC conectada, el sistema descarga las facturas automáticamente del SAT.

3. **Lectura automática**: la IA lee cada documento y extrae sus datos estructurados.

4. **Clasificación y validación**: el sistema clasifica cada movimiento (ingreso/gasto, categoría, deducibilidad) y valida contra el SAT (UUID vigente, RFC no en listas negras, etc.).

5. **Autofacturación de tickets**: para cada ticket, el sistema busca el comercio en su directorio y genera la factura automáticamente (o guía al usuario si no es automatizable).

6. **Detección de errores**: el sistema detecta inconsistencias y banderas rojas, y las coloca en la bandeja de revisión.

7. **Cálculo de impuestos**: el motor calcula ISR, IVA e IEPS (cuando aplique) del periodo, aplicando retenciones, saldos a favor, depreciaciones y pérdidas.

8. **Consejos y notificaciones**: Cora avisa proactivamente (plazos, optimizaciones, errores) y responde dudas.

9. **Emisión de CFDIs**: el usuario emite facturas a sus clientes con timbrado integrado vía PAC.

10. **Declaración**: el sistema prepara la declaración mensual (y la anual en su temporada). El usuario revisa y presenta.

11. **Reportes**: el usuario genera reportes de su actividad fiscal cuando los necesite.

---

## 9. Módulo de lectura de documentos

**Qué hace:** recibe archivos y extrae sus datos estructurados.

**Tipos de documento soportados:**
- **CFDI XML** (facturas electrónicas del SAT): parser determinista con lxml, sin IA. Extrae todos los campos del CFDI 4.0.
- **Facturas en PDF**: extracción de texto con pdfplumber; si es escaneado, OCR con Google Document AI; estructuración final con Claude.
- **Tickets (imágenes)**: Claude con visión lee el ticket y extrae comercio, RFC, fecha, total, folio y la URL de facturación impresa.
- **Estados de cuenta bancarios (PDF)**: extracción de movimientos para conciliación.

**Datos críticos que siempre extrae de tickets** (para la autofacturación posterior):
1. Nombre del comercio
2. RFC del comercio (si aparece)
3. URL o código QR de facturación impreso

**Estado actual:** ✅ Implementado y funcionando.

---

## 10. Módulo de clasificación y validación

**Qué hace:** toma los datos extraídos y los clasifica contablemente, validándolos.

**Clasificación:**
- Ingreso vs. gasto
- Categoría contable (gasolina, comida, oficina, servicios, etc.)
- Deducibilidad (deducible / no deducible / parcial) según régimen y reglas fiscales
- Tasa de IVA aplicable (16%, 8%, 0%, exento)
- Si causa o tiene IEPS

**Validaciones contra el SAT:**
- UUID vigente (no cancelado)
- Sellos digitales válidos
- RFC del emisor no en Lista 69 ni 69-B (listas negras)
- Uso de CFDI coherente (no S01 en gastos deducibles)
- Vigencia de credenciales del usuario

**La clasificación de deducibilidad usa el RAG** para aplicar el criterio fiscal correcto según el régimen del usuario.

---

## 11. Motor de cálculo fiscal

**Qué hace:** calcula los impuestos del periodo. Es el corazón del producto y debe replicar exactamente lo que haría un contador a mano. Su especificación viene de las "Cédulas Búho" (hojas de cálculo reales que la contadora socia usa con sus clientes).

**Submódulos:**

### Cálculo de IVA
- IVA trasladado (cobrado a clientes)
- IVA acreditable (pagado a proveedores, según requisitos del Art. 5 LIVA)
- IVA retenido
- Caso especial: ingresos mixtos (Art. 5-B LIVA) — acreditamiento proporcional cuando hay actividades gravadas y exentas/tasa 0%
- Retención de IVA (2/3 partes = 10.6667%)
- IVA a cargo o a favor

### Cálculo de ISR
- **RESICO**: ingresos cobrados × tasa según rango (1% a 2.5%), menos retenciones. Pago definitivo, sin declaración anual.
- **PFAE**: ingresos acumulables − gastos deducibles − depreciación − pérdidas fiscales, aplicar tabla progresiva (Art. 96 LISR), menos pagos provisionales y retenciones.
- **Arrendamiento**: ingresos − deducción (ciega 35% + predial, o gastos comprobados), aplicar tabla, menos retención del 10% si arrendó a persona moral.

### Retención del 1.25% en RESICO (Art. 113-J LISR)
Cuando un RESICO factura a persona moral, esta retiene 1.25% de ISR. Aplica a TODA actividad (comercio, servicios, arrendamiento), no solo servicios profesionales. Excepción: AGAPES con leyenda en CFDI.

### Depreciación de activos
Aplica los porcentajes anuales del Art. 34 LISR por tipo de activo (5% construcciones, 30% equipo de cómputo, 25% vehículos con tope de $175,000 / $250,000 eléctricos, etc.).

### IEPS
No depende del régimen sino del tipo de bien (incisos A-K del Art. 2-I LIEPS) y la posición en la cadena (fabricante/comercializadora/detallista). Maneja las reglas de traslado, desglose y operaciones al público en general.

### Impuestos estatales
ISN (Impuesto Sobre Nóminas) e ISH (Impuesto Sobre Hospedaje) por los 32 estados con sus tasas.

---

## 12. Módulo de emisión de CFDI

**Qué hace:** permite al usuario emitir facturas a sus clientes con timbrado oficial.

**Cómo funciona:**
- El usuario llena los datos de la factura (receptor, conceptos, impuestos, pago).
- El sistema valida la información.
- Se timbra a través de un **PAC** (Proveedor Autorizado de Certificación). PAC recomendado: **SW Sapien**, con Finkok como secundario al escalar.
- El usuario recibe el XML y PDF timbrados.

**Casos especiales:**
- CFDI Global para operaciones al público en general (RFC genérico XAXX010101000, periodicidad según régimen — mensual obligatoria para RESICO).
- Retención del 1.25% automática cuando el receptor es persona moral y el emisor es RESICO.
- Desglose interno de IVA e IEPS aunque no se trasladen expresamente al PG.

---

## 13. Módulo de autofacturación de tickets

**Qué hace:** convierte tickets de compra en facturas CFDI automáticamente. Es uno de los mayores diferenciadores del producto.

**Estrategia de 5 niveles de servicio en cascada** (de mejor a peor experiencia):

- **Nivel A — API**: el comercio o su proveedor de facturación tiene API. El sistema factura automáticamente en segundos.
- **Nivel B — Web scraping (Playwright)**: el comercio tiene portal web pero no API. Un navegador automatizado llena el formulario y descarga el XML.
- **Nivel C — Asistencia guiada**: no se puede automatizar, pero se conoce la URL. El sistema muestra al usuario el portal con sus datos precargados para copiar/pegar.
- **Nivel D — Instrucciones manuales**: URL detectada pero portal complejo (captcha/login). Se dan instrucciones paso a paso.
- **Nivel E — Fallback inteligente**: no se detectó cómo facturar. Se registra el comercio en una cola de pendientes (priorizada por frecuencia) y se da al usuario una respuesta honesta con sugerencia de búsqueda manual.

**Principio clave (graceful degradation):** Tzol NUNCA deja al usuario sin respuesta. Siempre da el mejor camino posible según lo que puede hacer.

**Identificación del comercio (matcher):** por RFC primero, luego por nombre normalizado, luego por similitud fuzzy (trigram en PostgreSQL).

**Insight estratégico:** muchos comercios usan los mismos proveedores de autofacturación (Factura.com, Facturapi, Lobus, etc.). Integrar UN proveedor cubre cientos de comercios. La concentración del consumo hace que ~30-50 comercios cubran ~70% de los tickets.

**Directorio inicial:** 200 comercios mexicanos prioritarios, que crece orgánicamente con el uso (cada ticket de comercio nuevo alimenta la cola de pendientes).

---

## 14. El RAG (base de conocimiento fiscal)

**Qué es:** el "cerebro de conocimiento" del producto. RAG significa Retrieval-Augmented Generation. Es una base de conocimiento fiscal que alimenta a Cora para que responda con precisión profesional.

**De dónde sale el contenido:** de un Excel maestro de Base de Conocimiento Fiscal con 19 hojas, validado profesionalmente por la contadora socia, más el conocimiento que ella documenta (preguntas frecuentes, casos reales, errores comunes, consejos, líneas rojas, casos de escalamiento).

**Cómo funciona técnicamente:**
1. El conocimiento se divide en "fragmentos" narrativos (200-400 palabras cada uno).
2. Cada fragmento se convierte en un vector (embedding) con **OpenAI text-embedding-3-large** (1536 dimensiones).
3. Los fragmentos se guardan en PostgreSQL con **pgvector**.
4. Cuando llega una pregunta, se embebe, se buscan los fragmentos más relevantes (búsqueda híbrida: similitud vectorial + filtros por régimen y vigencia temporal), y se pasan a Claude como contexto.

**Qué contenido va al RAG (narrativo):** regímenes, obligaciones, deducibilidad, topes, actividades especiales, documentos, validaciones, errores, consejos, glosario, fuentes legales, deducciones personales, IEPS, matriz sectorial IEPS, CFDI Global.

**Qué NO va al RAG (datos puros, van a tablas SQL):** tablas SAT (tasas, rangos), porcentajes de depreciación.

**Metadatos de cada fragmento:** régimen aplicable, tema, subtemas, fundamento legal, complejidad, vigencia temporal (desde/hasta), versión.

---

## 15. Cora (asistente conversacional)

**Qué es:** la cara conversacional de Tzol. El asistente de IA siempre disponible que habla con el usuario en su idioma. Es el equivalente a tener al contador en WhatsApp, pero 24/7 dentro del producto.

**Qué hace Cora:**

1. **Responde dudas fiscales en lenguaje claro**, basándose en el RAG y en los datos específicos del usuario (su régimen, sus ingresos, sus gastos).

2. **Explica los resultados del sistema** ("¿qué significa que tengo saldo a favor de IVA?").

3. **Da consejos proactivos** (habla primero cuando detecta algo importante: plazos, optimizaciones, errores).

4. **Detecta cuándo necesita ayuda humana** y deriva a un contador del equipo (cambios de régimen, notificaciones del SAT, listas 69/69-B, importaciones, herencias, divorcios con bienes, etc.).

**Tono de Cora:** cálido, profesional pero cercano, español mexicano, trata al usuario de "tú", evita jerga innecesaria, explica los términos.

**Reglas inviolables de Cora:**
- NUNCA inventa información (solo responde con base en el contexto del RAG).
- Si no sabe, lo dice y sugiere revisar con contador.
- NUNCA sugiere prácticas ilegales (compra de facturas, evasión, simulación de operaciones).
- Deriva casos complejos a humano.
- Cita fundamento legal cuando es relevante.

**Modelo de IA:** Claude Sonnet 4.6 (default) u Opus 4.7 para la generación de respuestas. El razonamiento legal/fiscal y el seguimiento de instrucciones complejas de Claude son superiores para este caso.

---

## 16. Sistema de consejos y notificaciones

**Consejos permitidos (Cora SÍ los da):**
- Recordar pedir facturas de gastos reales no facturados.
- Sugerir usar medios electrónicos para que un gasto sea deducible.
- Avisar de plazos por vencer.
- Recordar aplicar retenciones, pérdidas o saldos a favor.
- Avisar de discrepancias (gastos > ingresos varios meses).
- Reconocer cuando el mes va bien.

**Consejos prohibidos (líneas rojas, Cora NUNCA los da):**
- Sugerir comprar cosas solo para deducir (mal consejo financiero).
- Vender, ofrecer o sugerir compra de facturas (delito).
- Sugerir no facturar ingresos en efectivo (evasión).
- Agregar gastos no realizados (simulación).
- Recomendar cambios de régimen sin análisis profesional.
- Responder con cifras inventadas.

**Notificaciones del sistema:**
- Plazos de declaración por vencer.
- Documentos pendientes de clasificar.
- Errores detectados.
- Tickets por vencer su plazo de facturación.
- Optimizaciones disponibles.

---

## 17. Declaraciones (mensual y anual)

### Declaración mensual
- Se calcula automáticamente cada mes con los datos procesados.
- Muestra ISR, IVA, IEPS (si aplica) a pagar.
- El usuario revisa, y presenta (con e.firma conectada).
- Genera línea de captura para pago.
- Vence el día 17 del mes siguiente (+ días extra según 6º dígito del RFC).

### Declaración anual (solo PFAE y Arrendamiento; RESICO no presenta anual)
- Disponible en temporada (enero-abril).
- Acumula todo el ejercicio fiscal.
- Aplica **deducciones personales**: gastos médicos, colegiaturas, intereses hipotecarios, aportaciones a AFORE/PPR, donativos, gastos funerarios.
- Tope global de deducciones personales: el menor entre 5 UMAs anuales o 15% de ingresos (con excepciones: incapacidad, colegiaturas y donativos no cuentan al tope).
- Calcula ISR del ejercicio, resta pagos provisionales y retenciones.
- Resultado: ISR a cargo o saldo a favor (con opción de solicitar devolución).

---

## 18. Reportes

Reportes predefinidos y personalizables:
- Estado de resultados mensual.
- Comparativa anual.
- Reporte fiscal para contador externo.
- Detalle de deducciones del año.
- Resumen para institución financiera (solicitud de crédito).
- Reporte de actividad económica.

Formatos: PDF, Excel, CSV.

---

## 19. Qué hace el frontend

**Tecnología:** Next.js 15 (App Router) + React 19 + TypeScript + Tailwind + shadcn/ui + TanStack Query + Recharts + React Hook Form + Zod.

**Responsabilidades:**
- Renderizar todas las pantallas (login, onboarding, dashboard, documentos, impuestos, Cora, configuración, etc.).
- Capturar la subida de documentos y mostrar el progreso de procesamiento.
- Mostrar los datos calculados por el backend de forma visual (KPIs, gráficos, tablas).
- Interfaz de chat con Cora.
- Manejar autenticación (login, tokens, rutas protegidas).
- Validar formularios antes de enviar al backend.
- Manejar estados (carga, error, vacío, éxito) en cada pantalla.
- Ser responsivo (mobile, tablet, desktop).

**El frontend NO calcula impuestos ni aplica lógica fiscal.** Solo muestra lo que el backend calcula. Toda la lógica vive en el backend.

**Mapa de pantallas (37 pantallas):** ver documento de mapeo de pantallas. Las críticas para el MVP: login, registro, onboarding (12 pasos), dashboard, subir documentos, detalle de documento, cálculo de impuestos, listas de facturas, chat con Cora.

---

## 20. Qué hace el backend

**Tecnología:** Python 3.11 + FastAPI + SQLAlchemy 2.0 (async) + Pydantic v2 + Celery + Redis.

**Responsabilidades:**
- Exponer la API REST versionada (`/v1/`) que consume el frontend.
- Orquestar todos los módulos (lectura, clasificación, cálculo, emisión, autofacturación, RAG, Cora, reportes).
- Ejecutar el motor de cálculo fiscal (toda la lógica fiscal vive aquí).
- Procesar documentos de forma asíncrona (Celery + Redis).
- Integrar servicios externos: OpenAI (embeddings), Claude (generación), Google Document AI (OCR), PAC (timbrado), SAT (validaciones), Playwright (scraping de portales).
- Gestionar la base de datos (PostgreSQL) y el RAG (pgvector).
- Autenticación, autorización y multi-tenancy.

---

## 21. Qué hace la IA

La IA se usa en cuatro lugares distintos del producto:

1. **Lectura de documentos** (Claude visión + Google Document AI): leer tickets y facturas en imagen/PDF y extraer sus datos.

2. **Estructuración de datos** (Claude Haiku): convertir texto OCR en datos estructurados (JSON).

3. **RAG / generación de fragmentos** (Claude Haiku para crear los fragmentos; OpenAI para embeddings): construir la base de conocimiento.

4. **Cora / conversación** (Claude Sonnet/Opus): responder dudas, explicar, aconsejar, con base en el RAG y los datos del usuario.

**Lo que la IA NO hace:** la IA NO calcula los impuestos. El cálculo fiscal es **determinista** (código que replica las fórmulas exactas validadas por la contadora). La IA explica los cálculos, pero no los hace. Esto garantiza precisión y evita "alucinaciones" en algo tan sensible como los impuestos.

---

## 22. Quién opera el producto (rol humano)

**La contadora socia (responsable fiscal):**
- Dueña de la lógica fiscal del producto.
- Valida cada fórmula del motor de cálculo antes de producción.
- Documenta el conocimiento que alimenta el RAG (preguntas frecuentes, casos reales, errores, consejos, líneas rojas, escalamientos).
- Aprueba los consejos que da Cora.
- Define los casos que deben escalarse a humano.
- Mantiene todo actualizado cuando cambian las reglas fiscales (cada año).
- Atiende los casos complejos que Cora deriva.

**El equipo de soporte (a futuro):**
- Atiende casos derivados por Cora.
- Resuelve dudas que la IA no puede.
- Verifica y amplía el directorio de comercios.

**El equipo de desarrollo:**
- Backend (5 áreas): auth/infra, frontend, procesamiento/OCR, IA/clasificación, fiscal/facturación.
- Mantiene y mejora el producto.
- Agrega integraciones de autofacturación continuamente.

---

## 23. Qué espera el cliente

El cliente (usuario final) espera:
- Subir sus documentos y que "todo se haga solo".
- Saber cuánto debe pagar de impuestos cada mes, sin sorpresas.
- Que le avisen de plazos para no tener multas.
- Poder facturar sus tickets fácilmente.
- Poder emitir facturas a sus clientes.
- Entender su situación fiscal en lenguaje claro.
- Tener a alguien (Cora) que le responda dudas cuando las tenga.
- No pagar de más, ni perder deducciones.
- Tranquilidad: saber que un profesional respalda lo que el sistema hace.
- Presentar sus declaraciones (mensual y anual) sin complicaciones.

---

## 24. Alcances del producto

**El primer release cubre:**
- Regímenes RESICO, PFAE y Arrendamiento.
- Personas físicas (no morales).
- Lectura de XML, PDF, tickets (imagen), estados de cuenta.
- Clasificación y validación automática.
- Cálculo de ISR, IVA, IEPS, impuestos estatales (ISN, ISH).
- Depreciación de activos.
- Emisión de CFDIs con PAC.
- Autofacturación de tickets (5 niveles de servicio).
- Declaraciones mensual y anual.
- Deducciones personales.
- Cora (asistente conversacional).
- Consejos y notificaciones proactivas.
- Reportes.

---

## 25. Límites del producto

**Lo que Tzol NO hace (al menos en el primer release):**
- NO atiende personas morales (empresas/sociedades).
- NO sustituye al contador en casos complejos (los deriva a humano).
- NO toma decisiones fiscales por el usuario sin su aprobación.
- NO presenta declaraciones sin que el usuario revise y confirme.
- NO sugiere prácticas ilegales bajo ninguna circunstancia.
- NO maneja (todavía) comercio exterior complejo, sucesiones, fusiones.
- NO calcula impuestos con IA (los calcula con código determinista validado).
- NO da asesoría legal (solo fiscal, y deriva lo complejo).

**Casos que SIEMPRE se derivan a un contador humano:**
- Cambios de régimen fiscal.
- Notificaciones o requerimientos del SAT.
- Contribuyente o proveedor en listas 69 / 69-B.
- Importaciones por primera vez.
- Divorcios con bienes arrendados.
- Herencias / cierre de actividad por fallecimiento.
- Clientes en el extranjero.
- Venta de bienes del negocio.
- Optimización patrimonial.

---

## 26. Stack tecnológico

**Frontend:** Next.js 15, React 19, TypeScript, Tailwind, shadcn/ui, TanStack Query, Recharts, React Hook Form, Zod.

**Backend:** Python 3.11, FastAPI, SQLAlchemy 2.0 (async + asyncpg), Pydantic v2, Celery, Redis, tenacity.

**Base de datos:** PostgreSQL 16, pgvector (para el RAG).

**IA:**
- OpenAI text-embedding-3-large (embeddings del RAG, 1536 dimensiones).
- Claude Haiku 4.5 (estructuración de datos, generación de fragmentos RAG).
- Claude Sonnet 4.6 / Opus 4.7 (Cora, generación de respuestas).

**OCR:** Google Document AI (Invoice Parser), Claude visión (tickets).

**Automatización web:** Playwright (autofacturación nivel B).

**Timbrado:** PAC SW Sapien (primario), Finkok (secundario).

**Móvil (fase 2):** React Native + Expo.

**Lo que NO se usa:** LangChain/LlamaIndex (código propio controlable), Selenium (Playwright es superior), bases vectoriales cloud (pgvector ya montado), modelos de embeddings locales (OpenAI disponible).

---

## 27. Modelo de negocio

**Suscripción mensual** con tres niveles:
- **Plan Esencial**: freelancers y emprendedores que inician. Funciones básicas.
- **Plan Profesional**: profesionistas y pequeños negocios. Incluye autofacturación, emisión de CFDIs, Cora ilimitado.
- **Plan Empresa**: PyMEs con mayor volumen. Atención preferente, reportes avanzados, soporte de contadores.

---

## 28. Diferenciadores vs. competencia

**Competencia principal:** Konta (Búho Contable), SinConta, Heru.

**Diferenciadores de Tzol:**
1. **IA protagonista, no decorativa.** En Tzol la IA lee, clasifica, calcula, sugiere y conversa. En la competencia es complemento.
2. **Supervisión profesional real.** Contadora certificada que valida y respalda. No solo software.
3. **Diseño humano y cálido.** Cora hace la contabilidad cercana, no intimidante.
4. **Autofacturación de tickets que funciona.** Donde la competencia falla, Tzol invierte (5 niveles de servicio, directorio que crece).
5. **Atención disponible 24/7.** Resuelve el principal dolor de la competencia (contadores saturados).
6. **Identidad cultural mexicana.** Marca con raíz maya, orgullo regional.
7. **Educación fiscal integrada.** El usuario aprende, no solo paga.

---

## 29. Estado actual y roadmap

**Completado:**
- Definición de producto, visión, arquitectura.
- Naming y branding (Tzol).
- Base de conocimiento fiscal (Excel maestro, 19 hojas, validado).
- Módulo de lectura de documentos (XML, PDF, tickets).
- Directorio inicial de 200 comercios.
- Decisión de PAC (SW Sapien).

**En desarrollo:**
- RAG (base de conocimiento vectorizada).
- Base de datos definitiva.
- Módulo de autofacturación.
- Frontend (diseño y construcción).
- Documentación de conocimiento por la contadora (FAQ, casos, consejos).

**Por hacer:**
- Motor de cálculo fiscal completo (basado en Cédulas Búho).
- Integración con PAC para emisión.
- Cora (chat) conectado al RAG.
- Sistema de declaraciones.
- App móvil (fase 2).
- Expansión a personas morales (fase futura).
- Expansión a LATAM (visión).

---

## 30. Glosario de términos del proyecto

- **Tzol**: nombre del producto. Maya yucateco = "ordenar".
- **Cora**: asistente conversacional de IA del producto.
- **RAG**: Retrieval-Augmented Generation. La base de conocimiento que alimenta a Cora.
- **RESICO**: Régimen Simplificado de Confianza (personas físicas, ingresos hasta $3.5M anuales).
- **PFAE**: Persona Física con Actividad Empresarial y Profesional.
- **Arrendamiento**: régimen 606, para quienes rentan inmuebles.
- **CFDI**: Comprobante Fiscal Digital por Internet (factura electrónica).
- **CFDI Global**: factura que agrupa ventas al público en general de un periodo.
- **PAC**: Proveedor Autorizado de Certificación (timbra los CFDIs).
- **PG**: Público en General (operaciones sin RFC específico).
- **IVA / ISR / IEPS**: impuestos mexicanos (valor agregado / renta / especial sobre producción y servicios).
- **UMA**: Unidad de Medida y Actualización (referencia para topes).
- **Cédula Búho**: hojas de cálculo de la contadora socia que sirven como especificación del motor de cálculo.
- **Matcher**: componente que identifica un comercio en el directorio.
- **Graceful degradation**: principio de siempre dar la mejor respuesta posible, nunca dejar al usuario sin opción.
- **Listas 69 / 69-B**: listas negras del SAT de contribuyentes con operaciones inexistentes o presuntas.

---

*Documento maestro de Tzol — versión 1.0. Mantener actualizado conforme el proyecto evolucione.*
