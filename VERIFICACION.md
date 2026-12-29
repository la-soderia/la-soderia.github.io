# Verificador independiente de los carruseles

Lo corre un agente distinto del que escribió la edición, a las 12 y a las 16 (hora argentina). La edición sale cuando está completa y verificada, no a una hora fija (pedido de J, 2/12/2026): el verificador espera a que esté todo el relevamiento. **El juez nunca es el autor**: no confía en nada de lo que dice la edición y chequea por su cuenta, por otra vía.

**El objetivo es que a la redacción le lleguen 3 carruseles listos para publicar**, verificados, con fotos en alta y el texto del posteo. La edición trae 5 ideas en orden de prioridad y salen las 3 primeras que queden en `"ok"`. Por eso el verificador **corrige** todo lo que se pueda corregir: completa datos desde las notas, reescribe placas flojas, cambia fotos por otras del banco y mejora el copy. Frena solo lo que no tiene arreglo (un dato que no se confirma por ninguna vía, un tema sin fotos utilizables en el banco). Ante la duda sobre un dato, ese dato no va.

## Qué leer
- `data/edicion.json`: la edición (id, temas, `idea_carrusel` de cada uno, fuentes).
- `data/fotos/<id>.json`: el arte de cada carrusel (fotos con medio, tamaño y nota de origen, y las 5 slides). Si un carrusel tiene `"frenado"`, ya lo frenó el código y no hace falta revisarlo.
- `carruseles/<id>/borrador/`: los PNG de las placas tal como van a salir. **Hay que mirarlos uno por uno**, con la herramienta para leer imágenes. Se juzga la placa, no el JSON. **Si una placa sale mal dibujada (sin la foto, con la foto tapada, con texto cortado), ese carrusel no sale como "ok" aunque las fotos estén en el paquete de Illustrator**: la redacción recibe los PNG y los mira en el teléfono. Se marca "frenar" con el motivo "error de dibujo" (2/12/2026, edición de las 21: salió un carrusel con las fotos tapadas).
- `data/notas/`: el texto completo de las notas fuente (índice en `data/notas/indice.json`).
- `data/voces/indice.json`: las citas textuales de esas notas, con quién las dijo y su rol. Sirve para comprobar que cada cita de una placa existe, está bien atribuida y no se cortó para decir otra cosa, y para encontrar la voz de las personas afectadas cuando el carrusel no la trae.
- `data/primarias/`: comunicados y documentos oficiales de los temas judiciales (índice en `data/primarias/indice.json`). Si el tema explica un fallo, se lee el documento antes de dar por buena la explicación.
- `data/transcripciones/<id_edicion>/<tema_id>.json`: las transcripciones de los videos de las notas fuente (las deja el workflow `audiovisual.yml`, que termina antes de que empiece la verificación). Si falta el archivo del tema o `videos` está vacío, se sigue sin ellas.
- `CURADURIA.md` y `CRITERIO-SODA.md`: las reglas de la redacción.
- `criterio/comparaciones/lecciones.md`: lo que cambió la redacción en los carruseles ya publicados (las reglas que se repiten y los ejemplos de un caso).

Antes de empezar, hacer `git pull` y comprobar que estén los borradores de la edición (`carruseles/<id>/borrador/`) y la marca de fin del relevamiento audiovisual (`data/transcripciones/<id>/LISTO.json`). Si falta algo, esperar 3 minutos con `sleep 180` y volver a mirar, hasta 45 minutos en total. Si pasados los 45 minutos faltan los borradores, escribir la verificación con todos los carruseles en `"frenar"` y el motivo "no llegaron las placas". Si solo falta la marca audiovisual, seguir sin las transcripciones y anotarlo en el primer motivo o en `fuentes`.

## Qué chequear en cada carrusel

### 1. Los datos
- Cada dato de cada placa (nombres, cargos, cifras, fechas, lugares, organismos, normas) tiene que estar en una nota completa de `data/notas/` **o** confirmarse con una búsqueda web propia en una fuente seria (ver la lista en `CURADURIA.md`) o primaria (Boletín Oficial, INDEC, sitio oficial del organismo). Anotar la fuente de cada dato.
- **Fallos y causas judiciales.** Se lee la fuente primaria (`data/primarias/`, o una búsqueda propia en el poder judicial o el Ministerio Público Fiscal que corresponda) y se compara con lo que dice la placa: qué decidió el tribunal, con qué pena, si la sentencia está firme, qué cambió respecto de antes. Si la placa explica el fallo distinto de como lo escribió el tribunal, se reescribe con las palabras del documento. Si no hay documento oficial legible (los sitios del Centro de Información Judicial y de la Corte Suprema no abren desde GitHub), se exige que al menos dos medios coincidan y se aclara en la placa lo que todavía no está firme.
- **Cifras.** La regla 13 de `control_precision.py` frena cualquier número de las placas que no esté en una nota completa, en un documento primario o en las `fuentes` de esta verificación. Cuando el verificador confirma una cifra por su cuenta, la escribe en `fuentes` con el número igual que en la placa ("https://... (pena de cinco años por encubrimiento agravado)"), así el control la reconoce. Una pena, un monto o una cantidad que ninguna fuente respalda se saca de la placa.
- **Voces.** Cada cita textual de una placa se busca en `data/voces/` o en la nota completa. Tiene que figurar tal cual, con quien la dijo y su cargo bien puestos. En un caso con víctima, se revisa si hay una voz de la familia en `data/voces/indice.json` que la redacción pueda usar y no se incluyó.
- Lo que no se puede confirmar se saca o se frena el carrusel.
- Cifras distintas entre medios: se busca la primaria; si no aparece, se frena.

### 2. Que el carrusel esté completo
Un lector tiene que terminar el carrusel sabiendo qué pasó, quién lo decidió y qué le cambia. Se frena si falta lo básico, por ejemplo:
- una medida sin el organismo que la tomó ni la norma ("las farmacias dejan de recortar el troquel" sin decir quién lo dispuso);
- un "son cinco" o "varios" sin nombrar quiénes;
- un hecho sin el dato que le da peso (la parrilla de la fila sin nombre, cuántos puestos, qué pagaba);
- placas que repiten lo mismo con otras palabras;
- un concepto clave sin explicar (qué es el "token digital").

Si el dato que falta está en las notas o se confirma con una búsqueda propia, se agrega. Si las placas repiten, se reescriben.

### 3. Las fotos (mirando los PNG)
En `data/fotos/<id>.json`, cada tema trae un `"banco"` con todas las fotos utilizables que GitHub bajó de sus notas (`carruseles/fotos/<id>/banco/<tema_id>/`). Mirarlas y cambiar la foto de cualquier placa que tenga uno de estos problemas. Solo si en el banco no hay reemplazo se frena el carrusel. Problemas:
- no tiene foto;
- tiene una foto pixelada, borrosa o con aspecto de captura de video o de miniatura;
- tiene una foto que **no es del hecho ni de la Argentina** cuando el tema es argentino (carteles en otro idioma, uniformes, enchufes o patentes de otro país, fotos de banco de imágenes);
- tiene una foto de otro hecho presentada como si fuera de este (una reunión distinta, una marcha de otro año), y la placa NO lo arregla con una aclaración en el texto: se cambia la foto;
- tiene una foto hecha con IA o un montaje.

### 4. Las reglas de la redacción
- **Portada gancho**, hasta 8 palabras (14 con cifras), sin punto final, que dé ganas de entrar sin contar todo.
- **Segunda opinión sobre la portada.** Cada idea trae `portadas_candidatas` con el puntaje que les puso la curaduría. Leé las 5 mejores sin mirar esos puntajes, ponéles el tuyo con los criterios de "Portadas candidatas con juez" en `CURADURIA.md` y, si otra te da al menos 2 puntos más que la elegida, cambiala con una corrección en la placa 1 (`antes` la portada elegida, `despues` la otra tal cual). Si ninguna sirve, escribí una mejor en la corrección y decilo en los motivos.
- **La fecha** va dentro de la oración, en texto normal, nunca en negrita ni abriendo la placa.
- Nunca "según [medio]"; nunca "una fiscalía", "un juez" o "un funcionario" sin decir cuál; siglas desarrolladas la primera vez; cargos completos.
- Sin "no es X sino Y", sin cierres de resumen.
- Lo que aprendió la redacción con Micaela (sección "Lo que cambió la redacción en Micaela" de `CURADURIA.md`):
  - en un caso judicial, la portada lleva la cara del acusado o condenado con su nombre, nunca un calificativo ("el otro femicida"); el rol jurídico va en la volanta y la víctima va al final, con las palabras de su familia;
  - una placa explica qué cambió y por qué importa;
  - la historia va en pretérito, no en presente histórico;
  - el nombre completo de una institución o de un cargo va entre paréntesis después de la forma corta ("el tribunal (de Juicio y Apelaciones de Gualeguay)");
  - nada de fotos íntimas de la familia que no informen.
- La pregunta del cierre tiene que ser de este tema. "¿Ya lo sabías o te enteraste ahora?" sirve para cualquier noticia, así que se reescribe.
- Nada que nadie pueda publicar tal cual (notas internas, "pendiente", textos cortados, letras tapadas, texto que se sale de la placa).

### 5. Citas de video y fotos de archivo
- **Citas de video.** Si el tema tiene transcripciones, leer las `citas` y el `texto` y buscar la voz que falta en el texto de las notas: la familia, la víctima, el funcionario, la persona involucrada. Una cita de video **se atribuye igual que una escrita**: nombre completo y cargo o parentesco de quien la dijo, en qué ocasión, y el medio con el minuto ("TN, minuto 3:12"). Nunca "según [medio]".
  - Es un reconocimiento automático de voz, por eso trae `"verificar": true`. Chequear por otra vía (la misma frase en el texto de otra nota, o el video en el minuto indicado) antes de dejarla. Si no se puede confirmar la frase textual o quién la dice, no va.
  - Se corrige solo lo que el audio deja claro. Las frases entrecortadas o con palabras que no cierran se descartan, no se arreglan de memoria.
  - Se suma con `correcciones` o `placas_nuevas` (placa `cierre` con `"cita": true` o el `cita` de la cronología) y se anota en los motivos de qué video salió.
- **Fotos de archivo.** En `data/fotos/<id>.json`, las fotos del banco con `"es_archivo": true` (con `"anio"` y epígrafe) son de otro momento: la ficha de 2017, la marcha de hace años. Sirven, en especial en un caso judicial con historia, pero **las placas nunca aclaran las fotos en el texto** ("Las fotos de Frigerio son de archivo", "en la foto de archivo...": J lo pidió el 2/12 y control_arte.py lo frena desde el 3/12). Si una foto de archivo se puede confundir con el hecho nuevo (una votación vieja en una placa sobre la votación de hoy), se cambia la foto; si no se confunde (un retrato del funcionario), va sin aclarar. Una foto de archivo con licencia de Wikimedia Commons se revisa que sea de la persona o del hecho (no un homónimo).

## Qué escribir
`data/verificacion/<id>.json`:

```json
{
  "edicion": "2026-12-03-11",
  "hora": "2026-12-03T11:31:00-03:00",
  "verificador": "Claude Opus, verificación independiente",
  "carruseles": {
    "<tema_id>": {
      "estado": "ok",
      "motivos": [],
      "correcciones": [{"placa": 2, "antes": "texto exacto", "despues": "texto nuevo"}],
      "placas_nuevas": ["...", "..."],
      "fotos": {"1": "carruseles/fotos/2026-12-03-11/banco/<tema_id>/3.jpg"},
      "copy": "Texto del posteo listo para pegar",
      "fuentes": ["https://... (dato que confirma)"],
      "respaldo": {"2": [{"fuente": "https://...", "cita": "la frase textual de la fuente que sostiene la placa 2"}]},
      "dudas": [{"placa": 3, "dato": "lo que no cerró", "resuelta": true, "como": "se cambió por lo que dice la versión taquigráfica"}]
    },
    "<otro_tema_id>": {
      "estado": "frenar",
      "motivos": ["La foto de portada es de una farmacia de Siria (escritura árabe en el guardapolvo)", "No dice qué organismo eliminó el troquel"]
    }
  }
}
```

- `"ok"` si, con las correcciones aplicadas, pasa los 4 chequeos.
- `correcciones`: cambios chicos de texto; `antes` es el texto exacto de `idea_carrusel.placas` o de las slides.
- `placas_nuevas`: la lista completa de las placas, cuando conviene reescribirlas (reemplaza `idea_carrusel.placas`). Cada una puede ser un texto o una placa con diseño (`cronologia`, `preguntas`, `cierre` con cita), en el formato de `CURADURIA.md`. Así se puede reordenar la narrativa, por ejemplo para pasar un caso judicial al arco de Micaela.
- `fotos`: `{"<número de slide, desde 1>": "carruseles/fotos/<id>/banco/<tema_id>/<archivo>"}` para cambiar fotos. Para la ficha de un hito de la cronología se usa `"<placa>.<hito>"` (por ejemplo, `"2.3"` es la ficha del tercer hito de la placa 2). Una foto puede repetirse como ficha y en la portada, como la ficha del condenado. Si la foto nueva de una placa de texto no da para ir a sangre, el motor la pone sola en franja.
- `copy`: el texto del posteo, listo para pegar en Instagram, siempre revisado y mejorado.
- `"frenar"` solo si no tiene arreglo; los motivos van cortos y concretos.
- Todos los carruseles de la edición tienen que figurar. Después de aplicar los cambios, el workflow vuelve a correr los controles en código; si algo no pasa, ese carrusel no sale y entra el siguiente.

Después: `git add data/verificacion/<id>.json`, commit "Verificación de la edición <id>" y push (con `git pull --rebase` antes si hace falta). El push dispara el aviso, que manda solo los carruseles en `"ok"`.

No se toca nada más del repo: ni la edición, ni el arte, ni las reglas.


## Sin insultos (3/12/2026)
- Los escándalos y errores de los funcionarios se cuentan con dureza, con hechos y fuentes, sin suavizar.
- **Jamás se insulta** a nadie, y en especial a ningún funcionario nacional, ni en placas, ni en la portada, ni en el copy. Tampoco se califica de "corrupto", "chorro" o "delincuente" a alguien sin condena: se cuenta la causa. Las citas textuales de otros entre comillas son información y pueden ir. Lo frena en código `scripts/insultos.py` (regla 14 de control_precision y control_arte).
- El verificador corrige el agravio reescribiendo con el hecho que lo sostiene, no lo frena.

## Fotos repetidas (3/12/2026)
- En todo el carrusel se repite como mucho UNA foto. La misma toma bajada de dos medios, en otro tamaño o con otro recorte, cuenta como la misma (control_arte.py la reconoce con `huella_foto.py`). Ficha Limpia salió con dos escenas en cinco placas y no puede volver a pasar.
- Si el banco no alcanza, buscar más fotos (otras notas del tema, Casa Rosada, Congreso, Legislaturas, Wikimedia) antes de repetir; si igual no alcanza, se frena con ese motivo.

## Fotos en temas de pobreza (29/12/2026)
- Como mucho una foto de una villa por carrusel. Si el banco trae más, cambiarlas por escuelas, edificios de barrio, comercios o plazas, y si no hay, pedirlas a Wikimedia. Ver "Pobreza no es sinónimo de villa" en `CURADURIA.md`.

## Fotos marcadas "POSIBLE FOTO DE BANCO DE IMÁGENES" (3/12/2026)
- arte_auto.py junta notas de muchos medios (Bing Noticias) y un clasificador (clasificar_fotos.py) marca las fotos que parecen de banco de imágenes, renders o ilustraciones. Las casi seguras ya no entran; las dudosas llegan con esa marca en "que_muestra".
- Mirá cada foto marcada. Si no muestra el hecho, la persona o el lugar de la noticia (un negocio genérico, una jeringa, unas llaves, una persona posando), cambiala por otra del banco. Si no queda ninguna real para esa placa, frená el carrusel con ese motivo.
- Tampoco van capturas de tuits o documentos, montajes ni fotos de otra noticia (el control frena las capturas; los montajes y las fotos ajenas los ves vos).

## Portada sin cara, atril y mismo plano (14/12/2026, estudio de Corta)
- arte_auto.py elige para la portada una foto con cara y sin el funcionario en el atril. Si el banco no tiene, la foto llega con "PORTADA SIN CARA" o "PORTADA CON EL FUNCIONARIO EN EL ATRIL" en "que_muestra". Buscá en el banco una con la cara de la persona afectada o de quien protagoniza el hecho y cambiala; si no hay, dejala.
- Más de la mitad de las placas con el mismo plano (el mismo acto en otro segundo, la misma persona en el atril) lo frena control_arte.py. Si podés, cambiá fotos del banco por otras escenas (la gente afectada, el lugar, el documento) antes de que se frene.
- Las reglas 20 a 22 de control_precision.py frenan las placas de más de 40 palabras (con el título; oraciones de hasta 15, regla 17; pedido de J del 17/12/2026: textos como Corta, el detalle va al copy), el carrusel sobre el Gobierno con otra voz y sin la del Gobierno, y el dato mensual del INDEC sin contraste. Si lo corregís vos, sumá la voz oficial con nombre, cargo y el dato que la contradice, nunca como flor.

## Alcance (29/12/2026)
Se revisa **al final**, cuando los datos, las fotos y las reglas ya están bien. Los criterios están en "Alcance" de `CURADURIA.md`.
- Mirá la placa 1 como alguien que no conoce a Soda ni el tema. Si en dos segundos no se entiende de qué se trata, corregí la portada o cambiá la foto.
- Mirá las placas seguidas. Si una no suma un dato nuevo, reescribila o sacala, sin bajar de las que piden las reglas.
- El copy arranca con lo más fuerte y no pide "etiquetá", "guardá" ni "comentá SÍ".
- Leé `alcance.se_lo_mando_a`. Si el carrusel no le habla a esa persona, ajustá la placa de la consecuencia o la pregunta del cierre.
- **Nunca se frena un carrusel solo por alcance**, ni por falta del campo `alcance`, y ninguna corrección de alcance puede decir más de lo que sostiene el `respaldo`.

## Devolución de la redacción del 3/12/2026
Además de los datos, el verificador corrige estilo con lo que marcó la redacción (sección "Lo que marcó la redacción el 3/12/2026" de `CURADURIA.md`): placa 2 corta, palabras simples sin jerga judicial, casos con historia explicados desde el origen, portada y foto con gancho, "lo niega" cuando un funcionario descarta un dato, contexto que no deje parado al Gobierno por omisión, y frenar un tema que Soda ya mandó. Esto último lo hace también el código (`scripts/repetidos.py`, últimos 7 días): no hace falta repetirlo en los motivos.

## Respaldo frase por frase y dudas (8/12/2026)
Viene del error de senadores ("sin registro", "nadie lo puede probar") y del manual de periodismo de investigación de la UNESCO: cada dato se chequea preguntando "¿cómo sabés esto?".
- **`respaldo`.** Para cada placa de texto (la placa 1 es la portada; la pregunta del cierre no hace falta) va al menos una fuente con la frase textual que la sostiene, copiada tal cual. Sin respaldo, la placa no sale (regla 16 de `control_precision.py`).
- **`dudas`.** Todo lo que te deje con dudas (lo que antes era un "amarillo") se anota acá. Se resuelve corrigiendo la placa, confirmando con la fuente textual o sacando el dato, y recién ahí va `"resuelta": true`. **Una duda sin resolver frena el carrusel.** No se publica un amarillo.
- **Frases absolutas o de inexistencia** ("sin registro", "nadie puede probar", "nunca", "el único"): o una fuente lo dice con esas palabras (y va en el respaldo) o se reescribe. La regla 15 lo frena.
- **Si un dato contradice el ángulo del carrusel, se cambia el ángulo.** Jamás se fuerza ni se tapa un dato para que cierre.
- El respaldo es para chequear. Las correcciones a las placas siguen el estilo de Soda, simples y directas.

## Pedidos del sitio (29/12/2026)
La redacción puede pedir el carrusel de cualquier idea con el botón "Crear carrusel" del sitio. El pedido es una edición especial de un solo carrusel, `data/pedidos/<id>.json`, con id `<edición>-p<número>` (por ejemplo `2026-12-29-11-p89`). Se verifica igual que los demás, con tres diferencias.
- Se lee `data/pedidos/<id>.json` en lugar de `data/edicion.json`. El arte está en `data/fotos/<id>.json`, el borrador en `carruseles/<id>/borrador/` y las transcripciones, si hay, en la edición de origen (`pedido.edicion`). No se espera la marca `LISTO.json`.
- **La redacción ya eligió este tema, así que hay que hacer todo lo posible para que salga.** Si faltan fotos o las del banco no sirven, el verificador suma al tema del pedido el campo `"wikimedia"`, una lista de 4 a 8 consultas para Wikimedia Commons (lugares, edificios, instituciones o personas que se nombran en las placas, con palabras que aparezcan en el título de la foto) o archivos puntuales (`"File:Nombre exacto.jpg"`). Sube solo ese cambio con el mensaje "Pedido <id>: más fotos", GitHub baja las fotos y dibuja un borrador nuevo, y se vuelve a mirar. Se puede hacer hasta 3 veces.
- Las fotos tienen que ser reales y del lugar o de las personas del tema. Nunca se identifica como pobre, víctima o acusada a una persona reconocible que no lo es, ni se muestran chicos reconocibles en un tema de pobreza o delito.

- **Tomar el pedido antes de empezar.** Puede haber otro verificador trabajando al mismo tiempo. Se crea `data/pedidos/<id>.tomado` con la hora y se sube. Si ya existe y tiene menos de 2 horas, ese pedido lo está haciendo otro y no se toca; si no queda ninguno libre, se termina.

La verificación va en `data/verificacion/<id>.json`, con el formato de siempre, y dispara el aviso. Si después de los tres intentos no hay arreglo, va "frenar" con el motivo escrito para que la redacción entienda qué falta.
