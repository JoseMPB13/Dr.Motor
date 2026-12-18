# D01 — Configuración de firma

El código de esta rama retira `.env` del seguimiento futuro. La copia local
original se conserva, ignorada por Git y con permisos de archivo `0600`; no se
usa para las pruebas. No publicar ni adjuntar ese archivo. El historial anterior
sigue conteniéndolo: este cambio no reescribe historia ni revoca credenciales.

Para una instalación nueva, copiar `.env.example` a `.env` y configurar solo
valores del entorno local. La plantilla no contiene credenciales. `ENVIRONMENT`
admite `development`, `test`, `staging`, `production`, `prod` y `produccion`.
Los nombres desconocidos se rechazan. Seleccionar el entorno explícitamente al
configurar un servicio; el valor predeterminado es desarrollo local.

En desarrollo, una clave ausente genera una firma aleatoria efímera: las sesiones
dejan de ser válidas cuando se reinicia el proceso. Para conservarlas, establecer
una clave local propia. Fuera de desarrollo se requiere una clave explícita de
al menos 32 bytes, sin espacios, repeticiones triviales, marcadores de ejemplo ni
coincidencia con las huellas de las claves publicadas identificadas en D01. Estas
comprobaciones no demuestran entropía: generar la clave con un generador
criptográfico o gestor de secretos, nunca una frase inventada manualmente.

Los errores y la representación del objeto de configuración ocultan valores de
firma/conexión. No registrar `model_dump()` ni errores con datos de entrada.

## Rotación externa pendiente

- `.env:8` del SHA de partida y el antiguo valor predeterminado de
  `app/core/config.py:20` contienen claves de firma publicadas. **Si se usaron**,
  hay que reemplazarlas en cada servicio correspondiente, reiniciar los procesos
  y comprobar que las sesiones firmadas con la clave anterior sean rechazadas.
- `.env:7` del SHA de partida contiene la cadena de conexión. Revisar de forma
  privada si tenía autenticación integrada o credenciales incorporadas; rotar las
  credenciales efectivamente expuestas si las hubo. La cadena de conexión por sí
  sola no demuestra que exista una contraseña de BD publicada.
- Inventariar usos, copias y logs antes de dar por concluida la remediación.

**No se realizó ni se acredita rotación externa.** Tampoco se probó ninguna
credencial contra servicios. La retirada del archivo no borra las copias previas. Los bytecodes/cachés
versionados se mantienen fuera de este bloque y pueden conservar copias de
valores históricos; su limpieza corresponde a D02 y no sustituye la rotación.

## Verificación local

Con las dependencias existentes en un entorno virtual, desde la raíz:

```sh
ENVIRONMENT=development PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider app/tests/test_config.py
git ls-files -- .env
git check-ignore .env .env.production
```

El primer comando cubre configuración e importación de arranque; no conecta a
SQL Server. El segundo no debe listar archivos y las variantes locales deben
estar ignoradas. `.env.example` debe seguir siendo versionable.

Referencia: [Pydantic, configuración de errores](https://docs.pydantic.dev/latest/api/config/#pydantic.config.ConfigDict.hide_input_in_errors).
