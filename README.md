# SprinHub

Backend para centralizar la información de clientes, sus proyectos y los recursos asociados. La API reúne el inventario de dispositivos por cliente, la gestión de accesos, los favoritos por usuario, la auditoría y las copias de cliente en JSON y CSV. OpenAPI identifica al servicio como **SprindeHub API** (`1.0.0`).

El proyecto está pensado para uso interno de la empresa.

## Requisitos

- **Python 3.11 o posterior** según las dependencias fijadas. [`requirements.txt`](requirements.txt)
- **MySQL** con la base de datos ya creada. La cuenta de conexión necesita permisos para aplicar las migraciones y para leer y escribir los datos de la aplicación. El listado de autores y el filtro exacto de auditoría requieren que `logs.username` admita la intercalación `utf8mb4_0900_bin` en MySQL. [Consulta de auditoría](app/security/repositories/log_repo.py)

| Componente | Tecnología |
| --- | --- |
| API y servidor | FastAPI y Uvicorn |
| Validación y configuración | Pydantic y Pydantic Settings |
| Persistencia y migraciones | SQLAlchemy, PyMySQL y Alembic |
| Autenticación | PyJWT y pwdlib con Argon2 |
| Zonas horarias de auditoría | `zoneinfo` de Python y `tzdata` |

## Arranque local

### 1. Instalar dependencias

El proyecto se ejecuta en desarrollo desde el IDE. Para seguir estos pasos, abre una terminal de PowerShell en la raíz del repositorio. Puedes usar la terminal integrada del IDE.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt "pwdlib[argon2]~=0.3.1"
```

El manifiesto declara `pwdlib~=0.3.1`. El extra `argon2` aporta el backend que carga `PasswordHash.recommended()` al importar la aplicación. [`app/security/utils.py`](app/security/utils.py)

Si la conexión MySQL requiere el intercambio RSA de `caching_sha2_password` o `sha256_password`, instala el extra del controlador con `python -m pip install "PyMySQL[rsa]==1.2.3"`.

### 2. Configurar el entorno y migrar la base

Si todavía no tienes `.env`, créalo a partir de la plantilla y rellénalo con los valores de [Configuración](#configuración).

```powershell
Copy-Item .env.template .env
```

Con la base de datos indicada en `DATABASE_URL` ya creada, aplica el esquema. Alembic carga la misma configuración que la API. [`alembic.ini`](alembic.ini) · [`migrations/env.py`](migrations/env.py)

```powershell
python -m alembic upgrade head
```

### 3. Crear el primer administrador

```powershell
python -m app.security.commands.create_admin
```

El comando pide correo, nombre de usuario y una contraseña de 10 a 120 caracteres por terminal. Crea una cuenta activa con rol `ADMIN` cuando la base aún carece de cuentas con ese rol. [`create_admin.py`](app/security/commands/create_admin.py)

### 4. Iniciar la API

```powershell
python -m uvicorn main:app --reload
```

| Comprobación | URL local |
| --- | --- |
| Estado del proceso. Devuelve `{"status":"ok"}`. | [`/health`](http://127.0.0.1:8000/health) |
| Documentación interactiva | [`/docs`](http://127.0.0.1:8000/docs) |
| Referencia ReDoc | [`/redoc`](http://127.0.0.1:8000/redoc) |
| Esquema OpenAPI | [`/openapi.json`](http://127.0.0.1:8000/openapi.json) |

## Configuración

`ENV_FILE` se lee del entorno del proceso y selecciona el archivo de configuración. Por defecto se usa `.env` relativo al directorio de trabajo. Las variables del proceso prevalecen sobre los valores del archivo. [`app/core/config.py`](app/core/config.py)

| Variable | Uso | Valor por defecto |
| --- | --- | --- |
| `ENV_FILE` | Ruta al archivo de configuración | `.env` |
| `DATABASE_URL` | URL completa de SQLAlchemy con el controlador `mysql+pymysql` | Obligatoria |
| `JWT_SECRET_KEY` | Clave de firma de los tokens | Obligatoria |
| `JWT_ALGORITHM` | Algoritmo de firma y validación | Obligatoria |
| `JWT_ISSUER` | Emisor de los tokens | Obligatoria |
| `JWT_AUDIENCE` | Audiencia de los tokens | Obligatoria |
| `ACCESS_TOKEN_MINUTES` | Duración del token de acceso en minutos | Obligatoria |
| `REFRESH_TOKEN_DAYS` | Duración del token de renovación en días | Obligatoria |
| `CORS_ORIGINS` | Lista JSON de orígenes permitidos | `[]` |
| `APP_NAME` | Nombre en el objeto de configuración | `Sprinde_App` |
| `ENVIRONMENT` | Entorno en el objeto de configuración | `development` |

Ejemplo de `.env` para desarrollo. Sustituye los datos de conexión y la clave JWT con los de tu instalación. Los valores del JWT y sus duraciones en este bloque son de ejemplo.

```dotenv
DATABASE_URL=mysql+pymysql://usuario:contrasena@127.0.0.1:3306/sprinhub
JWT_SECRET_KEY=REEMPLAZAR_POR_UNA_CLAVE_ALEATORIA
JWT_ALGORITHM=HS256
JWT_ISSUER=sprinhub
JWT_AUDIENCE=sprinhub
ACCESS_TOKEN_MINUTES=15
REFRESH_TOKEN_DAYS=7
CORS_ORIGINS=[]
```

Usa `DATABASE_URL` para los datos de conexión que aparecen desglosados como `HOST`, `PORT`, `DATABASE`, `USER` y `PASS` en la plantilla. Para peticiones desde otros orígenes, `CORS_ORIGINS` admite una lista JSON. Para CORS, la API permite `GET`, `POST`, `PATCH` y `DELETE` y las cabeceras `Authorization` y `Content-Type`. También expone `Content-Disposition` para leer el nombre de las descargas. [`.env.template`](.env.template) · [`main.py`](main.py)

## API

Las rutas de esta sección se añaden al prefijo **`/api/v1`**. La documentación interactiva reúne las rutas y los esquemas publicados por la API. [`app/routers/router.py`](app/routers/router.py)

### Sesión y seguridad

1. Envía `email` y `password` como JSON a `POST /auth/login`. La respuesta aporta `access_token`, `refresh_token` y `token_type`.
2. Usa la cabecera `Authorization: Bearer <access_token>` en las peticiones protegidas.
3. Cuando caduque el token de acceso, envía `refresh_token` como JSON a `POST /auth/refresh` para obtener uno nuevo. Si el token de renovación también ha caducado, vuelve a iniciar sesión.

La duración de cada JWT se cuenta desde su emisión. `ACCESS_TOKEN_MINUTES` fija los minutos de acceso y `REFRESH_TOKEN_DAYS` los días de renovación. Las rutas protegidas devuelven `401` si falta el token de acceso, es inválido o ha caducado. Una cuenta desactivada recibe `403`. [Gestión de tokens](app/security/utils.py) · [Autorización](app/security/dependencies.py)

### Acceso y roles

| Rol | Acceso |
| --- | --- |
| `ADMIN` | Acceso a todos los clientes y proyectos, creación directa de clientes, gestión de usuarios y consulta de auditoría. |
| `USER` | Consulta y operaciones de escritura sobre los clientes asignados y sus proyectos y recursos, según los permisos de cada operación. |
| `GUEST` | Consulta de los clientes asignados y sus proyectos y recursos. |

Las asignaciones se guardan en `user_clients`. Las cuentas activas pueden gestionar su perfil y marcar como favoritos los clientes y proyectos a los que tienen acceso. `POST /auth/register` requiere rol `ADMIN` y crea una cuenta con el rol predeterminado `GUEST`. Para elegir el rol en el alta, usa `POST /admin/users`. [Rutas de acceso](app/security/router.py) · [Dependencias de autorización](app/security/dependencies.py)

Para dar acceso a un cliente, un administrador envía el `client_id` en el cuerpo JSON de `POST /admin/user-clients/users/{user_id}/clients`. Tras asignarlo, el usuario puede consultar los proyectos y dispositivos de ese cliente con `GET /projects/client/{client_id}` y `GET /tags/client/{client_id}`.

Los roles `ADMIN` y `USER` pueden consultar las asignaciones por usuario o por cliente y revocar una asignación con `DELETE /admin/user-clients/users/{user_id}/clients/{client_id}`. [Asignaciones de clientes](app/security/router.py)

`PATCH /admin/users/{user_id}` permite actualizar la cuenta y sus asignaciones con `add_client_ids` y `remove_client_ids` en la misma transacción. La API protege al último administrador activo frente al borrado, la desactivación y el cambio de rol. [Gestión de usuarios](app/security/services/user_service.py)

### Clientes, proyectos y administración

| Módulo | Rutas principales | Función |
| --- | --- | --- |
| Clientes | `/clients`, `/clients/{client_id}`, `GET /clients/archived`, `GET /clients/light`, `GET /clients/favorites` | Gestión de fichas de clientes y listados activos, archivados, resumidos y de favoritos. |
| Proyectos | `/projects`, `/projects/{project_id}`, `GET /projects/client/{client_id}`, `POST /projects/create-completed-project` | Gestión de proyectos y consulta por cliente. El alta completa guarda el proyecto y sus recursos en una sola transacción. |
| Etiquetas | `/tags`, `/tags/{tag_id}`, `GET /tags/client/{client_id}` | Inventario de dispositivos por cliente con tipo (`tag_type`), marca, modelo, MAC e IP. |
| Perfil | `GET /users/me`, `PATCH /users/me`, `PATCH /users/me/password` | Consulta y edición de la cuenta propia y cambio de contraseña. |
| Administración | `/admin/users`, `/admin/user-clients/` | Gestión de cuentas y asignaciones por cliente. |

En `POST /projects/create-completed-project`, `ADMIN` y `USER` pueden enviar `client_id` para vincular un cliente activo al que tengan acceso. Solo `ADMIN` puede enviar `client` para crear el cliente en la misma operación o crear un proyecto sin cliente. `client` y `client_id` son excluyentes. [Alta de proyectos](app/routers/project_router.py) · [Esquema de proyecto](app/schemas/project_schema.py)

Los clientes y los proyectos tienen acciones `PATCH` para `archive`, `restore`, `favorite` y `unfavorite` bajo la ruta de cada registro. Ambos módulos ofrecen listados con los sufijos `/archived`, `/light` y `/favorites`. En los listados paginados de clientes, proyectos y etiquetas, `offset` vale `0` y `limit` vale `20` por defecto. Los listados principales de esos tres módulos admiten `search`.

Las consultas `GET /clients/favorites` y `GET /projects/favorites` aplican los permisos vigentes. Para `USER` y `GUEST`, el cliente del registro favorito debe seguir asignado al usuario. [Favoritos de clientes](app/services/user_favorite_client_service.py) · [Favoritos de proyectos](app/services/user_favorite_project_service.py)

### Recursos de un proyecto

| Recurso | Ruta base | Datos principales |
| --- | --- | --- |
| Entornos | `/environments` | Tipo de entorno y URL |
| Repositorios | `/repositories` | Tipo de repositorio y URL |
| Dominios | `/domains` | URL del dominio |
| Enlaces | `/links` | Título y URL |
| Servicios | `/services` | Nombre del servicio |
| Comandos | `/commands` | Nombre e instrucción guardada como texto |
| Notas | `/notes` | Descripción y contenido |

Cada familia admite altas, consultas, cambios y bajas, además del listado por proyecto con el sufijo `/project/{project_id}`. Los esquemas y las reglas de validación están en [`app/schemas/`](app/schemas/).

### Validación de datos

- **Texto obligatorio.** El nombre de cliente o proyecto, el título de un enlace y el contenido de una nota son obligatorios en el alta. En un `PATCH` puedes omitirlos. Si los envías, la API rechaza `null`, las cadenas vacías y las que solo contienen espacios. Los nombres de cliente, proyecto y usuario se recortan en los extremos. El nombre de usuario admite hasta 64 caracteres. [Texto obligatorio](app/utils/text_types.py) · [Esquemas de usuario](app/security/schemas/user_token_schemas.py)
- **CIF del cliente.** El campo `cif` es opcional. En un `PATCH`, omitirlo conserva el valor actual. Enviar `null`, una cadena vacía o solo espacios lo borra. [Esquema de cliente](app/schemas/client_schema.py)
- **Duplicados de cliente.** Si otro cliente ya usa el nombre, el teléfono o un CIF informado, el alta o la edición devuelve `409`. [Servicio de clientes](app/services/client_service.py)
- **Descripciones y notas.** Al crear o modificar un texto, la descripción de un proyecto admite hasta 500 caracteres y el contenido de una nota, hasta 6.000. Un `PATCH` admite un texto anterior más largo si es idéntico al guardado. [Proyectos](app/services/project_service.py) · [Notas](app/services/note_service.py)
- **URL de recursos.** Las URL de entornos, repositorios, dominios y enlaces se validan como HTTP o HTTPS, admiten hasta 255 caracteres y se guardan con el texto recibido. La regla se aplica al alta completa de un proyecto y a los cambios que envían el campo `url`. [Validación de URL](app/utils/url_types.py)
- **Direcciones de etiquetas.** `mac` e `ip` son opcionales y cada valor guardado debe ser único. Al introducirlas, la MAC se guarda en mayúsculas con dos puntos y la IPv4 o IPv6 se guarda en formato canónico. [Esquema de etiquetas](app/schemas/tag_schema.py)

### Auditoría

La tabla `logs` registra acciones `CREATE`, `UPDATE` y `DELETE` sobre clientes, proyectos, etiquetas y recursos de proyecto. La API devuelve `created_at` en UTC y `actor_username` con el nombre guardado en el evento. El historial conserva el identificador y el nombre registrados aunque la cuenta cambie de nombre o se elimine. [Modelo de auditoría](app/security/models/log_model.py) · [Esquema de respuesta](app/security/schemas/log_schema.py)

| Consulta para `ADMIN` | Ruta |
| --- | --- |
| Lista con paginación y búsqueda | `GET /admin/logs` |
| Página con total y filtros | `GET /admin/logs/page` |
| Nombres de autor registrados en el historial | `GET /admin/logs/authors` |
| Detalle de una entrada | `GET /admin/logs/{log_id}` |
| Historial de un usuario | `GET /admin/logs/users/{user_id}` |
| Historial de una entidad | `GET /admin/logs/entities/{affected_entity}/{entity_id}` |

La consulta paginada devuelve `items`, `total`, `offset` y `limit`. Cada elemento incluye `entity_exists`, que indica si el registro afectado sigue en la base. Admite `start_date` y `end_date` en formato `AAAA-MM-DD`, además de `action`, `username`, `affected_entity` y `search`. El filtro `username` busca una coincidencia exacta con el nombre guardado en el evento. [Rutas de auditoría](app/security/router.py)

En `GET /admin/logs/page`, `timezone` determina en qué zona horaria se interpretan las fechas. El valor predeterminado es `UTC` y el intervalo incluye ambos días. Para consultar un día en horario peninsular español, usa la misma fecha en `start_date` y `end_date` y añade `timezone=Europe/Madrid`. Una zona inválida o una fecha inicial posterior a la final devuelve `422`. [Filtros de fecha](app/security/services/log_service.py)

## Copias de cliente

| Operación | Ruta | Acceso |
| --- | --- | --- |
| Descargar en JSON o CSV | `GET /api/v1/clients/{client_id}/backup?format=json` o `GET /api/v1/clients/{client_id}/backup?format=csv` | Cuenta activa con acceso al cliente |
| Importar sobre un cliente existente | `POST /api/v1/clients/{client_id}/backup/import` | `ADMIN` o `USER` con acceso al cliente |
| Crear un cliente a partir de la copia | `POST /api/v1/clients/backup/import` | `ADMIN` |

La copia sigue la versión `1` del formato e incluye la ficha del cliente, sus etiquetas y sus proyectos con sus recursos. La exportación devuelve un adjunto con el patrón `client-{client_id}-backup-{DD-MM-AAAA}.{formato}`.

- **JSON.** Los campos raíz son `schema_version`, `client`, `tags` y `projects`. La clave `client.cif` debe estar presente, aunque su valor sea `null`.
- **CSV.** Cada fila representa una entidad. `parent_id` vincula cada fila hija con su cliente o proyecto y `collection_counts` permite detectar filas que faltan. [Lectura y escritura de CSV](app/services/client_backup_format.py)

Ambos formatos aplican las mismas reglas de URL que el alta de recursos. Para conservar textos históricos, la copia admite hasta 65.535 bytes en UTF-8 por descripción de proyecto y por contenido de nota. [Esquema de la copia](app/schemas/client_backup_schema.py)

Antes de la descarga, la API valida los datos de la copia. Si detecta campos inválidos o duplicados en valores que deben ser únicos, devuelve `409`. `detail.location` señala el primer problema y `detail.locations` recoge todas las ubicaciones detectadas. [Exportación](app/services/client_backup_export_service.py)

Para importar, envía `multipart/form-data` con un único campo `file` y un archivo `.json` o `.csv`. Los proyectos se buscan por nombre. Si un proyecto de la copia pertenece a otro cliente, la API devuelve un conflicto `409`. Si coincide con un proyecto sin cliente, un administrador puede confirmar el vínculo enviando `confirmed_project_ids` como campo de texto con una lista JSON de identificadores.

La importación devuelve `409` si en la copia se repiten nombres de proyecto, direcciones MAC o direcciones IP. Los errores de lectura de la copia incluyen `detail.code`, `detail.message` y, cuando procede, `detail.location`.

Al importar sobre un cliente, se actualiza su ficha. Se eliminan las etiquetas ausentes de la copia y, en cada proyecto incluido, los recursos que faltan en el archivo. Los proyectos del cliente que no aparecen en la copia se conservan. La importación y sus registros de auditoría se guardan en una transacción. El resultado devuelve `client_id` y los recuentos `created`, `updated`, `deleted` y `linked`. [Rutas de copia](app/routers/client_backup_router.py) · [Servicio de importación](app/services/client_backup_import_service.py)

## Arquitectura y base de datos

```text
main.py                 Punto de entrada ASGI, CORS y comprobación de estado
app/
  core/config.py        Configuración a partir del entorno
  database/             Motor SQLAlchemy, sesión por petición y metadatos
  routers/              Rutas de clientes, proyectos, recursos y copias
  schemas/              Esquemas Pydantic para peticiones, respuestas y copias
  services/             Operaciones de negocio y procesamiento de copias
  repositories/         Consultas y persistencia
  models/               Modelos de clientes, proyectos, recursos y favoritos
  security/             JWT, roles, usuarios, asignaciones y auditoría
  utils/                Validadores de texto y URL
alembic.ini             Configuración de Alembic
migrations/             Entorno de migración y revisiones en versions/
```

```mermaid
erDiagram
    clients |o..o{ projects : agrupa
    clients ||..o{ tags : inventaria
    projects ||..o{ environments : contiene
    projects ||..o{ repositories : contiene
    projects ||..o{ domains : contiene
    projects ||..o{ links : contiene
    projects ||..o{ services : contiene
    projects ||..o{ commands : contiene
    projects ||..o{ notes : contiene
    users ||--o{ user_clients : recibe
    clients ||--o{ user_clients : habilita
    users ||--o{ user_favorite_clients : guarda
    clients ||--o{ user_favorite_clients : referencia
    users ||--o{ user_favorite_projects : guarda
    projects ||--o{ user_favorite_projects : referencia
```

- Al borrar un cliente, `projects.client_id` pasa a `NULL` en sus proyectos y las etiquetas del cliente se eliminan en cascada.
- Al borrar un proyecto se eliminan sus recursos en cascada. El archivado de clientes y proyectos se representa con `is_active`.
- Las asignaciones y los favoritos se eliminan en cascada al borrar una de las entidades que vinculan.

### Migraciones

Alembic carga `Base.metadata` a partir de los modelos de la aplicación. `heads` muestra la última revisión disponible en el código y `current` consulta la revisión aplicada a la base configurada. [Registro de modelos](app/database/base.py) · [Revisiones](migrations/versions/)

```powershell
python -m alembic heads
python -m alembic current
```
