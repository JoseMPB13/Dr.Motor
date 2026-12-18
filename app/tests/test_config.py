"""D01: configuración de firma aislada de .env y de cualquier servicio externo."""

import os
from pathlib import Path
import secrets
import subprocess
import sys

import pytest
from pydantic import ValidationError

from app.core.config import Settings


@pytest.fixture(autouse=True)
def entorno_limpio(monkeypatch, tmp_path):
    """No leer la configuración local conservada en el clon."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("ENVIRONMENT", raising=False)


@pytest.mark.parametrize("entorno", ["production", "prod", "produccion", "staging", "test"])
@pytest.mark.parametrize("caso", ["ausente", "vacia", "corta", "repetida", "placeholder"])
def test_fuera_de_desarrollo_rechaza_claves_inadecuadas(entorno, caso, monkeypatch):
    """No se permite arrancar fuera de desarrollo con una firma predecible."""
    monkeypatch.setenv("ENVIRONMENT", entorno)
    datos = {"_env_file": None}
    candidatos = {"vacia": "", "corta": "demasiado-corta", "repetida": "a" * 64,
                  "placeholder": "change_me_" * 8}
    if caso != "ausente":
        datos["SECRET_KEY"] = candidatos[caso]
    with pytest.raises(ValidationError):
        Settings(**datos)


def test_produccion_acepta_clave_aleatoria_explicita(monkeypatch):
    """Una clave generada para la prueba se conserva sin sustituirla."""
    clave = secrets.token_urlsafe(48)
    monkeypatch.setenv("ENVIRONMENT", "production")
    config = Settings(_env_file=None, SECRET_KEY=clave)
    assert config.SECRET_KEY == clave
    oculto = clave not in repr(config)
    assert oculto


def test_desarrollo_sin_clave_genera_firma_efimera():
    """Dos instancias sin configuración no comparten un secreto predeterminado."""
    a = Settings(_env_file=None, ENVIRONMENT="development")
    b = Settings(_env_file=None, ENVIRONMENT="development")
    assert len(a.SECRET_KEY) >= 32
    assert a.SECRET_KEY != b.SECRET_KEY


def test_entorno_desconocido_no_activa_modo_desarrollo(monkeypatch):
    """Un error en el nombre del entorno no debe habilitar una alternativa débil."""
    monkeypatch.setenv("ENVIRONMENT", "productions")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_error_de_validacion_no_imprime_clave(monkeypatch):
    """Los errores públicos de configuración ocultan el valor rechazado."""
    clave = secrets.token_urlsafe(48) + "_placeholder"
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, SECRET_KEY=clave)
    oculto = clave not in str(error.value)
    assert oculto


@pytest.mark.parametrize("caso", ["ausente", "vacia", "debil"])
def test_importacion_productiva_falla_antes_de_arrancar(caso, tmp_path):
    """La instancia global también falla al arrancar un proceso sin clave segura."""
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "TMPDIR")}
    env.update(ENVIRONMENT="production", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=str(Path(__file__).resolve().parents[2]))
    if caso != "ausente":
        env["SECRET_KEY"] = "" if caso == "vacia" else "demasiado-corta"
    codigo = "try:\n from app.core.config import settings\nexcept ValueError:\n raise SystemExit(2)\n"
    resultado = subprocess.run([sys.executable, "-c", codigo], cwd=tmp_path, env=env,
                               capture_output=True, text=True, timeout=10)
    assert resultado.returncode == 2
