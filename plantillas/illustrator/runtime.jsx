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

var F_BLACK, F_MEDIUM, F_NEG, F_ETQ;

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
  if (e.bn) { // a escala de grises (Edición > Editar colores > Convertir a escala de grises)
    try { app.activeDocument.selection = null; g.pageItems[0].selected = true; app.executeMenuCommand("Colors7"); app.activeDocument.selection = null; }
    catch (eg) { avisos.push("Pasá a blanco y negro la foto " + e.archivo + " (Edición > Editar colores > Convertir a escala de grises)"); }
  }
  var m = g.pathItems.rectangle(p[1], p[0], e.w, e.h);
  m.clipping = true; g.clipped = true;
  if (e.multiplicar) g.blendingMode = BlendModes.MULTIPLY;
  if (e.borde) {
    var bo = layer.pathItems.rectangle(p[1], p[0], e.w, e.h);
    bo.filled = false; bo.stroked = true; bo.strokeColor = rgb(e.borde); bo.strokeWidth = e.borde_ancho || 4; bo.name = "borde foto";
  }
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
        var fr = e.resaltado_negrita ? F_NEG : F_BLACK;
        if (fr) ch.characterAttributes.textFont = fr;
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
  if (e.rotar) tf.rotate(-e.rotar, true, false, false, false, Transformation.CENTER); // fuente vertical (10/12/2026); en Illustrator el giro positivo es antihorario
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


// ---------------------------------------------------------------------------
// Estilo "vertigo" (estructura de Vértigo con el manual de marca de Soda, 2/12/2026)

function puntual(layer, mesa, x, y, contenido, f, tam, color, track) {
  var t = layer.textFrames.add();
  t.contents = contenido;
  var ca = t.textRange.characterAttributes;
  if (f) ca.textFont = f;
  ca.size = tam; ca.fillColor = rgb(color);
  if (track) ca.tracking = track;
  var p = P(mesa, x, y);
  t.position = p;
  return t;
}

// Pastilla: texto en mayúsculas sobre un rectángulo redondeado (fecha y etiqueta de contexto)
function pastilla(layer, mesa, e) {
  var t = puntual(layer, mesa, e.x, e.y, e.texto.toUpperCase(), F_ETQ, e.tam || 30, e.color, 40);
  var b = contornoAlto(t), px = (e.tam || 30) * 0.6, py = (e.tam || 30) * 0.42;
  var h = (b[1] - b[3]) + py * 2;
  var r = layer.pathItems.roundedRectangle(b[1] + py, b[0] - px, (b[2] - b[0]) + px * 2, h, h / 2, h / 2);
  r.filled = true; r.fillColor = rgb(e.fondo); r.stroked = false; r.name = "pastilla";
  r.move(t, ElementPlacement.PLACEAFTER);
  if (e.derecha) { // alinear el borde derecho de la pastilla a x + derecha
    var dx = (P(mesa, e.derecha, 0)[0]) - (b[2] + px);
    t.translate(dx, 0); r.translate(dx, 0);
  }
  t.name = "pastilla " + e.texto;
}

// Título con resaltado de marcador: una línea por renglón, cada una con su franja detrás
function marcador(layer, mesa, e) {
  var y = e.y;
  for (var i = 0; i < e.lineas.length; i++) {
    var t = puntual(layer, mesa, e.x, y, e.lineas[i].toUpperCase(), F_BLACK, e.tam, e.color, 0);
    var b = contornoAlto(t), pad = e.tam * 0.12;
    var r = layer.pathItems.rectangle(b[1] + pad, b[0] - pad, (b[2] - b[0]) + pad * 2, (b[1] - b[3]) + pad * 2);
    r.filled = true; r.fillColor = rgb(e.fondo); r.stroked = false; r.name = "marcador";
    r.move(t, ElementPlacement.PLACEAFTER);
    t.name = "título " + (i + 1);
    y += e.tam * 1.02;
  }
}

// Degradé a negro en la parte de abajo de la portada, para que se lea el título
function degrade(layer, mesa, e) {
  var gr = app.activeDocument.gradients.add();
  gr.name = "Soda degradé portada"; gr.type = GradientType.LINEAR;
  var s0 = gr.gradientStops[0], s1 = gr.gradientStops[1];
  var c = e.color || "#000000";
  s0.rampPoint = e.desde || 35; s0.color = rgb(c); s0.opacity = 0;
  s1.rampPoint = e.lleno || 100; s1.color = rgb(c); s1.opacity = e.opacidad || 82;
  if (e.lleno && e.lleno < 100) { var s2 = gr.gradientStops.add(); s2.rampPoint = 100; s2.color = rgb(c); s2.opacity = e.opacidad || 82; }
  var p = P(mesa, e.x || 0, e.y || 0);
  var r = layer.pathItems.rectangle(p[1], p[0], e.w || 1080, e.h || 1350);
  var gc = new GradientColor(); gc.gradient = gr;
  r.filled = true; r.fillColor = gc; r.stroked = false;
  // de arriba (transparente) hacia abajo (opaco); con hacia "arriba", al revés
  r.rotate(e.hacia === "arriba" ? 90 : -90, false, false, true, false, Transformation.CENTER);
  r.name = "degradé";
}

function velo(layer, mesa, e) {
  var p = P(mesa, e.x || 0, e.y || 0);
  var r = layer.pathItems.rectangle(p[1], p[0], e.w || 1080, e.h || 1350);
  r.filled = true; r.fillColor = rgb(e.color || "#000000"); r.stroked = false; r.opacity = e.opacidad || 40; r.name = "velo";
}

// Las flechas » de la plantilla de Soda
function flechas(layer, mesa, e) {
  var f = new File(CARPETA + "/logos/" + e.archivo);
  if (!f.exists) { avisos.push("Falta " + e.archivo); return; }
  var g = layer.groupItems.createFromFile(f);
  var k = e.h / g.height; g.resize(k * 100, k * 100);
  g.position = P(mesa, e.x, e.y); g.name = "FLECHAS »";
}

// Trama de semitono (logos/trama.png) sobre la foto, recortada a su recuadro
function trama(layer, mesa, e) {
  var f = new File(CARPETA + "/logos/" + e.archivo);
  if (!f.exists) { avisos.push("Falta " + e.archivo); return; }
  var g = layer.groupItems.add();
  var pi = g.placedItems.add(); pi.file = f;
  pi.width = 1080; pi.height = 1350; pi.position = P(mesa, 0, 0); pi.embed();
  var p = P(mesa, e.x, e.y);
  var m = g.pathItems.rectangle(p[1], p[0], e.w, e.h); m.clipping = true; g.clipped = true;
  g.opacity = e.opacidad || 22; g.name = "trama de semitono";
}

// Textura (polvo en Oscurecer, trama en Superponer) recortada a su recuadro, como en el .ai de la redacción
function textura(layer, mesa, e) {
  var f = new File(CARPETA + "/logos/" + e.archivo);
  if (!f.exists) { avisos.push("Falta " + e.archivo); return; }
  var g = layer.groupItems.add();
  var pi = g.placedItems.add(); pi.file = f;
  var k = Math.max(e.w / pi.width, e.h / pi.height);
  pi.width = pi.width * k; pi.height = pi.height * k;
  var p = P(mesa, e.x, e.y);
  pi.position = [p[0] - (pi.width - e.w) / 2, p[1] + (pi.height - e.h) / 2]; pi.embed();
  var m = g.pathItems.rectangle(p[1], p[0], e.w, e.h); m.clipping = true; g.clipped = true;
  g.opacity = e.opacidad || 100;
  g.blendingMode = e.modo === "overlay" ? BlendModes.OVERLAY : (e.modo === "darken" ? BlendModes.DARKEN : BlendModes.NORMAL);
  g.name = "textura " + e.archivo + " (" + e.modo + ")";
}

// Punto de la línea de tiempo
function circulo(layer, mesa, e) {
  var p = P(mesa, e.cx - e.r, e.cy - e.r);
  var c = layer.pathItems.ellipse(p[1], p[0], e.r * 2, e.r * 2);
  c.filled = true; c.fillColor = rgb(e.color); c.stroked = false; c.name = "punto";
}

// Rótulo: texto en mayúsculas en una caja rectangular con sombra desplazada (renglones separados con |)
function rotuloV(layer, mesa, e) {
  var lineas = e.texto.toUpperCase().split("|"), tam = e.tam;
  var t = puntual(layer, mesa, e.x + tam * 0.32, e.y + tam * 0.16, lineas.join("\r"), e.negra ? F_BLACK : F_MEDIUM, tam, e.color, 0);
  try { t.textRange.paragraphAttributes.autoLeadingAmount = 108; } catch (er) {}
  var b = contornoAlto(t), px = tam * 0.32, py = tam * 0.16;
  var w = e.w || ((b[2] - b[0]) + px * 2), h = (b[1] - b[3]) + py * 2, s = Math.max(6, Math.round(tam * 0.22));
  var r = layer.pathItems.rectangle(b[1] + py, b[0] - px, w, h);
  r.filled = true; r.fillColor = rgb(e.fondo); r.stroked = false; r.name = "caja " + (e.nombre || "rótulo");
  var sh = layer.pathItems.rectangle(b[1] + py - s, b[0] - px + s, w, h);
  sh.filled = true; sh.fillColor = rgb(e.sombra); sh.stroked = false; sh.name = "sombra " + (e.nombre || "rótulo");
  r.move(t, ElementPlacement.PLACEAFTER); sh.move(r, ElementPlacement.PLACEAFTER);
  t.name = (e.nombre || "rótulo") + " " + lineas.join(" ");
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
  F_NEG = fuente(["RightGrotesk-Bold", "RightGrotesk-TightBold", "RightGrotesk-CompactBlack", "Arial-BoldMT"]);
  F_ETQ = fuente(["RightGrotesk-WideMedium", "Right Grotesk Wide Medium", "RightGrotesk-Medium", "Arial-BoldMT"]);
  var n = DATOS.placas.length, sep = 0; // mesas pegadas: las fotos que cruzan siguen de una placa a la otra
  var doc = app.documents.add(DocumentColorSpace.RGB, 1080, 1350);
  // El lienzo de Illustrator mide 16383 pt y está centrado en la primera mesa: con 9 placas o más, en fila desde x=0,
  // se salía del lienzo (error 'CoOA', carrusel La Perla, 4/12/2026). La fila va centrada en el lienzo.
  var x0 = -Math.floor((n - 1) / 2) * (1080 + sep);
  doc.artboards[0].artboardRect = [x0, 0, x0 + 1080, -1350];
  for (var i = 1; i < n; i++) doc.artboards.add([x0 + i * (1080 + sep), 0, x0 + i * (1080 + sep) + 1080, -1350]);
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
        else if (e.tipo === "pastilla") pastilla(cTextos, mesa, e);
        else if (e.tipo === "marcador") marcador(cTextos, mesa, e);
        else if (e.tipo === "degrade") degrade(cFotos, mesa, e);
        else if (e.tipo === "velo") velo(cFotos, mesa, e);
        else if (e.tipo === "flechas") flechas(cLogo, mesa, e);
        else if (e.tipo === "trama") trama(cFotos, mesa, e);
        else if (e.tipo === "textura") textura(cFotos, mesa, e);
        else if (e.tipo === "circulo") circulo(cTextos, mesa, e);
        else if (e.tipo === "rotulo") rotuloV(cTextos, mesa, e);
      } catch (err) { avisos.push("Placa " + (k + 1) + ", " + e.tipo + ": " + err); }
    }
  }
  cRef.visible = false; cRef.locked = true;
  var salida = new File(CARPETA + "/" + DATOS.salida);
  doc.saveAs(salida);
  alert("Listo: " + DATOS.salida + "\n\n" + (avisos.length ? "Avisos:\n" + avisos.join("\n") : "Sin avisos."));
}

armar();
