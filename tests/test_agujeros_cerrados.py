"""Agujeros que estuvieron abiertos y no pueden volver.

Cada test reproduce el ataque, no el arreglo: sin el cambio que lo cerró, falla.
"""

from __future__ import annotations

import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from matcher import aciegas, automatch, cruces, demo, duenio, freno, geo, medios, seguridad
from matcher.almacen import Almacen
from matcher.modelos import DatosInvalidos, Preferencias
from webapp.backend import api as backend

RAIZ = Path(__file__).resolve().parents[1]
MB = 1024 * 1024


@pytest.fixture
def http(monkeypatch):
    """La API sobre una base vacía: sembrar la demo tarda y acá no aporta."""
    a = Almacen(":memory:")
    monkeypatch.setattr(backend, "_almacen", a)
    monkeypatch.setattr(backend, "POBLAR_DEMO", False)
    with TestClient(backend.app) as c:
        yield c
    a.cerrar()


def cuenta(http, n: int, **extra) -> tuple[str, dict]:
    r = http.post("/api/registro", json={
        "email": f"p{n}@test.local", "clave": "clave-larga-1", "nombre": f"P{n}",
        "nacimiento": "1990-01-01", "genero": "mujer", "altura_cm": 170,
        "pais": "UY", "ciudad": "UY-MVD", **extra,
    })
    assert r.status_code == 200, r.text
    d = r.json()
    return d["perfil"]["id"], {"Authorization": f"Bearer {d['token']}"}


def par_con_match(almacen, hacer_perfil):
    a, b = hacer_perfil(), hacer_perfil()
    for p in (a, b):
        almacen.crear_perfil(p, "clave-larga-1")
    almacen.interactuar(a, b.id, "like")
    return a, b, almacen.interactuar(b, a.id, "like")["match_id"]


# --- Archivos del servidor ---------------------------------------------------
@pytest.mark.parametrize("ruta", ["../secreto.db", "../../secreto.db", "assets/../../secreto.db"])
def test_no_se_baja_nada_de_afuera_del_frontend(tmp_path, monkeypatch, ruta):
    """`/..%2f..%2fdatos%2fmatcher.db` bajaba la base entera sin sesión."""
    dist = tmp_path / "frontend" / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("app")
    (dist / "favicon.png").write_text("icono")
    for d in (tmp_path, dist.parent):
        (d / "secreto.db").write_text("hashes")
    monkeypatch.setattr(backend, "DIST", dist)

    assert backend._archivo_publico(ruta) == dist / "index.html"
    # `//etc/passwd` llega como ruta absoluta y `Path` descarta la base.
    assert backend._archivo_publico(str(tmp_path / "secreto.db")) == dist / "index.html"
    assert backend._archivo_publico("a\x00b") == dist / "index.html"
    # Y lo que sí es del frontend se sigue sirviendo.
    assert backend._archivo_publico("favicon.png") == dist / "favicon.png"


# --- La cuenta del dueño -----------------------------------------------------
def test_la_cuenta_del_duenio_no_abre_con_la_clave_publicada(almacen, hacer_perfil, monkeypatch):
    """La contraseña de la demo está en el README, y el email también."""
    email = demo.CUENTAS_DEMO[0]
    p = hacer_perfil(email=email)
    almacen.crear_perfil(p, duenio.CLAVE_PUBLICA)
    token = almacen.abrir_sesion(p)
    monkeypatch.setenv("MATCHER_CUENTAS_DUENIO", email)
    monkeypatch.setenv("MATCHER_DEMO_CLAVE", "una-clave-propia")

    assert duenio.cerrar_clave_publica(almacen) == [email]
    assert almacen.login(email, duenio.CLAVE_PUBLICA) is None
    assert almacen.login(email, "una-clave-propia") is not None
    assert almacen.por_token(token) is None, "la sesión abierta con la clave vieja siguió viva"
    # Una clave propia no se toca.
    assert duenio.cerrar_clave_publica(almacen) == []


def test_sin_clave_nueva_la_del_duenio_queda_bloqueada(almacen, hacer_perfil, monkeypatch):
    email = demo.CUENTAS_DEMO[0]
    almacen.crear_perfil(hacer_perfil(email=email), duenio.CLAVE_PUBLICA)
    monkeypatch.setenv("MATCHER_CUENTAS_DUENIO", email)
    monkeypatch.delenv("MATCHER_DEMO_CLAVE", raising=False)
    assert duenio.cerrar_clave_publica(almacen) == [email]
    assert almacen.login(email, duenio.CLAVE_PUBLICA) is None
    assert almacen.login(email, duenio.BLOQUEADA) is None
    # Y se destraba poniendo la variable: el dueño no queda afuera para siempre.
    monkeypatch.setenv("MATCHER_DEMO_CLAVE", "una-clave-propia")
    assert duenio.cerrar_clave_publica(almacen) == [email]
    assert almacen.login(email, "una-clave-propia") is not None


def test_el_servidor_cierra_la_clave_publicada_al_arrancar(tmp_path, hacer_perfil, monkeypatch):
    """Con la demo apagada también: la cuenta sembrada antes sigue en el disco."""
    email, ruta = demo.CUENTAS_DEMO[0], tmp_path / "m.db"
    previa = Almacen(ruta)
    previa.crear_perfil(hacer_perfil(email=email), duenio.CLAVE_PUBLICA)
    previa.cerrar()
    monkeypatch.setenv("MATCHER_CUENTAS_DUENIO", email)
    monkeypatch.setattr(backend, "RUTA_BD", str(ruta))
    monkeypatch.setattr(backend, "POBLAR_DEMO", False)
    monkeypatch.setattr(backend, "_almacen", None)
    a = backend.almacen()
    try:
        assert a.login(email, duenio.CLAVE_PUBLICA) is None
    finally:
        a.cerrar()


# --- Sesiones ----------------------------------------------------------------
def test_la_sesion_guardada_en_la_base_tambien_vence(almacen, hacer_perfil):
    p = hacer_perfil()
    almacen.crear_perfil(p, "clave-larga-1")
    emitido = datetime.utcnow() - timedelta(seconds=seguridad.VIDA_SESION_SEG + 60)
    token = seguridad.firmar_sesion(p.id, ahora=emitido.timestamp())
    almacen.con.execute("INSERT INTO sesiones VALUES (?,?,?)", (token, p.id, emitido.isoformat()))
    assert almacen.por_token(token) is None


# --- Cortar el contacto ------------------------------------------------------
def test_reportar_corta_el_chat(almacen, hacer_perfil):
    """La persona reportada seguía escribiéndole a quien la reportó."""
    victima, acosador, match_id = par_con_match(almacen, hacer_perfil)
    almacen.enviar_mensaje(match_id, acosador, "algo feo")
    almacen.reportar(victima, acosador.id, "acoso")

    with pytest.raises(DatosInvalidos):
        almacen.enviar_mensaje(match_id, acosador, "te sigo escribiendo")
    assert almacen.matches_de(acosador.id) == []
    # La prueba de lo que pasó no se borra.
    assert almacen.con.execute("SELECT COUNT(*) FROM mensajes").fetchone()[0] == 1


def test_el_match_deshecho_no_se_reabre_de_un_solo_lado(almacen, hacer_perfil):
    """Con el like viejo en pie, rebobinar y volver a likear rearmaba el match
    sin que la otra persona hiciera nada."""
    victima, otro, match_id = par_con_match(almacen, hacer_perfil)
    almacen.deshacer_match(match_id, victima)
    otro.plan, otro.plan_vence = "gold", datetime.utcnow() + timedelta(days=30)
    almacen.guardar_perfil(otro)

    almacen.rebobinar(otro)
    assert almacen.interactuar(otro, victima.id, "like")["match"] is False
    assert almacen.matches_de(victima.id) == []


def test_la_app_no_reabre_un_chat_con_quien_te_descarto(almacen, hacer_perfil):
    """El match automático y la cita a ciegas no piden permiso: tienen que
    respetar que la otra persona ya dijo que no."""
    a = hacer_perfil(preferencias=Preferencias(generos=[]))
    b = hacer_perfil(preferencias=Preferencias(generos=[]))
    for p in (a, b):
        almacen.crear_perfil(p, "clave-larga-1")
    assert automatch.sugerencias(almacen, b, umbral=0), "el escenario necesita una sugerencia"

    almacen.reportar(a, b.id, "acoso")
    assert automatch.sugerencias(almacen, b, umbral=0) == []
    with pytest.raises(DatosInvalidos):
        aciegas.crear(almacen, b)


# --- Ubicación ---------------------------------------------------------------
def test_un_ping_no_dice_quien_esta_en_esa_cuadra(http):
    """Barriendo la ciudad con pings inventados salía dónde estaba cada uno."""
    id_a, ha = cuenta(http, 1)
    _, hb = cuenta(http, 2)
    punto = {"lat": -34.9011, "lon": -56.1645}
    http.post("/api/ubicacion", json=punto, headers=ha)
    r = http.post("/api/ubicacion", json=punto, headers=hb)
    assert len(r.json()["cruces_nuevos"]) == 1  # la app usa cuántos fueron
    assert id_a not in r.text


def test_el_cruce_no_sale_con_la_precision_con_que_se_detecto(almacen, hacer_perfil):
    a = hacer_perfil(preferencias=Preferencias(generos=[]))
    b = hacer_perfil()
    for p in (a, b):
        almacen.crear_perfil(p, "clave-larga-1")
        cruces.registrar_ping(almacen, p, -34.9011, -56.1645)
    (cruce,) = cruces.de(almacen, a)
    assert cruce["cerca_de"].startswith(f"{geo.PRECISION_MAPA_M}:")


# --- Borrar la cuenta --------------------------------------------------------
def test_borrar_la_cuenta_borra_lo_sensible(almacen, hacer_perfil):
    p = hacer_perfil(politica="izquierda", preferencias=Preferencias(generos=["mujer"]))
    nacimiento = p.nacimiento
    almacen.crear_perfil(p, "clave-larga-1")
    almacen.borrar_cuenta(p)
    v = almacen.perfil(p.id)
    assert v.nacimiento != nacimiento and v.nacimiento == date(1900, 1, 1)
    assert (v.politica, v.genero, v.preferencias.generos) == ("neutro", "otro", [])


# --- Tamaños y frecuencia ----------------------------------------------------
def test_el_peso_de_la_foto_no_lo_dice_el_cliente(hacer_perfil):
    enorme = "data:image/jpeg;base64," + "A" * (12 * MB)
    for declarado in (None, 10):
        with pytest.raises(DatosInvalidos, match="8 MB"):
            medios.agregar_foto(hacer_perfil(fotos=[]), enorme, bytes_=declarado)
    # Una foto de 7 MB sigue entrando aunque en base64 ocupe más de 9.
    assert medios.agregar_foto(hacer_perfil(), "data:image/jpeg;base64," + "A" * (7 * MB * 4 // 3))


def test_un_cuerpo_gigante_se_corta(http, monkeypatch):
    monkeypatch.setattr(backend, "MAX_CUERPO", 1000)
    partes = (b"x" * 400 for _ in range(10))  # por partes: sin Content-Length
    assert http.post("/api/login", content=partes).status_code == 413


def test_los_textos_del_perfil_tienen_tope(http):
    _, h = cuenta(http, 1)
    assert http.patch("/api/yo", json={"bio": "x" * 50_000}, headers=h).status_code == 422
    assert http.patch("/api/yo", json={"bio": "x" * 500}, headers=h).status_code == 200


def test_crear_cuentas_en_serie_se_frena(http, monkeypatch):
    monkeypatch.setattr(freno, "TOPE_IP", 2)
    cuenta(http, 1)
    cuenta(http, 2)
    r = http.post("/api/registro", json={
        "email": "p3@test.local", "clave": "clave-larga-1", "nombre": "P3",
        "nacimiento": "1990-01-01", "genero": "mujer", "altura_cm": 170,
    })
    assert r.status_code == 429 and int(r.headers["Retry-After"]) > 0
    # Las altas no le gastan los intentos de login a la misma IP.
    assert http.post(
        "/api/login", json={"email": "p1@test.local", "clave": "clave-larga-1"}
    ).status_code == 200


# --- Escritorio y configuración ----------------------------------------------
@pytest.mark.skipif(not shutil.which("node"), reason="hace falta Node")
def test_la_ventana_no_abre_un_html_ajeno():
    guion = """
      const { esPaginaDeLaApp } = require("./electron/navegacion");
      const app = "/opt/Mi app/dist/index.html";
      const r = ["file:///opt/Mi%20app/dist/index.html#/chat", "file:///tmp/trampa.html",
                 "file://otro-equipo/opt/Mi%20app/dist/index.html", "https://x.test/index.html"]
        .map((u) => esPaginaDeLaApp(u, app));
      console.log(JSON.stringify(r));
    """
    salida = subprocess.run(["node", "-e", guion], cwd=RAIZ, capture_output=True, text=True, timeout=30)
    assert salida.stdout.strip() == "[true,false,false,false]", salida.stderr
    assert "esPaginaDeLaApp(url, INDEX)" in (RAIZ / "electron" / "main.js").read_text(encoding="utf-8")


def test_la_app_no_se_puede_meter_en_un_marco_ajeno():
    texto = (RAIZ / "vercel.json").read_text(encoding="utf-8")
    assert "frame-ancestors 'none'" in texto
