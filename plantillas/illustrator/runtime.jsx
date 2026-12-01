// ---------------------------------------------------------------------------
// Armado del carrusel en Illustrator (generado por el motor de Soda).
// Crea un documento con una mesa de 1080x1350 por placa y todo editable, en capas:
// REFERENCIA (las placas en PNG, oculta y bloqueada), FONDOS, FOTOS (con máscara), TEXTOS y LOGO.
// Necesita Right Grotesk instalada (CompactBlack y Medium). Si falta, usa Arial y avisa.
// ---------------------------------------------------------------------------
#target illustrator

var CARPETA = File($.fileName).parent;
var avisos = [];

function rgb(hex) {
  var c = new RGBColor();
  hex = hex.replace("#", "");
  c.red = parseInt(hex.substr(0, 2), 16); c.green = parseInt(hex.substr(2, 2), 16); c.blue = parseInt(hex.substr(4, 2), 16);
  return c;
}

function fuente(nombres) {
  for (var i = 0; i < nombres.length; i++) {
    try { return app.textFonts.getByName(nombres[i]); } catch (e) {}
  }
  avisos.push("No encontré la fuente " + nombres[0] + ". Usé Arial.");
  try { return app.textFonts.getByName("ArialMT"); } catch (e2) { return null; }
}

var F_BLACK, F_MEDIUM;

function capa(doc, nombre) {
  try { return doc.layers.getByName(nombre); } catch (e) {}
  var l = doc.layers.add(); l.name = nombre; return l;
}

// coordenadas de la placa (arriba a la izquierda, en px) a coordenadas del documento
function P(mesa, x, y) {
  var r = mesa.artboardRect;
  return [r[0] + x, r[1] - y];
}

function rect(layer, mesa, e) {
  var p = P(mesa, e.x, e.y);
  var r = layer.pathItems.rectangle(p[1], p[0], e.w, e.h);
  r.filled = true; r.fillColor = rgb(e.color); r.stroked = false; r.name = e.nombre || "fondo";
  return r;
}

function foto(layer, mesa, e) {
  var f = new File(CARPETA + "/imagenes/" + e.archivo);
  if (!f.exists) { avisos.push("Falta la imagen " + e.archivo); return; }
  var g = layer.groupItems.add();
  var pi = g.placedItems.add(); pi.file = f;
  var p = P(mesa, e.x, e.y), w, h, izq, arr;
  if (e.recorte) { // mostrar exactamente esa zona de la foto original
    var rw = e.recorte[2] - e.recorte[0], rh = e.recorte[3] - e.recorte[1];
    var kk = Math.max(e.w / rw, e.h / rh);
    w = e.orig[0] * kk; h = e.orig[1] * kk;
    pi.width = w; pi.height = h;
    izq = p[0] - e.recorte[0] * kk + (e.w - rw * kk) / 2;
    arr = p[1] + e.recorte[1] * kk - (e.h - rh * kk) / 2;
  } else {
    var k = Math.max(e.w / pi.width, e.h / pi.height);
    w = pi.width * k; h = pi.height * k;
    pi.width = w; pi.height = h;
    izq = p[0] - e.foco[0] * (w - e.w); arr = p[1] + e.foco[1] * (h - e.h);
  }
  pi.position = [izq, arr];
  pi.embed();
  var m = g.pathItems.rectangle(p[1], p[0], e.w, e.h);
  m.clipping = true; g.clipped = true;
  g.name = "FOTO " + e.archivo + (e.bn ? " (va en blanco y negro: Edición > Editar colores > Convertir a escala de grises)" : "") + " (doble clic para reencuadrar)";
}

function logo(layer, mesa, e) {
  var f = new File(CARPETA + "/logos/" + e.archivo);
  if (!f.exists) { avisos.push("Falta el logo " + e.archivo); return; }
  var g = layer.groupItems.createFromFile(f);
  var k = e.h / g.height;
  g.resize(k * 100, k * 100);
  var x = e.centrado ? (1080 - g.width) / 2 : e.x;
  var p = P(mesa, x, e.y);
  g.position = [p[0], p[1]];
  g.name = "LOGO SODA";
}

function contornoAlto(tf) {
  // mide dónde terminan de verdad las letras (duplica, pasa a contornos y borra)
  var d = tf.duplicate();
  var o = d.createOutline();
  var b = o.geometricBounds;
  o.remove();
  return b; // [izq, arriba, der, abajo]
}

function desborda(tf) {
  var n = 0;
  for (var i = 0; i < tf.lines.length; i++) n += tf.lines[i].characters.length;
  return n < tf.characters.length - 1;
}

function texto(layer, mesa, e) {
  var p = P(mesa, e.x, e.y);
  var area = layer.pathItems.rectangle(p[1], p[0], e.w, e.h);
  var tf = layer.textFrames.areaText(area);
  var completo = "";
  for (var i = 0; i < e.partes.length; i++) completo += e.partes[i][0];
  tf.contents = e.mayus ? completo.toUpperCase() : completo;
  var base = e.negra ? F_BLACK : F_MEDIUM;
  var tr = tf.textRange;
  if (base) tr.characterAttributes.textFont = base;
  tr.characterAttributes.fillColor = rgb(e.color);
  tr.paragraphAttributes.justification = e.alin === "center" ? Justification.CENTER :
                                         (e.alin === "right" ? Justification.RIGHT : Justification.LEFT);
  var pos = 0;
  for (var j = 0; j < e.partes.length; j++) {
    var largo = e.partes[j][0].length;
    if (e.partes[j][1] && largo) {
      for (var c = pos; c < pos + largo; c++) {
        var ch = tf.characters[c];
        if (F_BLACK) ch.characterAttributes.textFont = F_BLACK;
        ch.characterAttributes.fillColor = rgb(e.color_resaltado);
      }
    }
    pos += largo;
  }
  // tamaño: arranca en el de la placa y achica hasta que entra
  var t = e.tam;
  tr.characterAttributes.size = t;
  tr.characterAttributes.autoLeading = false;
  tr.characterAttributes.leading = t * e.interlineado;
  var vueltas = 0;
  while (desborda(tf) && t > 14 && vueltas < 80) {
    t -= 1; vueltas++;
    tr.characterAttributes.size = t;
    tr.characterAttributes.leading = t * e.interlineado;
  }
  if (desborda(tf)) avisos.push("Placa " + e.placa + ": un texto no entra, revisalo (" + completo.substr(0, 30) + "...)");
  // alineación vertical
  var b = contornoAlto(tf);
  var abajoCaja = p[1] - e.h, usado = b[1] - b[3];
  if (e.v === "end") tf.translate(0, -((b[3] - abajoCaja)));
  if (e.v === "center") tf.translate(0, -((b[3] - abajoCaja) - (e.h - usado) / 2) + 0);
  tf.name = e.nombre || "texto";
  // zócalo: barra detrás del texto + sombra dura
  if (e.barra) {
    var bb = contornoAlto(tf), pad = t * 0.22;
    var sombra = layer.pathItems.rectangle(bb[1] + pad * 0.6 - t * 0.08, bb[0] - pad + t * 0.08, (bb[2] - bb[0]) + pad * 2, (bb[1] - bb[3]) + pad * 1.2);
    sombra.filled = true; sombra.fillColor = rgb("#0D0D0D"); sombra.stroked = false; sombra.name = "sombra zócalo";
    var barra = layer.pathItems.rectangle(bb[1] + pad * 0.6, bb[0] - pad, (bb[2] - bb[0]) + pad * 2, (bb[1] - bb[3]) + pad * 1.2);
    barra.filled = true; barra.fillColor = rgb(e.barra); barra.stroked = false; barra.name = "barra zócalo";
    sombra.move(tf, ElementPlacement.PLACEAFTER);
    barra.move(tf, ElementPlacement.PLACEAFTER);
  }
  if (e.bajada) { // barrita roja con la sección, arriba del zócalo
    var tb = contornoAlto(tf), padb = t * 0.22;
    var bt = layer.textFrames.add();
    bt.contents = e.bajada.toUpperCase();
    if (F_MEDIUM) bt.textRange.characterAttributes.textFont = F_MEDIUM;
    bt.textRange.characterAttributes.size = 30;
    bt.textRange.characterAttributes.tracking = 60;
    bt.textRange.characterAttributes.fillColor = rgb("#FFFFFF");
    bt.position = [tb[0] - padb + 16, tb[1] + padb + 30 + 22];
    var bbb = contornoAlto(bt);
    var bs = layer.pathItems.rectangle(bbb[1] + 9 - 5, bbb[0] - 16 + 5, (bbb[2] - bbb[0]) + 32, (bbb[1] - bbb[3]) + 18);
    bs.filled = true; bs.fillColor = rgb("#0D0D0D"); bs.stroked = false;
    var br = layer.pathItems.rectangle(bbb[1] + 9, bbb[0] - 16, (bbb[2] - bbb[0]) + 32, (bbb[1] - bbb[3]) + 18);
    br.filled = true; br.fillColor = rgb(e.color_bajada || "#D8230B"); br.stroked = false; br.name = "bajada";
    bs.move(bt, ElementPlacement.PLACEAFTER); br.move(bt, ElementPlacement.PLACEAFTER);
    bt.name = "bajada (sección)";
  }
  if (e.caja_fondo) { // recuadro blanco con sombra (las notas)
    var cb = contornoAlto(tf), pd = 28;
    var s2 = layer.pathItems.rectangle(cb[1] + pd - 10, cb[0] - pd + 10, e.w + pd * 2, (cb[1] - cb[3]) + pd * 2);
    s2.filled = true; s2.fillColor = rgb("#0D0D0D"); s2.stroked = false;
    var r2 = layer.pathItems.rectangle(cb[1] + pd, cb[0] - pd, e.w + pd * 2, (cb[1] - cb[3]) + pd * 2);
    r2.filled = true; r2.fillColor = rgb(e.caja_fondo); r2.stroked = false; r2.name = "recuadro nota";
    s2.move(tf, ElementPlacement.PLACEAFTER); r2.move(tf, ElementPlacement.PLACEAFTER);
  }
  return tf;
}

function referencia(layer, mesa, archivo) {
  var f = new File(CARPETA + "/referencia/" + archivo);
  if (!f.exists) return;
  var pi = layer.placedItems.add(); pi.file = f;
  pi.width = 1080; pi.height = 1350;
  var p = P(mesa, 0, 0); pi.position = p;
}

function armar() {
  F_BLACK = fuente(["RightGrotesk-CompactBlack", "Right Grotesk Compact Black", "Arial-Black"]);
  F_MEDIUM = fuente(["RightGrotesk-Medium", "Right Grotesk Medium", "ArialMT"]);
  var n = DATOS.placas.length, sep = 0; // mesas pegadas: las fotos que cruzan siguen de una placa a la otra
  var doc = app.documents.add(DocumentColorSpace.RGB, 1080, 1350);
  doc.artboards[0].artboardRect = [0, 0, 1080, -1350];
  for (var i = 1; i < n; i++) doc.artboards.add([i * (1080 + sep), 0, i * (1080 + sep) + 1080, -1350]);
  var cRef = capa(doc, "REFERENCIA (PNG del motor)");
  var cFondos = capa(doc, "FONDOS"), cFotos = capa(doc, "FOTOS"), cTextos = capa(doc, "TEXTOS"), cLogo = capa(doc, "LOGO");
  cLogo.zOrder(ZOrderMethod.BRINGTOFRONT); cTextos.zOrder(ZOrderMethod.SENDBACKWARD);
  cFotos.zOrder(ZOrderMethod.SENDTOBACK); cFondos.zOrder(ZOrderMethod.SENDTOBACK); cRef.zOrder(ZOrderMethod.SENDTOBACK);
  for (var k = 0; k < n; k++) {
    var placa = DATOS.placas[k], mesa = doc.artboards[k];
    mesa.name = "Placa " + (k + 1);
    referencia(cRef, mesa, placa.referencia);
    for (var j = 0; j < placa.elementos.length; j++) {
      var e = placa.elementos[j]; e.placa = k + 1;
      try {
        if (e.tipo === "rect") rect(e.capa === "TEXTOS" ? cTextos : cFondos, mesa, e);
        else if (e.tipo === "foto") foto(cFotos, mesa, e);
        else if (e.tipo === "texto") texto(cTextos, mesa, e);
        else if (e.tipo === "logo") logo(cLogo, mesa, e);
      } catch (err) { avisos.push("Placa " + (k + 1) + ", " + e.tipo + ": " + err); }
    }
  }
  cRef.visible = false; cRef.locked = true;
  var salida = new File(CARPETA + "/" + DATOS.salida);
  doc.saveAs(salida);
  alert("Listo: " + DATOS.salida + "\n\n" + (avisos.length ? "Avisos:\n" + avisos.join("\n") : "Sin avisos."));
}

armar();
