# Todas las claves de Matcher, una por una

Qué variable, de dónde se saca, y qué pasa si falta. **Ninguna de estas se
escribe en el código ni se commitea**: van en el panel de variables de entorno
de donde esté desplegado (Vercel → Settings → Environment Variables; Railway →
servicio → Variables).

> **Lo que NO va acá y no va a ninguna parte del repo: el número de cuenta
> bancaria.** A qué cuenta llega la plata se configura en el panel de
> MercadoPago, no en la app. Matcher nunca ve ni guarda un número de cuenta.

---

## 1. Lo mínimo para que la app funcione

| Variable | Valor | Si falta |
|---|---|---|
| `MATCHER_SECRETO` | 48 caracteres al azar | las sesiones se caen al reiniciar |
| `MATCHER_URL_PUBLICA` | `https://tu-dominio` | fallan el login externo y los webhooks |
| `MATCHER_BD` | `/datos/matcher.db` (con disco) | la base va a un disco que se borra |
| `MATCHER_DEMO` | `1` mientras probás, `0` con gente real | siembra los 60 perfiles sintéticos |

Para el secreto:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Si cambiás `MATCHER_SECRETO`, se cierran todas las sesiones abiertas.** Es lo
que hay que hacer si sospechás que se filtró; no es algo para tocar por gusto.

---

## 1 bis. Las que casi nunca se tocan (pero existen)

Estaban en el código y no en este documento, que es la peor combinación: quien
despliega no puede saber que existen, y cuando una hace falta el síntoma no se
parece a la causa. Van con valor por defecto, así que **no** hay que ponerlas
salvo en el caso que se indica.

| Variable | Por defecto | Cuándo se toca |
|---|---|---|
| `MATCHER_EFIMERO` | se deduce de `MATCHER_BD` | Poner `0` cuando la base vive en `/tmp` pero sobre un disco montado de verdad. Es lo que apaga el cartel de "los datos se borran" |
| `MATCHER_HOST` | `127.0.0.1` | Sólo al correr `python3 -m webapp.backend.api` a mano. En Docker el `CMD` ya pone `0.0.0.0` |
| `MATCHER_PUERTO` | `8820` | Ídem. **En Railway/Render NO se toca**: esos inyectan `PORT` y el contenedor lo lee primero |
| `MATCHER_URL_APP` | vacío | La URL donde vive la app, para el botón de la landing. Vacío = la landing no muestra el botón, en vez de mandarte a una URL rota |
| `MATCHER_EMAIL_REMITENTE` | `onboarding@resend.dev` | Cuando verificaste tu dominio en Resend y querés mandar desde `avisos@tudominio.com` (ver sección 2 bis) |
| `STRIPE_API_KEY` | vacío | Sólo si algún día se activa Stripe. Hoy la pasarela no está en uso: sin esta variable, `pagos` la reporta como no configurada y no aparece |

**`PORT` no está en esta tabla a propósito**: no la pone nadie a mano, la inyecta
la plataforma. El contenedor la lee antes que `MATCHER_PUERTO`
(`tests/test_despliegue.py`).

---

## 2. Tu propia cuenta en Gold (la "licencia del dueño")

**Matcher no tiene licencias.** No es un programa que se compra una vez: es una
suscripción. No hay archivo de licencia, ni clave de activación, ni nada que
descargar — pagar levanta el **plan de tu cuenta** en el servidor, y ese plan te
sigue a la web, al APK y al programa de Windows con sólo iniciar sesión. La
descarga del APK y del `.exe` es libre y gratis para cualquiera; lo que se cobra
es el plan.

Para que TU cuenta tenga Gold sin pagarte a vos mismo:

| Variable | Valor |
|---|---|
| `MATCHER_CUENTAS_DUENIO` | `vieraschiavi@gmail.com,arcortito@gmail.com` |

Esas cuentas quedan en Gold al iniciar sesión, por 365 días, renovándose sola.
**No inventa un pago**: el historial de cobros sigue mostrando sólo lo que se
cobró de verdad. Sin la variable, la lista está vacía y no hay ninguna cuenta
privilegiada. No acepta comodines (`*@gmail.com` no funciona, a propósito).

---

## 2 bis. La demo bajo pedido (Resend)

La demo **no es pública ni descargable**: la landing muestra el video y un
formulario. Quien lo llena queda registrado y te llega el aviso.

### Sin configurar nada

Funciona igual: el pedido se guarda y lo ves en **Panel → Pedidos de demo**.
No se manda mail, y el panel te lo dice con todas las letras para que no te
enteres por un prospecto que reclama.

### Con Resend (recomendado, gratis)

Panel: <https://resend.com/api-keys>

1. Creá la cuenta con **vieraschiavi@gmail.com** (importante, ver abajo).
2. **API Keys → Create API Key**, permiso *Sending access*. Copiala: se ve
   una sola vez.
3. En Vercel → Settings → Environment Variables:

| Variable | Valor |
|---|---|
| `RESEND_API_KEY` | `re_...` |
| `MATCHER_EMAIL_DEMOS` | `vieraschiavi@gmail.com` (opcional, ya es el default) |

**El detalle que no está en el botón de "empezar":** sin dominio propio
verificado, Resend sólo deja mandar **desde** `onboarding@resend.dev` y **sólo
hacia la dirección de tu propia cuenta de Resend**. Para esto alcanza —el aviso
va a tu mail— pero por eso importa crear la cuenta con el mail donde querés
recibir. Cuando tengas dominio, lo verificás (unos registros DNS) y ponés
`MATCHER_EMAIL_REMITENTE=demos@tudominio.com`.

Plan gratis: 3.000 mails por mes, 100 por día. Para pedidos de demo sobra.

### Con tu propio SMTP (alternativa)

Si ya tenés servidor de correo y no querés sumar otro servicio:
`MATCHER_SMTP_HOST`, `MATCHER_SMTP_PUERTO` (587), `MATCHER_SMTP_USUARIO`,
`MATCHER_SMTP_CLAVE`. Resend tiene prioridad si están los dos.

### Volver a abrir la demo (si alguna vez querés)

| Variable | Valor |
|---|---|
| `MATCHER_DEMO_PUBLICA` | `1` para mostrar las cuentas de demo en la entrada |
| `VITE_CLAVE_DEMO` | la contraseña, al compilar el frontend |

Vienen apagadas. Y **cambiá `MATCHER_DEMO_CLAVE`**: la contraseña vieja
(`matcher2026`) estuvo publicada en la pantalla de entrada y en el repositorio,
así que hay que darla por conocida.

---

## 2 ter. Alerta por mail cuando alguien quiere comprar

**Para qué sirve.** Si tenés varios proyectos y el hosting pago se cobra por
equipo activado, pagarlo por adelantado en todos es apostar contra una
hipótesis. Estas dos alertas contestan la única pregunta que decide eso:
**¿hay alguien intentando pagar?**

Llegan dos mails distintos, y no valen lo mismo:

| Mail | Cuándo | Qué significa |
|---|---|---|
| `alguien quiere comprar…` | abrió el checkout | **Intención.** No entró plata. Buena parte de los checkouts no se terminan |
| `COBRADO USD …` | la pasarela acreditó | **Plata.** Éste es el que importa |

Los dos traen quién fue, qué plan, cuánto, y un contexto con los intentos de
los últimos 30 días y lo facturado hasta hoy — para que el mail sirva para
decidir algo, no sólo para avisar.

### Qué configurar

Nada nuevo: usa el mismo `RESEND_API_KEY` (o el SMTP) de la sección 2 bis.
**Sin proveedor de correo configurado no manda nada y no rompe nada** — los
intentos igual quedan en el panel.

| Variable | Valor | Para qué |
|---|---|---|
| `MATCHER_ALERTA_INTENCION` | `0` para apagarla | Si algún día hay volumen, ésta se vuelve ruido |
| `MATCHER_ALERTA_COBRO` | `0` para apagarla | La del dinero. Dejala prendida |

Son dos variables separadas a propósito: se puede callar la de intención sin
perder la de cobro.

### Tres cosas que hace bien, y por qué importan

- **Se dispara en el servidor, no en un `onClick`.** Un click del navegador se
  pierde con un bloqueador, se repite si la persona insiste, y lo manda el
  cliente, así que no se puede creer. La señal es el checkout creado, que ya
  quedó escrito en la tabla `pagos` con monto y plan de verdad.
- **No demora la compra.** El aviso sale en segundo plano: quien está
  comprando no espera al proveedor de correo.
- **Si el mail se cae, la compra sigue.** Hay un test que rompe el envío a
  propósito y exige que el checkout salga igual.

### Lo que esto NO resuelve

No sirve para vender desde un plan de hosting que prohíbe el uso comercial.
El sitio ya ofrece la venta desde que está publicado, haya clicks o no, y la
alerta corre **adentro** de ese mismo backend: si el proveedor lo suspende, se
apaga junto con la venta. Es un medidor de demanda, no una forma de esquivar
los términos de nadie.

---

## 2 quater. La edición OWNER (probar el producto entero sin servidor)

Es un `.exe` aparte que **trae el backend adentro**: levanta su propio servidor
en `127.0.0.1`, con su propia base local sembrada con los perfiles sintéticos, y
funciona **sin internet, sin servidor desplegado y sin credenciales de
pasarela**. Sirve para probar Matcher al 100 % en una PC.

Cómo bajarlo, instalarlo y usarlo: **`descargas-owner/LEEME.md`**.

**No lleva ninguna clave**, y es lo importante de esta sección:

- No hay token, licencia ni clave de activación adentro del instalador. Matcher
  vende suscripción, no licencias (sección 2), así que no hay nada que
  desbloquear. Un token válido metido en un instalador publicado en un repo no
  es una licencia: es una credencial filtrada — la firma impide inventar
  licencias nuevas, no impide copiar la que está publicada.
- La pasarela queda en `demo`, que dice en pantalla que no mueve plata. En local
  no se cobra ni se simula un cobro.
- La cuenta de dueño **no** sale de `MATCHER_CUENTAS_DUENIO` acá: en una PC no
  hay panel de plataforma donde poner variables de entorno. Sale de un archivo
  de texto, `duenio.txt`, en la carpeta de datos del usuario — se abre desde el
  menú **Matcher → Cuenta de dueño (duenio.txt)…**. Se crea vacío, con
  instrucciones adentro: nunca hay una cuenta privilegiada de fábrica.

Lo fija `tests/test_owner.py`, que entre otras cosas falla si aparece algo con
pinta de credencial en cualquiera de los archivos de esta edición.

---

## 3. MercadoPago

Panel: <https://www.mercadopago.com.uy/developers/panel>

1. Entrá con tu cuenta de MercadoPago (la que recibe la plata).
2. **Tus integraciones → Crear aplicación**. Tipo: *Pagos online*, modelo
   *Checkout Pro*.
3. En la aplicación, sección **Credenciales**:
   - **Credenciales de prueba** para probar sin mover plata.
   - **Credenciales de producción** para cobrar de verdad.
4. Copiá el **Access Token** (empieza con `TEST-` o `APP_USR-`).

| Variable | De dónde sale | Obligatoria |
|---|---|---|
| `MATCHER_PASARELA` | poné `mercadopago` | sí, si no queda en `demo` |
| `MERCADOPAGO_ACCESS_TOKEN` | Credenciales → Access Token | sí |
| `MERCADOPAGO_WEBHOOK_SECRET` | ver abajo | **sí** |

### El webhook (esto es lo que hace que el plan se active solo)

En la misma aplicación: **Webhooks → Configurar notificaciones**.

- URL: `https://tu-dominio/api/pagos/webhook/mercadopago`
- Evento: **Pagos** (`payment`)
- Al guardar, MercadoPago muestra una **clave secreta**: ésa va en
  `MERCADOPAGO_WEBHOOK_SECRET`.

**Sin el secreto del webhook, Matcher rechaza todas las notificaciones** (una
notificación sin firmar es que cualquiera en internet te active planes gratis
mandando un POST). Y sin webhook, el plan sólo se activa si la persona vuelve a
la app después de pagar; si cierra el navegador, paga y no recibe nada.

### Probar sin gastar plata

Con las credenciales de prueba, MercadoPago da tarjetas de test:
<https://www.mercadopago.com.uy/developers/es/docs/checkout-pro/additional-content/test-cards>

---

## 4. PayPal (opcional)

Panel: <https://developer.paypal.com/dashboard/applications>

1. **Apps & Credentials** → *Create App* (tipo *Merchant*).
2. Copiá **Client ID** y **Secret**.
3. **Webhooks** → *Add Webhook*:
   URL `https://tu-dominio/api/pagos/webhook/paypal`, evento
   `CHECKOUT.ORDER.APPROVED` y `PAYMENT.CAPTURE.COMPLETED`. Copiá el
   **Webhook ID**.

| Variable | Valor |
|---|---|
| `PAYPAL_CLIENT_ID` | Client ID |
| `PAYPAL_CLIENT_SECRET` | Secret |
| `PAYPAL_WEBHOOK_ID` | el id del webhook |
| `PAYPAL_ENTORNO` | `sandbox` para probar, `live` para cobrar |

`PAYPAL_ENTORNO` viene en `sandbox` por defecto **a propósito**: para cobrar de
verdad hay que ponerlo explícitamente.

---

## 5. dLocal (opcional, tarjetas locales de Latinoamérica)

Panel: <https://merchants.dlocal.com> → *Integration → API Keys*

| Variable | Valor |
|---|---|
| `DLOCAL_X_LOGIN` | x_login |
| `DLOCAL_X_TRANS_KEY` | x_trans_key |
| `DLOCAL_SECRET_KEY` | secret key |

Webhook: `https://tu-dominio/api/pagos/webhook/dlocal`

---

## 6. Login con Google (opcional)

Panel: <https://console.cloud.google.com/apis/credentials>

1. **Pantalla de consentimiento de OAuth** → Externo. Ámbitos: `email`,
   `profile`, `openid` y nada más (cada ámbito extra suma revisión).
2. **Credenciales → Crear credenciales → ID de cliente de OAuth** → tipo
   **Aplicación web**.
3. **URI de redireccionamiento autorizado**, exacto:
   `https://tu-dominio/api/auth/google/callback`

| Variable | Valor |
|---|---|
| `GOOGLE_CLIENT_ID` | ID de cliente |
| `GOOGLE_CLIENT_SECRET` | Secreto de cliente |

Sin las dos, el botón "Continuar con Google" **no aparece**. No hay modo
simulado: un login de mentira es una puerta abierta si se despliega.

---

## 7. Facebook (opcional)

Panel: <https://developers.facebook.com/apps>

App tipo *Consumidor* → producto *Inicio de sesión con Facebook* → *Web*.
Redirección: `https://tu-dominio/api/auth/facebook/callback`

| Variable | Valor |
|---|---|
| `FACEBOOK_APP_ID` | Identificador de la app |
| `FACEBOOK_APP_SECRET` | Clave secreta |

---

## 8. Firmar la app (para publicar)

### Android — clave de firma

```bash
keytool -genkey -v -keystore matcher.keystore -alias matcher \
        -keyalg RSA -keysize 2048 -validity 10000
```

Te pide una contraseña: **guardala en un gestor de contraseñas y hacé copia del
archivo `.keystore`**. Si se pierde, no se puede volver a publicar
actualizaciones de la misma app en Play Store, nunca. No hay recuperación.

Para el CI, en GitHub → Settings → Secrets and variables → Actions:

| Secret | Valor |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | `base64 -w0 matcher.keystore` |
| `ANDROID_KEYSTORE_PASS` | la contraseña del keystore |
| `ANDROID_KEY_ALIAS` | `matcher` |
| `ANDROID_KEY_PASS` | la contraseña de la clave |

### Windows — firma del `.exe` (opcional)

Sin certificado, SmartScreen dice "editor desconocido" la primera vez. No
bloquea la instalación. El certificado se compra aparte (USD 200–400/año) y su
clave **no va al repo**: una clave de firma filtrada no se rota, hay que
revocar el certificado y comprar otro.

---

## 8 bis. Las descargas y el disco donde se instala

### Dónde vive el archivo que la gente baja

El `.exe` pesa unos 77 MB y el APK unos 30. **No van en el repo**: Git no es un
servidor de descargas, y un binario por versión infla el clon para siempre sin
poder borrarlo del historial. Los arma el CI en máquinas de GitHub (gratis) y
quedan publicados en una Release. Esa URL de Release es la que va acá:

| Variable | Valor | Si falta |
|---|---|---|
| `MATCHER_URL_EXE` | URL del `.exe` en la Release | `/api/descargar/exe` da 404 |
| `MATCHER_URL_APK` | URL del `.apk` | `/api/descargar/apk` da 404 |
| `MATCHER_URL_IOS` | link de TestFlight / App Store | ídem |

**La descarga exige haber iniciado sesión.** Es lo que permite responder "qué
bajó cada cliente" en Panel → *Cliente por cliente*. Registrarse es gratis, así
que no le cierra la puerta a nadie.

Y lo que conviene tener claro: **el archivo es el mismo para todos.** No hay un
`.exe` de Gold y otro de gratis, y no debe haberlo — un binario no puede hacer
cumplir un plan (se lo parchea, o se pasa el link por WhatsApp). Lo que cambia
según lo que cada uno paga lo decide el servidor cuando la persona entra con su
cuenta, y por eso vale igual en la web, en el APK y en el `.exe`.

### Que no se instale en el disco C

Pedido explícito: la instalación **no** propone C: por defecto.
`assets/marca/instalador.nsh` busca un disco de datos **fijo** (no un pendrive
ni una unidad de red), con más de 1 GB libre, y **prueba a escribir** antes de
proponerlo. Si lo encuentra, propone `D:\Matcher` (o la letra que sea).

**Si la máquina tiene un solo disco, cae en C:** — y tiene que ser así: un
instalador que se planta porque no encontró un `D:` no instala en la mayoría de
las computadoras. En todos los casos la pantalla deja cambiar la carpeta.

No hace falta configurar nada para esto: va adentro del instalador.

---

## 8 ter. Lo que bloquea producción HOY

Ordenado por lo que más duele. Lo de arriba no se arregla con código.

### 1. La base se borra sola (BLOQUEANTE) — mover a Railway

`/api/salud` dice `"almacenamiento_efimero": true`. En Vercel el único
directorio escribible es `/tmp`, cada instancia tiene el suyo, y se vacía en el
próximo arranque en frío. **Se pierden las cuentas Y los pagos.**

No es un bug ni lo arregla el plan Pro: Vercel corre funciones sin estado, por
diseño. Con la base borrándose no hay dónde registrar un cobro de MercadoPago,
así que esto bloquea el cobro, no sólo las cuentas.

El repo ya trae todo lo que hace falta (`Dockerfile` + `railway.json`). Son
cinco pasos:

1. **railway.app** → *New Project* → *Deploy from GitHub repo* → `vieraschiavi/Matcher`.
   Railway lee `railway.json` y usa el `Dockerfile`; no autodetecta.
2. Servicio → **Settings → Volumes → New Volume**, punto de montaje **`/datos`**.
   Ése es el que la imagen espera (`MATCHER_BD=/datos/matcher.db`).
3. Servicio → **Variables**:

| Variable | Valor |
|---|---|
| `MATCHER_SECRETO` | 48 caracteres al azar (sin esto las sesiones se caen en cada reinicio) |
| `MATCHER_DEMO` | `0` |
| `MATCHER_CUENTAS_DUENIO` | `vieraschiavi@gmail.com,arcortito@gmail.com` |
| `MATCHER_DEMO_CLAVE` | una nueva — la vieja está quemada |
| `RESEND_API_KEY` | opcional, para los avisos de compra |

4. **Settings → Networking → Generate Domain**. Copiá la URL y ponela también
   en `MATCHER_URL_PUBLICA` (la usan el login externo y los webhooks).
5. Comprobalo:

```bash
curl https://tu-url.up.railway.app/api/salud
# almacenamiento_efimero tiene que decir FALSE
```

**El puerto no lo configures.** Railway inyecta `PORT` y el contenedor lo lee
(`tests/test_despliegue.py` lo fija). Ese detalle hacía fallar el healthcheck
con el build en verde, que se ve como "la app está rota" cuando en realidad
arrancó bien y nadie le hablaba al puerto donde escuchaba.

**La web pública (`landing/`) puede seguir en Vercel**: son tres HTML estáticos
sin backend. Lo que se muda es la app.

### 2. Los pagos están en modo demo

`MATCHER_PASARELA` viene en `demo`, que **no mueve plata** y lo dice en
pantalla. Sección 3 de este documento para conectar MercadoPago de verdad.
Hasta que eso esté, el producto no cobra.

### 3. Sin firma, Windows dice "editor desconocido"

El instalador se arma y funciona, pero sin certificado de firma de código
SmartScreen muestra el cartel la primera vez. No rompe nada; espanta a la
mitad de los que lo bajan. El certificado se compra aparte (sección 8) y la
clave **no va al repo**.

### 4. El login con Google no existe todavía

Sin `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET` el botón simplemente no
aparece — a propósito, no hay modo simulado. Sección 6.

### 5. La clave de demo está quemada

`matcher2026` estuvo publicada en la pantalla de entrada y en el repositorio
público. Cambiá `MATCHER_DEMO_CLAVE`.

Las cuentas de `MATCHER_CUENTAS_DUENIO` que todavía la tengan la pierden solas en
el próximo arranque: pasan a `MATCHER_DEMO_CLAVE` y, si no la pusiste, quedan
bloqueadas hasta que la pongas y reinicies.

---

## 9. Checklist antes de cobrarle a alguien de verdad

- [ ] `MATCHER_PASARELA=mercadopago` (con `demo` **no se cobra nada**)
- [ ] `MERCADOPAGO_ACCESS_TOKEN` de **producción**, no el `TEST-`
- [ ] `MERCADOPAGO_WEBHOOK_SECRET` puesto y webhook configurado
- [ ] `MATCHER_URL_PUBLICA` apuntando al dominio real (el webhook y el
      redirect de vuelta se arman con esto)
- [ ] `MATCHER_DEMO=0` — con `1` la base se llena de perfiles sintéticos
- [ ] `MATCHER_BD` sobre un disco que persista
- [ ] Probado el circuito completo con una tarjeta de prueba
- [ ] Política de privacidad publicada (la piden las dos tiendas)
- [ ] `MATCHER_DEMO_CLAVE` cambiada — la vieja (`matcher2026`) estuvo publicada
      en el repositorio y hay que darla por conocida
- [ ] `RESEND_API_KEY` puesta, o asumido que los pedidos de demo sólo se ven en
      el panel
- [ ] `MATCHER_URL_EXE` / `MATCHER_URL_APK` apuntando a la Release publicada

Para ver cómo quedó, sin exponer ninguna credencial:

```bash
curl https://tu-dominio/api/pagos/planes-disponibles
# {"pasarela": "mercadopago", "configurada": true}
```

`configurada: false` quiere decir que falta alguna credencial de esa pasarela.
