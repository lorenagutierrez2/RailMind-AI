# RailMind AI

Centro inteligente de análisis ferroviario asistido por
inteligencia artificial agéntica.

Proyecto académico | Máster Universitario en Inteligencia
Artificial | Universidad Camilo José Cela (UCJC).

## 1. Descripción

RailMind AI es una aplicación de análisis y monitorización
de la red ferroviaria española que integra datos ferroviarios,
detección estadística de anomalías, agentes de inteligencia
artificial y recuperación de documentación mediante RAG.

La aplicación proporciona una visión centralizada de las
posiciones de los trenes, los retrasos, las incidencias y
la calidad de los datos disponibles.

El sistema funciona como herramienta de apoyo al análisis
y no como sistema operativo de control ferroviario.

## 2. Funcionalidades

- Integración de datos procedentes de diferentes APIs ferroviarias.
- Almacenamiento y procesamiento de capturas locales.
- Análisis exploratorio de datos.
- Detección de retrasos anómalos mediante IQR.
- Priorización de incidencias según las rutas afectadas.
- Agente inteligente desarrollado con CrewAI.
- Integración de herramientas mediante MCP.
- Modelo de lenguaje local mediante Ollama.
- Recuperación documental mediante RAG y ChromaDB.
- Guardrails de entrada y salida.
- Visualización geográfica interactiva.
- Asistente conversacional en lenguaje natural.
- Monitorización de rendimiento, uso del modelo y calidad del dato.
- Pruebas automatizadas mediante Pytest.

## 3. Arquitectura

```text
RadarDeTrenes | Trenalia | Renfe Data
                   |
                   v
          Ingesta de datos
                   |
                   v
           Capturas JSON
                   |
                   v
       Limpieza y procesamiento
                   |
                   v
         Datos Parquet y JSON
                   |
                   v
          Deteccion IQR
                   |
                   v
            Herramientas MCP
                   |
                   v
Documentacion -> RAG -> Agente CrewAI
                    |         |
                 ChromaDB    Ollama
                              |
                              v
                      Interfaz Streamlit
                              |
                              v
                     Monitorizacion SQLite
```

## 4. Stack tecnológico

| Componente | Tecnología |
|---|---|
| Lenguaje | Python 3.12 |
| Procesamiento de datos | Pandas, NumPy |
| Almacenamiento analítico | Apache Parquet, JSON |
| Análisis exploratorio | Jupyter, Matplotlib, Seaborn |
| Detección de anomalías | Rango intercuartílico (IQR) |
| Agentes de IA | CrewAI |
| Comunicación con herramientas | MCP, FastMCP |
| Modelo de lenguaje | Llama 3.1 8B |
| Ejecución local de modelos | Ollama |
| Embeddings | BGE-M3 |
| Base de datos vectorial | ChromaDB |
| Interfaz de usuario | Streamlit |
| Visualización interactiva | Plotly |
| Monitorización | SQLite |
| Validación y pruebas | Pytest |

## 5. Estructura del repositorio

```text
RailMind-AI/
├── .streamlit/
│   └── config.toml
├── data/
│   ├── raw/
│   ├── processed/
│   └── knowledge_base/
├── docs/
├── notebooks/
│   ├── 01_railway_eda.ipynb
│   └── 02_anomaly_detection.ipynb
├── src/
│   ├── ingestion/
│   ├── processing/
│   ├── analytics/
│   ├── agents/
│   ├── rag/
│   ├── monitoring/
│   └── ui/
├── tests/
├── .env.example
├── .gitignore
├── app.py
├── requirements.txt
└── README.md
```

## 6. Requisitos previos

- Python 3.12.
- Git.
- Ollama instalado.
- Recursos suficientes para ejecutar los modelos locales.
- Conexión a Internet para descargar las dependencias,
  los modelos y, opcionalmente, actualizar los datos.

La aplicación ha sido desarrollada y probada en Windows.

## 7. Instalación

Desde la carpeta raíz del repositorio, ejecutar los
siguientes comandos en PowerShell.

### Crear el entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Instalar las dependencias

```powershell
python -m pip install -r requirements.txt
```

### Configurar las variables de entorno

Si todavía no existe el archivo `.env`:

```powershell
Copy-Item .env.example .env
```

Configuración básica:

```env
LLM_MODEL=ollama/llama3.1:8b
OLLAMA_BASE_URL=http://localhost:11434
```

Las variables de entorno se mantienen fuera del código
para facilitar la configuración y proteger posibles secretos.

### Descargar los modelos de Ollama

```powershell
ollama pull llama3.1:8b
ollama pull bge-m3
```

Ollama debe encontrarse en ejecución antes de utilizar
el agente o generar los embeddings.

### Inicializar la base de conocimiento

```powershell
python -m src.rag.knowledge_base
```

Este comando genera los embeddings de la documentación
y los almacena localmente en ChromaDB.

El índice vectorial no se versiona en Git, ya que puede
regenerarse a partir del fichero documental.

## 8. Ejecución de la aplicación

```powershell
python -m streamlit run app.py
```

Abrir en el navegador:

http://localhost:8501

La interfaz proporciona tres módulos principales:

### Estado de la red

- Indicadores ferroviarios.
- Mapa interactivo de trenes.
- Filtros por tipo de servicio y retraso.
- Distribución de retrasos.
- Anomalías estadísticas.
- Incidencias ferroviarias.

### Asistente IA

Permite realizar consultas sobre los datos disponibles
y la documentación de la base de conocimiento.

Ejemplos:

- ¿Qué trenes presentan retrasos anómalos?
- ¿Qué incidencias afectan a varias rutas?
- ¿Cuál es el retraso medio por tipo de servicio?
- ¿Qué normativa contempla las responsabilidades ante
  perturbaciones ferroviarias?

### Monitorización

- Número de peticiones.
- Peticiones exitosas, erróneas y rechazadas.
- Latencia media y percentil 95.
- Consumo registrado de tokens.
- Llamadas exitosas al modelo.
- Historial de peticiones.
- Antigüedad de las capturas.
- Completitud y calidad de los datos.
- Cobertura y tasa de anomalías.

Las métricas de las consultas se almacenan localmente
en SQLite.

## 9. Actualización de los datos ferroviarios

La aplicación permite trabajar con datos almacenados
localmente y obtener nuevas capturas de las APIs.

### Adquisición de datos

```powershell
python -m src.ingestion.api_client
```

### Evaluación de calidad

```powershell
python -m src.ingestion.data_quality
```

### Limpieza y transformación

```powershell
python -m src.processing.clean_data
```

### Detección de anomalías

```powershell
python -m src.analytics.anomaly_detection
```

Los datos procesados se almacenan en `data/processed/`.

La aplicación utiliza las últimas capturas disponibles.
La ejecución de Streamlit no implica una actualización
continua de las fuentes en tiempo real.

## 10. Detección de anomalías

La detección se realiza mediante el rango intercuartílico
(IQR), calculando umbrales independientes para cada tipo
de servicio.

```text
IQR = Q3 - Q1

Limite superior = Q3 + 1.5 * IQR
```

Se considera anómalo un retraso que supera el límite
superior correspondiente a su grupo.

Las observaciones sin información suficiente se clasifican
como no evaluadas.

Una anomalía estadística no implica necesariamente
una incidencia de seguridad ferroviaria.

## 11. Sistema RAG

La base de conocimiento contiene fragmentos documentales
con sus identificadores, contenido y metadatos de origen.

La recuperación utiliza embeddings BGE-M3 y una colección
vectorial persistente de ChromaDB.

El agente dispone de una herramienta MCP de búsqueda
documental que limita los resultados a tres fragmentos
y aplica un umbral de distancia coseno de 0,65.

Cuando no se recupera información suficientemente relevante,
el sistema devuelve una advertencia sobre la ausencia
de evidencia documental.

### Evaluación

```powershell
python -m src.rag.evaluate_rag
```

Resultados de la evaluación inicial sobre cinco consultas:

| Métrica | K = 3 | K = 5 |
|---|---:|---:|
| Mean Precision@K | 0.40 | 0.24 |
| Mean Recall@K | 1.00 | 1.00 |
| Hit Rate@K | 1.00 | 1.00 |

Estos resultados corresponden a un conjunto reducido
de consultas de evaluación y no garantizan la misma
calidad para todas las posibles preguntas.

## 12. Guardrails y seguridad

El sistema incorpora controles orientados a:

- Validar la longitud y el contenido de las consultas.
- Rechazar determinados patrones de prompt injection.
- Evitar la exposición de credenciales.
- Restringir las referencias documentales a fuentes
  autorizadas.
- Distinguir entre información histórica y actual.
- Limitar al agente a herramientas de consulta.
- Evitar instrucciones de control de la circulación.

Estos mecanismos reducen determinados riesgos, pero
no garantizan la eliminación completa de alucinaciones,
ataques de prompt injection o errores de interpretación.

## 13. Pruebas automatizadas

Para ejecutar la batería completa de pruebas:

```powershell
python -m pytest -v
```

Resultado de la validación local:

| Componente | Pruebas superadas |
|---|---:|
| Detección de anomalías | 8/8 |
| Guardrails | 16/16 |
| Filtrado documental RAG | 3/3 |
| Monitorización | 8/8 |
| Total | 35/35 |

Las pruebas utilizan datos sintéticos, simulaciones
y bases de datos temporales cuando corresponde.

No requieren ejecutar consultas reales al modelo
de lenguaje.

## 14. Fuentes de datos y documentación

### Datos ferroviarios

- Renfe Data: https://data.renfe.com/
- RadarDeTrenes: https://radardetrenes.com/docs
- Trenalia: https://trenalia.org/api

### Base de conocimiento

- Boletín Oficial del Estado (BOE).
- EUR-Lex.
- Adif.
- Documentación técnica de las fuentes ferroviarias.

Los enlaces y metadatos documentales se encuentran
en `data/knowledge_base/railway_knowledge.json`.

Los datos y documentos externos pertenecen a sus
respectivos titulares y están sujetos a sus condiciones
de uso y atribución.

## 15. Limitaciones

- Dependencia de la disponibilidad y calidad de las
  fuentes externas.
- Información almacenada que puede quedar desactualizada.
- Posibilidad de retrasos sin información disponible.
- La detección IQR identifica anomalías estadísticas,
  no determina sus causas.
- Latencia asociada a la ejecución local del LLM.
- Limitaciones de razonamiento y recuperación documental.
- Ausencia de control operativo sobre la infraestructura
  ferroviaria.

RailMind AI es un prototipo académico de apoyo al análisis.
No sustituye los sistemas oficiales de control ferroviario
ni los procedimientos de seguridad aplicables.

## 16. Autora

Lorena Gutiérrez Jiménez

Máster Universitario en Inteligencia Artificial
Universidad Camilo José Cela (UCJC)

2026
## 17. Reproducción de los datos

Las capturas ferroviarias completas y los archivos
procesados se conservan localmente y no se distribuyen
en el repositorio.

Antes de iniciar la aplicación por primera vez tras
clonar el repositorio, ejecutar:

```powershell
python -m src.ingestion.api_client
python -m src.processing.clean_data
python -m src.analytics.anomaly_detection
python -m src.rag.knowledge_base
```

La obtención de nuevas capturas depende de la
disponibilidad de las fuentes externas.

Origen de los datos: Renfe Operadora y Adif, mediante
Renfe Data, RadarDeTrenes y Trenalia.

Condiciones de reutilización:

- https://data.renfe.com/legal
- https://radardetrenes.com/docs
- https://trenalia.org/api
- https://trenalia.org/legal


## 18. Ejecución mediante Docker Compose

RailMind AI dispone de una arquitectura contenerizada que permite
reproducir su entorno de ejecución.

### Servicios

| Servicio | Función |
|---|---|
| railmind | Aplicación Streamlit, análisis ferroviario, agente y monitorización |
| ollama | Servicio de inferencia local de modelos de lenguaje |
| ollama-init | Preparación inicial de los modelos requeridos |

### Requisitos

- Docker.
- Docker Compose.
- Conexión a Internet para las descargas iniciales.
- Recursos suficientes para ejecutar los modelos localmente.

### Arranque

From the repository root:

    docker compose up --build -d

Aplicación disponible en:

http://localhost:8502

Durante el primer arranque se descargan los modelos Llama 3.1 8B
y BGE-M3. El proceso de inicialización prepara los datos ferroviarios
si es necesario y construye el índice documental.

### Comprobación de servicios

    docker compose ps -a

### Registros de ejecución

    docker compose logs --tail 100 railmind

### Tests dentro del contenedor

    docker compose exec railmind python -m pytest -q

### Detención

    docker compose down

Los modelos, el índice vectorial y las métricas de monitorización
se conservan mediante volúmenes persistentes. Los datos ferroviarios
se almacenan en directorios locales vinculados al contenedor.

## 19. Integración y entrega continua (CI/CD)

El proyecto incluye un pipeline automatizado mediante GitHub Actions,
definido en:

    .github/workflows/ci-cd.yml

El pipeline realiza las siguientes operaciones:

1. Obtención del código fuente.
2. Validación de Docker Compose.
3. Construcción de la imagen Docker.
4. Ejecución de los tests automatizados.
5. Comprobación HTTP del arranque de Streamlit.
6. Publicación de la imagen en GitHub Container Registry
   tras los cambios en la rama main.

El registro de imágenes utilizado es:

    ghcr.io/lorenagutierrez2/railmind-ai

Las imágenes se versionan mediante la etiqueta latest y el
identificador del commit correspondiente.

El pipeline implementa integración continua y distribución
automatizada de artefactos, sin realizar un despliegue automático
en un entorno de producción.

## 20. Infraestructura como código (IaC)

Se incluye una propuesta de infraestructura reproducible en AWS
mediante CloudFormation:

    infra/railmind-aws.yaml

La plantilla define:

- Virtual Private Cloud (VPC).
- Subred y conectividad de red.
- Instancia Amazon EC2.
- Security Group sin reglas de entrada públicas.
- Roles y permisos IAM para AWS Systems Manager.
- Almacenamiento persistente cifrado.
- Inicialización automatizada de Docker y de la aplicación.

La validación estática se realiza mediante cfn-lint y GitHub Actions:

    .github/workflows/iac-validation.yml

La infraestructura se presenta como propuesta de despliegue.
No se han aprovisionado recursos reales en AWS.

## 21. Observabilidad y limitaciones operativas

El sistema incorpora monitorización de peticiones, errores,
rechazos, latencia, consumo de tokens y calidad de los datos.

La inferencia local depende de los recursos disponibles en el
equipo. La ejecución de modelos de lenguaje mediante CPU puede
presentar tiempos de respuesta elevados.

Los guardrails validan las consultas y las respuestas, restringen
las referencias externas no autorizadas y pueden solicitar la
reformulación de una respuesta antes de entregarla al usuario.

Estas validaciones complementan, pero no garantizan por sí solas,
la exactitud semántica de todas las respuestas del modelo.

RailMind AI es un prototipo académico de análisis y apoyo a la
decisión. No constituye un sistema operativo de control de la
circulación ferroviaria ni sustituye a los operadores autorizados.
