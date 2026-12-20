# Sistema de Votaciones — API RESTful

API para gestionar un sistema de votaciones: registra votantes y candidatos, garantiza que cada votante emita **un único voto** y entrega estadísticas de los resultados.

**Tecnologías:** Python 3.12 · FastAPI · SQLAlchemy 2.0 · PostgreSQL 17 · Pydantic · JWT · pytest

---

## Contenido

- [Instalación y ejecución local](#instalación-y-ejecución-local)
  - [Problemas comunes](#problemas-comunes)
- [Autenticación](#autenticación)
- [Endpoints](#endpoints)
- [Ejemplos de uso con curl](#ejemplos-de-uso-con-curl)
- [Capturas de las estadísticas](#capturas-de-las-estadísticas)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Pruebas](#pruebas)
- [Mejoras futuras](#mejoras-futuras)

---

## Instalación y ejecución local

### Requisitos

- Python 3.10 o superior (desarrollado con 3.12)
- PostgreSQL 14 o superior, corriendo en `localhost:5432`
- Git (o descarga el ZIP desde el botón **Code** de GitHub)

> ¿Algo falla? Revisa [Problemas comunes](#problemas-comunes).

### Pasos

**1. Clonar el repositorio**

```bash
git clone https://github.com/MiguelG7-art/api-sistema-votos.git
cd api-sistema-votos
```

**2. Crear el entorno virtual e instalar dependencias**

```bash
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

**3. Crear la base de datos**

```bash
psql -U postgres -h localhost -c "CREATE DATABASE voting_db;"
```

O desde **pgAdmin**: clic derecho en **Databases → Create → Database…**, nombre `voting_db`.

**4. Configurar las variables de entorno**

```bash
# Windows
copy .env.example .env
# Linux / macOS
cp .env.example .env
```

Edita `.env` si tu usuario o contraseña de PostgreSQL no son `postgres` / `postgres`. Para `JWT_SECRET_KEY` genera una clave propia:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**5. Ejecutar la API**

```bash
uvicorn app.main:app --reload
```

Las tablas se crean automáticamente al arrancar.

- **Swagger (documentación interactiva):** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

**6. (Opcional) Cargar datos de demostración**

```bash
python -m scripts.seed
```

Carga 3 candidatos, 10 votantes y 8 votos. **Vacía las tablas antes de cargar.**

### Problemas comunes

| Síntoma | Causa | Solución |
|---|---|---|
| `psql` no se reconoce como comando (Windows) | PostgreSQL no está en el PATH | Usa la ruta completa: `& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -h localhost -c "CREATE DATABASE voting_db;"` (cambia `17` por tu versión), o crea la base desde pgAdmin |
| `la ejecución de scripts está deshabilitada en este sistema` al activar el entorno (PowerShell) | Política de ejecución de PowerShell | Ejecuta una vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, o usa el entorno sin activarlo: `venv\Scripts\python -m pip install -r requirements.txt` y `venv\Scripts\python -m uvicorn app.main:app --reload` |
| `python` no se reconoce como comando (Windows) | El instalador registró el lanzador `py` | Usa `py -m venv venv` |
| `password authentication failed for user "postgres"` | Tu PostgreSQL tiene otra contraseña | Cámbiala en `DATABASE_URL` dentro de `.env`: `postgresql+psycopg2://postgres:TU_CONTRASEÑA@localhost:5432/voting_db` |
| `UnicodeDecodeError: 'utf-8' codec can't decode byte…` o `No se pudo conectar a PostgreSQL` (Windows) | Contraseña incorrecta o base inexistente. Con PostgreSQL en español, `psycopg2` no puede leer el mensaje de error del servidor (viene con tildes) y muestra este error en su lugar | Revisa la contraseña en `DATABASE_URL` y que exista la base `voting_db` (paso 3) |
| `database "voting_db" does not exist` | Falta el paso 3 | Crea la base de datos `voting_db` |
| `connection refused` / `could not connect to server` | PostgreSQL no está corriendo | Inicia el servicio de PostgreSQL (en Windows: **Servicios → postgresql-x64-XX → Iniciar**) |
| `ValidationError` … `Field required` al arrancar | Falta el archivo `.env` o una variable | Repite el paso 4 (`copy .env.example .env`) |
| `ModuleNotFoundError: No module named 'app'` | El comando se ejecutó fuera de la carpeta del proyecto | Ejecuta los comandos desde la raíz del repositorio (donde está `requirements.txt`) |
| `TypeError: unsupported operand type(s) for \|` | Versión de Python menor a 3.10 | Instala Python 3.10 o superior |
| `[Errno 10048]` / `address already in use` | Otro programa usa el puerto 8000 | Usa otro puerto: `uvicorn app.main:app --reload --port 8001` |
| `401 Unauthorized` en Swagger | Falta el token o venció (dura 60 minutos) | Clic en **Authorize** con `admin` / `admin123` (si aparece **Logout**, primero cierra sesión) |

---

## Autenticación

La API usa **JWT** con un único usuario administrador, configurado en `.env`.

| Credencial de prueba | Valor |
|---|---|
| Usuario | `admin` |
| Contraseña | `admin123` |

**En Swagger:** clic en **Authorize** (arriba a la derecha), escribe el usuario y la contraseña, y Swagger enviará el token en cada petición.

**Con curl:** pide el token en `POST /auth/login` y envíalo en el header `Authorization: Bearer <token>`. El token vence a los 60 minutos.

### ¿Qué está protegido y por qué?

| Acceso | Endpoints | Motivo |
|---|---|---|
| 🌐 Público | `GET /candidates`, `GET /candidates/{id}`, `GET /votes/statistics` | Los candidatos y los resultados de una elección son información pública |
| 🔒 Admin | Todos los de `/voters` | Exponen datos personales (cédula y correo) — Ley 1581 de 2012 (Habeas Data) |
| 🔒 Admin | `POST /candidates`, `DELETE /candidates/{id}` | Modifican datos |
| 🔒 Admin | `POST /votes` | Sin autenticación, cualquiera podría votar en nombre de otro. El admin actúa como jurado de votación |
| 🔒 Admin | `GET /votes` | Muestra quién votó por quién: el voto es secreto |

---

## Endpoints

### Autenticación

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/auth/login` | Obtener un token JWT (formulario `username`, `password`) |

### Votantes 🔒

| Método | Ruta | Descripción | Respuestas |
|---|---|---|---|
| POST | `/voters` | Registrar un votante | 201, 409, 422 |
| GET | `/voters` | Listar votantes (paginación y filtros) | 200 |
| GET | `/voters/{id}` | Detalle de un votante | 200, 404 |
| DELETE | `/voters/{id}` | Eliminar un votante | 204, 404, 409 |

Parámetros de `GET /voters`: `skip` (por defecto 0), `limit` (por defecto 10, máximo 100), `has_voted` (`true`/`false`), `name` (búsqueda parcial, sin distinguir mayúsculas).

### Candidatos

| Método | Ruta | Descripción | Respuestas |
|---|---|---|---|
| POST 🔒 | `/candidates` | Registrar un candidato | 201, 409, 422 |
| GET | `/candidates` | Listar candidatos (paginación y filtros) | 200 |
| GET | `/candidates/{id}` | Detalle de un candidato | 200, 404 |
| DELETE 🔒 | `/candidates/{id}` | Eliminar un candidato | 204, 404, 409 |

Parámetros de `GET /candidates`: `skip`, `limit`, `party` (exacto, sin distinguir mayúsculas), `name` (búsqueda parcial).

### Votos

| Método | Ruta | Descripción | Respuestas |
|---|---|---|---|
| POST 🔒 | `/votes` | Emitir un voto (`voter_id`, `candidate_id`) | 201, 404, 409, 422 |
| GET 🔒 | `/votes` | Listar todos los votos emitidos | 200 |
| GET | `/votes/statistics` | Votos y porcentaje por candidato, y total de votantes que votaron | 200 |

### Códigos de error

| Código | Significado en esta API | Ejemplo |
|---|---|---|
| 401 | Falta el token, es inválido o venció | `GET /voters` sin token |
| 404 | El recurso pedido o referenciado no existe | `POST /votes` con un `candidate_id` inexistente |
| 409 | Los datos son válidos, pero chocan con el estado actual | Votar dos veces; registrar como candidato a un votante; eliminar a quien ya votó |
| 422 | Los datos no tienen el formato correcto | Email inválido, cédula con caracteres no permitidos, `limit=500` |

Todos los errores responden con `{"detail": "..."}`.

---

## Ejemplos de uso con curl

> En Windows usa **Git Bash** para copiar los ejemplos tal cual. En PowerShell, escribe `curl.exe` en lugar de `curl`.

**1. Iniciar sesión y guardar el token**

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -d "username=admin&password=admin123" \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

**2. Registrar un votante**

```bash
curl -X POST http://127.0.0.1:8000/voters \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"document_number": "1.023.456.789", "name": "Ana Gómez", "email": "ana@example.com"}'
```

```json
{"id": 1, "document_number": "1023456789", "name": "Ana Gómez", "email": "ana@example.com", "has_voted": false}
```

La cédula se guarda normalizada, sin puntos.

**3. Registrar un candidato**

```bash
curl -X POST http://127.0.0.1:8000/candidates \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"document_number": "52111222", "name": "Laura Restrepo", "party": "Partido Verde"}'
```

```json
{"id": 1, "document_number": "52111222", "name": "Laura Restrepo", "party": "Partido Verde", "votes": 0}
```

**4. Emitir un voto**

```bash
curl -X POST http://127.0.0.1:8000/votes \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"voter_id": 1, "candidate_id": 1}'
```

```json
{"id": 1, "voter_id": 1, "candidate_id": 1}
```

**5. Intentar votar otra vez (409)**

```bash
curl -X POST http://127.0.0.1:8000/votes \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"voter_id": 1, "candidate_id": 1}'
```

```json
{"detail": "El votante con id 1 ya votó"}
```

**6. Listar votantes con paginación y filtro**

```bash
curl "http://127.0.0.1:8000/voters?has_voted=true&skip=0&limit=5" \
  -H "Authorization: Bearer $TOKEN"
```

**7. Consultar las estadísticas (público)**

```bash
curl http://127.0.0.1:8000/votes/statistics
```

Con los datos de demostración (`python -m scripts.seed`):

```json
{
  "total_votes": 8,
  "total_voters_who_voted": 8,
  "results": [
    {"candidate_id": 1, "name": "Laura Restrepo", "party": "Partido Verde", "votes": 4, "percentage": 50.0},
    {"candidate_id": 2, "name": "Andrés Gómez", "party": "Partido Azul", "votes": 3, "percentage": 37.5},
    {"candidate_id": 3, "name": "Camila Ortiz", "party": null, "votes": 1, "percentage": 12.5}
  ]
}
```

---

## Capturas de las estadísticas

**`GET /votes/statistics` en Swagger** (con los datos de demostración):

![Estadísticas en Swagger](docs/screenshots/statistics.png)

**Endpoints de la API en Swagger:**

![Endpoints en Swagger](docs/screenshots/swagger.png)

---

## Decisiones de diseño

### 1. Número de documento para cumplir "un votante no puede ser candidato y viceversa"

El enunciado pide esta regla, pero los modelos de votante y candidato **no comparten ningún dato que identifique a una persona**: el nombre no es único (dos personas pueden llamarse igual, o una puede escribirse con o sin tilde) y el candidato no tiene email. Además, el email no sirve para esto, porque una persona puede tener varios correos.

Por eso agregué **`document_number`** (cédula, cédula de extranjería o pasaporte) a ambos modelos:

- Se guarda como **texto**, no como número: no se hacen cálculos con él, los pasaportes tienen letras y los ceros a la izquierda se perderían.
- Se **normaliza** antes de guardar: se quitan puntos, espacios y guiones, y se pasa a mayúsculas (`"1.023.456.789"` → `"1023456789"`). Después se valida el formato (5 a 20 letras o dígitos).
- Es **único** en cada tabla.
- La regla entre tablas se valida en el **service**, porque una restricción `UNIQUE` de base de datos no puede abarcar dos tablas.

También normalizo el email a minúsculas, para que `Ana@Gmail.com` y `ana@gmail.com` cuenten como el mismo correo.

### 2. Voto único con tres barreras

1. **Service:** revisa `has_voted` antes de registrar el voto.
2. **Bloqueo de fila** (`SELECT ... FOR UPDATE`): si llegan varias peticiones simultáneas del mismo votante, se procesan en orden y solo la primera pasa.
3. **Base de datos:** `voter_id` es `UNIQUE` en la tabla `votes`.

Hay una prueba automática que envía 10 votos simultáneos del mismo votante: solo uno se registra.

### 3. Emitir un voto es una sola transacción

Guardar el voto, marcar `has_voted = true` y sumar 1 al contador del candidato ocurren en **una transacción**: o se aplican las tres operaciones o ninguna. El contador se incrementa en SQL (`votes = votes + 1`), de forma atómica, para que dos votos simultáneos por el mismo candidato no se pisen (*lost update*).

### 4. El contador `votes` y las estadísticas

El campo `votes` del candidato (pedido por el enunciado) es una **desnormalización**: repite información que ya está en la tabla `votes`, a cambio de lecturas rápidas en `GET /candidates`. La transacción del punto anterior lo mantiene sincronizado.

Las **estadísticas** se calculan contando directamente la tabla `votes`, que es la fuente de verdad, con un `OUTER JOIN` para incluir a los candidatos con 0 votos. Se ordenan de más a menos votos, los porcentajes se redondean a 2 decimales y, si todavía no hay votos, los porcentajes son 0 (sin dividir por cero).

### 5. No se elimina a quien ya participó en la votación

Eliminar un votante que ya votó, o un candidato que ya recibió votos, responde **409**. Un voto emitido no debe poder alterarse borrando registros. La llave foránea de la tabla `votes` lo impide también a nivel de base de datos.

### 6. Arquitectura por capas

```
routers   → reciben y responden HTTP
schemas   → validan la forma de los datos (errores 422)
services  → aplican las reglas de negocio (errores 404 y 409)
models    → definen las tablas
```

Los services no conocen HTTP: lanzan `NotFoundError` y `ConflictError`, y `main.py` los traduce a 404 y 409 en un solo lugar.

### 7. Alcance

Implementé exactamente los endpoints pedidos, más los extras opcionales (JWT, paginación y filtros). No agregué endpoints de edición (`PUT`) porque no se piden y abrirían casos que habría que resolver (por ejemplo, editar a un votante que ya votó).

---

## Estructura del proyecto

```
├── app/
│   ├── main.py            # Crea la app, registra routers y manejadores de errores
│   ├── config.py          # Configuración leída desde .env
│   ├── database.py        # Conexión a PostgreSQL y sesión por petición
│   ├── security.py        # Creación y verificación de tokens JWT
│   ├── exceptions.py      # Errores de negocio (NotFoundError, ConflictError)
│   ├── models/            # Tablas (SQLAlchemy)
│   ├── schemas/           # Validación de entrada y salida (Pydantic)
│   ├── services/          # Reglas de negocio
│   └── routers/           # Endpoints
├── tests/                 # Pruebas automáticas (pytest)
├── scripts/seed.py        # Datos de demostración
├── docs/screenshots/      # Capturas
├── .env.example           # Plantilla de variables de entorno
└── requirements.txt
```

---

## Pruebas

```bash
pytest -v
```

27 pruebas que cubren autenticación, validaciones, la regla votante/candidato, el voto único (incluyendo votos simultáneos), la integridad de la transacción, la paginación, los filtros y las estadísticas.

Las pruebas usan una base de datos separada, **`voting_db_test`**, que se crea automáticamente. No se conectan a `voting_db` (no hace falta que exista para correrlas) y no tocan sus datos. Solo necesitan PostgreSQL corriendo y las credenciales correctas en `.env`.

---

## Mejoras futuras

- **Migraciones con Alembic**, en lugar de `create_all()`, para manejar cambios en la estructura de la base de datos sin perder datos.
- **Docker Compose** para levantar la API y PostgreSQL con un solo comando.
- **Usuarios y roles** guardados en base de datos, en lugar de un único administrador configurado en `.env`.
- **Respuesta paginada con el total de registros**, para que el cliente sepa cuántas páginas hay.
