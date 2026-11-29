![Logo ScienLac](static/images/logo.png)

# ScienLac

Herramienta para extraer, procesar y visualizar información científica de grupos de investigación de CvLAC, GrupLAC y Scopus.

Repositorio oficial: [github.com/JarbyDaniel/ScienLac](https://github.com/JarbyDaniel/ScienLac)

---

## ¿Qué incluye?

- **Extractor CvLAC/GrupLAC:** obtiene perfiles de investigadores y grupos.
- **Extractor Scopus:** obtiene autores y productos científicos.
- **Panel de análisis:** explora los datos y genera gráficas e indicadores.
- **Procesos de datos:** descarga, prepara y actualiza la información desde la interfaz.

---

## Instalación rápida

No necesita conocimientos técnicos ni instalar Python o PostgreSQL.

1. Instale **Docker Desktop** una sola vez:
   https://www.docker.com/products/docker-desktop/
2. Abra Docker Desktop y espere a que esté funcionando.
3. Haga doble clic en el iniciador de su sistema:
   - **Windows:** `Iniciar_ScienLac.bat`
   - **Mac:** `Iniciar_ScienLac.command`
   - **Linux:** `Iniciar_ScienLac.sh`

ScienLac abrirá el navegador automáticamente en:

**http://localhost:5000**

La primera vez puede tardar varios minutos. Los datos de ejemplo ya están incluidos.

Para detenerlo, ejecute `Detener_ScienLac` del mismo sistema operativo.

> La guía paso a paso está en [LEEME.txt](LEEME.txt).

---

## ¿Cómo se usa?

### Extractor CvLAC/GrupLAC

1. Abra **Extractor**.
2. Pegue el enlace del CvLAC o GrupLAC.
3. Presione el botón de extracción.

No requiere credenciales.

### Scopus

1. Abra **Scopus**.
2. Ingrese el **Apikey** y el **Token institucional**.
3. Consulte el autor o producto que desea extraer.

Las credenciales de Scopus son suministradas por Scopus y su institución.

### Panel de análisis

Abra **Panel** para explorar los datos y consultar gráficas, indicadores y redes de colaboración.

### Actualizar datos

1. Vaya a **Inicio > Procesos de datos**.
2. Pulse **Actualizar todo**.
3. Cuando termine, pulse **Reiniciar interfaz**.

Si solo desea extraer datos de CvLAC/GrupLAC, use el **Extractor**. Si desea extraer datos de Scopus, necesita las credenciales correspondientes.

---

## Requisitos

- Docker Desktop (recomendado para todos los usuarios).
- Conexión a Internet la primera vez.
- Credenciales de Scopus solo para extraer información de Scopus.

---

## Para desarrolladores

Repositorio:

```bash
git clone https://github.com/JarbyDaniel/ScienLac.git
cd ScienLac
```

Con Docker:

```bash
docker compose up --build -d
```

Ejecución local (requiere Python 3.15 y PostgreSQL 19):

```bash
pip install -r requirements.txt
python orchestator.py
```

La aplicación quedará disponible en `http://localhost:5000`.

Servicios incluidos:

| Servicio | Dirección |
| --- | --- |
| Menú principal | http://localhost:5000 |
| Extractor CvLAC/GrupLAC | http://localhost:5000/scienti/ |
| Extractor Scopus | http://localhost:5000/scopus/ |
| Panel de análisis | http://localhost:5000/dashboard/ |
| PostgreSQL | localhost:5433 |

Para detener los servicios:

```bash
docker compose down
```

Para borrar también los datos guardados:

```bash
docker compose down -v
```

---

## Solución de problemas

- **Docker no inicia:** abra Docker Desktop y espere a que esté listo.
- **La primera ejecución tarda:** es normal; debe descargar y preparar los componentes.
- **El navegador no abre:** entre manualmente a http://localhost:5000.
- **El puerto 5000 está ocupado:** cierre el programa que lo esté usando y vuelva a iniciar ScienLac.

---

## Autores

- [Jarby Daniel Salazar Galindez](https://www.github.com/jarbydaniel)
- [Edison Alexander Mosquera Perdomo](https://www.github.com/alexper11)

## Licencia

[MIT](https://choosealicense.com/licenses/mit/)
