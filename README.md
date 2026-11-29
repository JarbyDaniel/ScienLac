![logo_ScienGroup](https://github.com/JarbyDaniel/ResearchGroupsDashboard/assets/61321403/8a5a4539-cc4d-4e00-a50e-179eb20ca3c8)


# ScienLac - Panel de Análisis de Grupos de Investigación

Programa científico para el análisis y la visualización bibliométrica de la producción científica de grupos de investigación del departamento del Cauca.

Características principales:
- Extrae datos de investigadores y grupos de investigación desde CvLAC, GrupLAC y Scopus, de forma masiva o bajo demanda.
- Busca y elimina documentos duplicados.
- Preprocesa los datos.
- Empareja los datos de GrupLAC y Scopus.
- Genera gráficas para la visualización de los datos.
- Construye redes de colaboración.
- Incluye interfaces gráficas de usuario.

Video instructivo: https://youtu.be/tdp8FPcWMco

---

## Instalación rápida (sin conocimientos técnicos)

1. Instale **Docker Desktop** una sola vez:
   https://www.docker.com/products/docker-desktop/
2. Abra Docker Desktop y espere a que indique que está funcionando.
3. Haga doble clic en el iniciador de su sistema:
   - Windows: `Iniciar_ScienLac.bat`
   - Mac: `Iniciar_ScienLac.command`
   - Linux: `Iniciar_ScienLac.sh`

ScienLac abrirá el navegador automáticamente en
http://localhost:5000. La primera vez puede tardar varios minutos; las
siguientes veces será más rápido.

No necesita instalar Python, PostgreSQL ni usar la terminal. Los datos de
ejemplo ya están incluidos. Para detenerlo, use `Detener_ScienLac` del mismo
sistema operativo. La guía completa está en [LEEME.txt](LEEME.txt).

---

## Instalación manual (opcional)
> **Importante:**
> ***Esta versión funciona con Python 3.15 y requiere [PostgreSQL 19](https://www.postgresql.org/download/).*** *Si desea usar una herramienta gráfica para administrar PostgreSQL, se recomienda instalar [PgAdmin 4](https://www.pgadmin.org/download/).*

Para instalar el proyecto, clone la versión más reciente del repositorio ejecutando el siguiente comando:

```bash
    git clone https://github.com/JarbyDaniel/ResearchGroupsDashboard.git
```

Dentro de la carpeta generada, instale las librerías necesarias:

```bash
    pip install -r requirements.txt
```

---

## Docker

Todo el conjunto de servicios (PostgreSQL 19 y una interfaz web unificada sobre Python 3.15
que incluye los extractores y el panel de análisis) se puede iniciar con Docker
Compose. Las bases de datos se crean a partir de los respaldos de [BD/](BD/) la
primera vez que se inicializa el volumen.

> **Nota:**
> Si actualiza una instalación existente desde PostgreSQL 15, el volumen de base
> de datos anterior no es compatible con PostgreSQL 19. Ejecute
> `docker compose down -v` para recrearlo desde los respaldos, o migre los datos
> con `pg_upgrade` antes de iniciar la nueva versión.

```bash
    cp .env.example .env
    docker compose up --build -d
```

Servicios:

| Servicio | URL | Descripción |
| --- | --- | --- |
| Menú principal | http://localhost:5000 | Punto de entrada de toda la aplicación |
| Scienti | http://localhost:5000/scienti/ | Extractor de CvLAC/GrupLAC |
| Scopus | http://localhost:5000/scopus/ | Extractor de Scopus |
| Panel | http://localhost:5000/dashboard/ | Panel de análisis bibliométrico |
| PostgreSQL | localhost:5433 | Usuario `postgres`, contraseña `admin` |

Los datos generados por la extracción y el preprocesamiento se guardan en el
volumen `scienlac_dashboard_data`. Para empezar desde cero, incluidas las bases
de datos:

```bash
    docker compose down -v
```

Para las credenciales de Scopus, defina `SCOPUS_API_KEY` y
`SCOPUS_INST_TOKEN` en `.env` (o cree `scopus/key.txt` si ejecuta el proyecto
sin Docker).

## Orquestador

`orchestator.py` solo inicia y supervisa la aplicación unificada:

```bash
    python orchestator.py
```

Opciones: `--no-restart`, `--no-seed`, `--no-db-wait` y `--db-timeout`.
La extracción y el preprocesamiento no se ejecutan desde el orquestador; se
inician desde el menú principal.

### Ejecución de procesos desde la página de inicio

El menú principal incluye el panel **Procesos de datos** para ejecutar, sin usar
la terminal:

- **Descargar datos** (`main.py`).
- **Preparar datos** (`preprocessing.py`).
- **Actualizar todo** (extracción + preprocesamiento).

Las credenciales de Scopus se pueden ingresar para una ejecución puntual (no se
guardan) o configurar en `.env`. El panel muestra el estado y los registros en
vivo, permite detener el proceso y, después del preprocesamiento, ofrece un
botón para reiniciar la interfaz y cargar los nuevos archivos CSV en el panel.

Dentro de Docker se usa la misma interfaz; `docker compose logs -f app` muestra
los registros de la aplicación.

La conexión a la base de datos se puede configurar con `DB_HOST`, `DB_PORT`,
`DB_USER`, `DB_PASSWORD` y `CVLAC_DATABASE_URL` / `GRUPLAC_DATABASE_URL` /
`SCOPUS_DATABASE_URL` (o `CVLAC_DB`, `GRUPLAC_DB`, `SCOPUS_DB`). Si ejecuta el
orquestador en el equipo anfitrión contra la base de datos de Docker, use
`DB_HOST=localhost DB_PORT=5433`.

---

## Contenido
- Base de datos para CvLAC, GrupLAC y Scopus.
- Extractor de datos de GrupLAC y CvLAC.
- Extractor de datos de Scopus.
- Panel de análisis bibliométrico.

## Base de datos para CvLAC, GrupLAC y Scopus

Los archivos generados durante la extracción de datos usados por el panel se
guardan en el directorio [dashboard/assets/data/](dashboard/assets/data/).

Además, las bases de datos de la información extraída de forma masiva para el
departamento del Cauca en CvLAC, GrupLAC y Scopus están disponibles en el
directorio [BD/](BD/).

## Extractor de datos de GrupLAC y CvLAC

Esta herramienta extrae datos de las aplicaciones CvLAC y GrupLAC, pertenecientes
al sistema Scienti de Colombia. Para usarla, ingrese el enlace del CvLAC o
GrupLAC de interés y la plataforma extraerá la información pública disponible en
el sistema.

Se recomienda que cualquier persona que utilice esta herramienta lea
detenidamente la [política de privacidad y los términos de uso](https://minciencias.gov.co/ciudadano/terminosycondiciones-datospersonales)
definidos por MinCiencias, que establecen las pautas y normas para el uso ético
de los datos.

## Extractor de datos de Scopus

Esta herramienta extrae datos de la plataforma Scopus. Requiere el registro de
una clave API (Apikey) suministrada por Scopus y un token avalado por la
institución.

> **Nota:**
> Para realizar extracción masiva de datos, cree un archivo de texto llamado
> `key.txt` en el directorio [scopus/](scopus/). En la primera línea escriba la
> Apikey y en la siguiente el Token correspondiente.

## Panel de análisis

El panel integra una sección llamada "Explorar datos" para inspeccionar los datos
obtenidos y preprocesados por los sistemas de extracción; además, integra dos
secciones para el análisis y la visualización de los datos provenientes de
GrupLAC y Scopus. El panel hace parte de un proyecto científico para el análisis
y la visualización bibliométrica de grupos de investigación del departamento del
Cauca, desarrollado por Jarby Daniel Salazar Galindez y Edison Alexander Mosquera
Perdomo. El panel busca ser un asistente para los actores del Sistema Regional de
Ciencia, Tecnología e Innovación del Cauca.

---

## Instrucciones para ejecutar el proyecto

Inicie la aplicación con el orquestador:

```bash
    python orchestator.py
```

Abra `127.0.0.1:5000` para acceder al menú principal. Desde
**Inicio > Procesos de datos** puede ejecutar la extracción masiva (`main.py`),
el preprocesamiento (`preprocessing.py`) o el flujo completo. El mismo menú da
acceso al extractor de CvLAC/GrupLAC, al extractor de Scopus y al panel de
análisis.

En Docker, inicie todo con `docker compose up --build -d` y use la misma página
de inicio en `http://localhost:5000`.

---

Para verificar la consistencia entre los datos extraídos y los datos registrados
en las plataformas CvLAC y GrupLAC, ejecute el siguiente comando:

```bash
  python testing_main.py
```

Tenga en cuenta que la verificación se realiza con respecto a los archivos CSV
que debe generar manualmente. Para ello, reemplace y siga la estructura de los
archivos de [CvLAC](cvlac/testing/testing_cvlac) y
[GrupLAC](cvlac/testing/testing_gruplac).

---

> **Nota:**
> Para ampliar el uso del proyecto a otros departamentos de Colombia, use la
> [búsqueda de grupos por departamento](https://scienti.minciencias.gov.co/ciencia-war/BusquedaGrupoXDepartamento.do)
> de Minciencias para elegir el departamento de interés y reemplace la URL
> utilizada en el archivo `main.py`.

Ejemplo usado para el departamento del Cauca:

```python
lista_gruplac=Extractor.get_gruplac_list('https://scienti.minciencias.gov.co/ciencia-war/busquedaGrupoXDepartamentoGrupo.do?codInst=&sglPais=COL&sgDepartamento=CA&maxRows=15&grupos_tr_=true&grupos_p_=1&grupos_mr_=130')
```

---

> **Advertencia:**
> *Debido al gran volumen de datos utilizado, para evitar problemas de caché se
> recomienda desplegar el proyecto desde una ventana privada del navegador.*

---

## Autores

- [Jarby Daniel Salazar Galindez](https://www.github.com/jarbydaniel)
- [Edison Alexander Mosquera Perdomo](https://www.github.com/alexper11)

## Licencia

[MIT](https://choosealicense.com/licenses/mit/)
