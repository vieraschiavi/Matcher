// A qué página puede navegar la ventana: sólo a la propia app.
//
// El preload se carga en CUALQUIER documento que abra la ventana, y en
// `file://` el `localStorage` es uno solo. Dejando pasar todo `file://`, un
// HTML ajeno soltado sobre Matcher leía la sesión guardada.

const path = require("path");
const { fileURLToPath } = require("url");

const comparable = (ruta) =>
  process.platform === "win32" ? path.resolve(ruta).toLowerCase() : path.resolve(ruta);

/** true sólo si `url` es el index.html de la app (`indice`, ruta en disco). */
function esPaginaDeLaApp(url, indice) {
  try {
    const u = new URL(url);
    return u.protocol === "file:" && comparable(fileURLToPath(u)) === comparable(indice);
  } catch {
    return false; // URL inválida, o file:// con otro equipo como host
  }
}

module.exports = { esPaginaDeLaApp };
