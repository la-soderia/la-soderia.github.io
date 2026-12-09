# Cómo se arma cada edición del Motor Soda

Hay 2 ediciones por día, a las **11 h** y a las **15 h** (hora argentina). El objetivo es dejarle a la redacción los temas del día **chequeados** para armar los carruseles de Soda.
Soda es un medio hecho por y para jóvenes. **No defiende a ningún sector**: informa con datos y con fuentes.

## Material disponible
- `data/crudo.json`: notas de RSS de portales y de Google Noticias, de los últimos 7 días.
- `data/candidatos.json`: la salida de `scripts/prefiltro.py`, que se corre primero. Tiene las notas de las últimas 24 h, sin ruido y agrupadas, con un **pre-semáforo** automático. El agrupado es grueso: **fusionar a mano** los grupos que hablan de lo mismo. Por ejemplo, el dólar o un mismo informe pueden venir en 5 grupos.
- `data/fuentes.json`: qué medios son de la lista seria (`lista_seria: true`) y cuáles son prioritarios (`prioritaria: true`, hoy Ecofeminita).
- `data/x.json` (más adelante): posteos de X leídos sin login. Son **alertas, nunca fuentes**.
- `data/edicion.json`: la edición anterior, para dar continuidad y no repetir.
- `data/transcripciones/<id_edicion>/<tema_id>.json`: las transcripciones de los videos de las notas fuente de cada tema (ver "Citas de video", más abajo). Al escribir la edición todavía no están; las usa el verificador.

## Temas que entran
Política, economía, juventud y educación, sociedad y cultura. Deporte o espectáculos solo si se volvieron tema social o político.
**Breaking** solo si es muy relevante: una medida de gobierno, un hecho grave o algo que cambie la agenda del día.
**El foco de Soda son las cuestiones sociales y políticas. No se cubren el dólar, las cotizaciones, el riesgo país, los bonos ni los mercados**, ni como tema ni como clave ni como idea de carrusel; la economía entra cuando explica un tema social o político (salarios, consumo, empleo, presupuesto educativo), y los temas de universidad, juventud, derechos y sociedad nunca se pueden caer de una edición si siguen vigentes. Prioridad para Soda: lo que **le pega a los pibes y pibas**. Por ejemplo universidad, empleo joven, alquileres, apuestas online, salud mental, bolsillo y derechos.

## Fuentes prioritarias (Ecofeminita)
Los informes y papers de Ecofeminita son **super importantes** para Soda. El prefiltro los busca en las últimas 72 h, los marca con `prioritaria: true` y los pone primeros en `candidatos.json`, junto con las notas de otros medios que la nombran.
- Todo informe, paper o dato nuevo de Ecofeminita **entra en la edición** si no salió en una edición anterior (revisar `data/edicion.json` y `data/ediciones/`), y se evalúa como posible `idea_carrusel`.
- Se lee el informe completo para sacar los datos duros y se pone como `primaria`. Se cita como "según el informe de Ecofeminita" con el nombre del informe.
- Las notas de opinión o de cultura de su sitio (reseñas de series, por ejemplo) no tienen esta prioridad y se evalúan como cualquier otra nota.

## Elecciones de España (cerrado)
La cobertura especial de las elecciones generales de España terminó el 30/11/2026 por pedido de la redacción. No se corre `scripts/espana.py` ni se arma `data/espana/edicion.json`. La página `espana.html` queda congelada como archivo, sin botón.

## Semáforo de chequeo (obligatorio en cada tema)
- 🟢 **Confirmado**:
  - 2 o más fuentes de la lista seria **de redacciones distintas y que no se citan entre sí**. Mejor si son de líneas editoriales distintas (por ejemplo, La Nación + Página/12).
  - O una **fuente primaria**: documento oficial, dato del INDEC o BCRA, Boletín Oficial, paper de Fundar, Argentinos por la Educación o Ecofeminita, o la declaración textual de la persona involucrada.
- 🟡 **Parcial**: una sola fuente seria, o varias que **repiten el mismo cable** o la misma fuente. Va en la sección "Para chequear", con la fuente aclarada.
- 🟠 **Sin confirmar**: solo X o solo medios fuera de la lista. **No va en la edición**: queda en `seguimiento`.
- 🔴 **Falso**: una fuente primaria o 2 serias lo desmienten. En el sitio se muestra como "Falso". Si se viralizó, se propone como posible carrusel de "esto es falso".

### Reglas del chequeo
1. El pre-semáforo del script es **solo una pista**. Siempre se revisa que las fuentes sean independientes de verdad: 10 portales que levantan el mismo cable cuentan como 1.
2. **Cifras:** si los medios dan números distintos (por ejemplo 20.000 o 30.000, o 1.100 o 1.139 puntos), **se marca la discrepancia** en `alertas` y se busca el dato primario. Nunca se elige un número "a ojo".
3. **Nunca "según [medio]".** Los hechos chequeados se afirman directamente; la fuente queda en la lista de `fuentes`. "Según" solo se usa con un informe, un paper o un documento ("según el informe de la Jefatura de Gabinete", "según el paper de Fundar"). Las interpretaciones u opiniones de un medio no se incluyen. Los hechos van sin adjetivos.
4. Para cada dato duro se indica la fuente primaria si existe (`primaria: {nombre, url}`).
5. No se inventan datos, citas ni contexto. Si algo no está en las notas, no va.

## Pasos
1. Correr `python3 scripts/prefiltro.py 24`.
2. Leer `data/candidatos.json`, fusionar los grupos parecidos y descartar el ruido que se haya colado: homónimos, servicios (fechas de cobro de ANSES, cotizaciones repetidas), exterior sin impacto local, farándula.
3. Elegir **entre 6 y 10 temas**, ordenados por relevancia para el público de Soda.
4. Para cada tema escribir:
   - `titulo`: propio, claro, sin clickbait.
   - `resumen`: 2 o 3 oraciones con palabras propias, con un registro periodístico, coloquial pero serio, sin vulgaridades.
   - `por_que_importa`: 1 oración que explique por qué le importa a un pibe o una piba.
   - `semaforo`: 🟢, 🟡 o 🔴.
   - `fuentes`: 2 o 3 notas principales, de líneas distintas si se puede, con medio y url. El resto va en `otras`.
   - `primaria`: si existe.
   - `alertas`: discrepancias, datos a verificar o el "ojo con".
   - `idea_carrusel`: para los **5** temas con más potencial, **ordenados por prioridad** (siempre 5: el control frena la edición si hay menos). Al editor le llegan los 3 primeros que pasen la verificación y el control de fotos; los otros 2 son de reserva y no se mencionan en el aviso. **A las 15 los carruseles son de temas distintos de los de las 11**, porque la redacción quiere 6 carruseles distintos por día. El tema de las 11 puede seguir en la edición, pero sin `idea_carrusel`. El control lo frena si se repite, un objeto `{formato, enfoque, portada, placas[], copy, audiovisual[], a_chequear[]}` según `CRITERIO-SODA.md` (formato narrativo, como el carrusel del tren San Martín, o satírico de lista, como "Crímenes graves en la Argentina libertaria"). Sin gráficos; los carruseles llevan archivos audiovisuales o fotografías. **El carrusel lo redacta la redacción de Soda.** Esas 3 ideas se convierten solas en placas PNG y le llegan por mail a la redacción, así que la portada y cada placa tienen que ser cortas (portada hasta 8 palabras, placa hasta ~35).
   - **Fotos de los 5 carruseles (obligatorio, las busca Claude como en los carruseles hechos a mano).** Para cada idea, buscar fotos reales en alta (lado corto de 1300 px o más) en las notas de las fuentes y en los originales de los medios (en Arc, `cloudfront-us-east-1.images.arcpublishing.com/<medio>/<ID>.jpg`), en las fotos oficiales de Casa Rosada y del Congreso y en Wikimedia Commons. Chequear que cada foto sea del hecho y de la fecha, y si es de archivo decirlo. Se descartan los montajes, las capturas de video borrosas y las fotos de otro hecho. Bajarlas a `carruseles/fotos/<id-edicion>/` y anotarlas en `data/fotos/<id-edicion>.json`. **Desde el 2/12/2026 todos los carruseles del motor salen en el estilo de Soda "vertigo"** (pedido de J; el diseño está en la regla "Estilo nuevo de las placas", más abajo). El formato es `{tema_id: {"estilo": "vertigo", "etiqueta": "contexto corto", "fondo": "negro" solo en crímenes y femicidios, "fotos": [{archivo, medio, fecha, que_muestra, nota_url, foco:[x,y], color}], "slides": [...]}}`. Las `slides` son 5 (portada, 3 interiores y cierre) y cada una lleva `{layout, foto (índice en fotos), titulo, texto}`. Los layouts son `portada`, `texto`, `cifra`, `cronologia`, `titular` y `cierre`. El título de la portada es el mismo que `idea_carrusel.portada`, y los textos de las placas son los de `idea_carrusel.placas`, cortos. El workflow arma con esto las placas PNG y un paquete para Illustrator por carrusel, que llegan en el aviso. Si la curaduría no puede bajar fotos (desde su entorno no se abren los sitios de los medios), deja el arte sin escribir y **GitHub lo arma solo** con `scripts/arte_auto.py`: recorre todas las notas fuente del tema y baja todas las fotos utilizables (que no se agranden en su recuadro y sin forma de frame de video; se aceptan jpg, png y webp) a un banco en `carruseles/fotos/<id-edicion>/banco/<tema>/` (anotado en `data/fotos/<id>.json` bajo `banco`), usa cada foto una sola vez y arma las 5 placas con `portada` y `placas`. El banco se arma con las fuentes del tema, con otras notas del mismo tema de medios de la lista seria (mismo grupo del prefiltro o coincidencia fuerte de palabras del título), con los originales de Arc, con las noticias oficiales de Casa Rosada y argentina.gob.ar si el tema es del Gobierno nacional y con Wikimedia Commons (retratos, edificios y lugares con nombre propio, marcadas `es_archivo: true` con su descripción y licencia, para que el verificador decida si sirven). Si no alcanzan las fotos, una foto puede repetirse una sola vez con otro encuadre. El verificador puede cambiar una foto eligiendo otra del banco. Por eso **las placas no pueden tener notas internas** ("Pendiente", "cuando se confirme"), lo que no está confirmado no va, y la regla 10 lo frena.
     - **Todas las placas con foto real en alta; si no hay fotos suficientes, el carrusel no va.** La regla real es que **ninguna foto se agranda en su lugar de la placa** (diseño del 2/12/2026: todas las fotos van a sangre, 1080x1350, en blanco y negro con trama y velo oscuro; escala máxima 1,1 donde la foto se ve limpia, en portada, titular, cifra y cierre de pregunta, y 1,5 donde va de fondo bajo el texto, en texto, preguntas, cronología y cierre con cita; las fichas de la cronología miden 340x300 y aceptan 1,5; la portada puede llevar la foto arriba con `foto_alto` y la placa de texto, si la foto no da para ir a sangre, la lleva en una franja de 1080x620 abajo con `foto_franja`). Lo hace cumplir `scripts/control_arte.py`: frena el carrusel si alguna placa no tiene foto, si alguna foto se agrandaría más que eso ("la foto de la placa 2 se agrandaría 1,3 veces"), si tiene forma de frame de video o miniatura (más ancha que 1.9:1) o pesa sospechosamente poco, o si una foto se repite. Nunca se rellena con placas sin foto; con una idea frenada entra la siguiente de la lista de 5. Por eso conviene que las 5 ideas sean de temas con buenas fotos en sus notas.
     - **Fotos en todas las placas que las piden.** Todas las placas llevan foto de fondo; la `cronologia` suma fichas con la foto de cada protagonista. Desde el 2/12/2026 todas las fotos van en blanco y negro con trama de semitono (`"color": true` en la placa la deja en color, solo si la redacción lo pide). Nada de capturas de video.
     - **Sin chiches de la plantilla vieja** (sellos, flechas rojas e íconos). El estilo nuevo es minimalista. La fecha tampoco va como elemento gráfico (ver la regla única de fechas, más abajo).
5. `claves`: 4 o 5 puntos de "Lo que tenés que saber", cada uno con sus fuentes.
6. `para_chequear`: los temas 🟡, con lo que falta para confirmarlos.
7. `seguimiento`: los 🟠, con lo que se dice y dónde.
8. **Continuidad**: un tema queda vigente 24 h desde que se sumó o se actualizó. Si sigue, se repite con el mismo `id` y la info al día. Si resultó falso, se pasa a 🔴 Falso.
9. Antes de guardar, revisar: ¿cada tema tiene semáforo y fuentes? ¿Hay alguna cifra sin fuente? ¿Se marcaron las discrepancias?
10. **Control de precisión (obligatorio, es la ley).** Después de guardar `data/edicion.json`, correr `python3 scripts/control_precision.py`. Si dice FRENADO, corregir cada falla que lista (decir cuál juez, fiscalía o informe; desarrollar la sigla la primera vez; sacar "según [medio]", los dos puntos y el "no es X, sino Y") y volver a correrlo. **No se publica hasta que diga OK.** Si una falla es una excepción legítima, no se fuerza: se anota en `alertas` y se avisa a la redacción, que decide si la suma a `data/control_excepciones.json`.

## Notas completas (obligatorio antes de escribir un carrusel)
El rastrillo de cada hora corre `scripts/notas.py`, que baja el texto completo de los candidatos mejor rankeados y lo guarda en `data/notas/<hash-url>.json` (título, bajada, autor, fecha, `texto` y `fotos` con epígrafe y tamaño). `data/notas/indice.json` mapea cada url a su archivo; las notas se borran a los 3 días.
- **Antes de escribir un carrusel, leer las notas completas de sus fuentes en `data/notas/`** (buscar cada url en el índice), sus voces en `data/voces/` y, si es un tema judicial, su fuente primaria en `data/primarias/`, y usar los datos concretos: nombres completos y cargos, cifras, organismo y número de resolución o decreto, quiénes son "los cinco", montos, fechas.
- **Prohibido escribir un carrusel solo con títulos.** Si la nota completa de las fuentes no está en `data/notas/`, ese tema no va como carrusel (puede seguir en la edición como tema).
- **Fotos y orden de las 5 ideas.** Cada nota trae `foto_mayor` (la foto más grande, con su tamaño y dos marcas: `portada_a_sangre` si cubre una portada de 1080x1350 sin agrandarse más de 1,1 veces, y `portada_con_foto_arriba` si sirve con la foto en la parte de arriba). Preferir, y poner más arriba en el orden de las 5, los temas cuyas notas tengan una foto grande para la portada (al menos 1080x1350 útil, o una horizontal que recortada dé cobertura sin agrandar). Un tema sin ninguna foto así queda abajo de la lista.

## Voces y fuentes primarias (obligatorio, desde el 2/12/2026)
En el carrusel de Micaela García el motor no encontró la cita de la abuela, explicó mal el fallo porque no leyó el comunicado de la Justicia y puso una pena que nadie había chequeado. Para que no se repita, el rastrillo corre dos pasos más después de `scripts/notas.py`.
- **`data/voces/`**. `scripts/voces.py` lee las notas completas y saca las citas textuales de seis palabras o más (entre “ ”, « » o " ") con quién las dijo y su rol ("la abuela de", "el abogado de", "el fiscal"). `data/voces/indice.json` junta todas, con la nota de origen, el medio y la oración de contexto. Las que tienen `"atribuida": false` no mostraron un autor claro; se lee el contexto antes de usarlas. Antes de escribir un carrusel sobre una persona o un caso, **buscar en el índice las voces de las personas afectadas** (la víctima, su familia, el acusado, su defensa, el organismo que decidió) y elegir la cita que mejor cuenta el hecho. La cita se copia textual y se verifica contra la nota.
- **`data/primarias/`**. `scripts/primarias.py` busca el documento o comunicado oficial de los temas judiciales (fallos, condenas, imputaciones) en los sitios del Ministerio Público Fiscal (fiscales.gob.ar, mpf.gob.ar), en poderes judiciales provinciales (hoy jusentrerios.gov.ar) y en el Boletín Oficial cuando una nota enlaza el aviso. Cada documento queda en `data/primarias/<hash>.json` con organismo, título, texto y la nota de la que salió; `indice.json` los lista. **Antes de explicar un fallo, leer su fuente primaria** (qué decidió el tribunal, por qué, con qué pena, si está firme) y no repetir lo que dicen los medios sin contrastarlo. Cuando hay documento oficial, va como `primaria` del tema. Los sitios del Centro de Información Judicial (cij.gov.ar) y de la Corte Suprema (csjn.gov.ar) no se pueden leer desde GitHub por un problema de certificados; si el fallo está ahí, se busca el comunicado equivalente en el poder judicial provincial o se avisa en `alertas` que no se pudo leer la fuente primaria.
- **Cifras con fuente (regla 13 de `control_precision.py`).** Cada número de las placas (penas, montos, porcentajes, cantidades de personas, normas) tiene que estar en el texto de una nota completa de las fuentes del tema, en `data/primarias` o en las `fuentes` de la verificación. El control entiende cifras en letras ("cinco años"), con formato ("50.750", "50,7 %", "US$50.750 millones") y compara la unidad, así que un "cinco años" solo pasa si alguna fuente habla de cinco años. Si frena, se agrega la nota donde está el dato o se saca la cifra; nunca se fuerza. Lo que se confirmó con una búsqueda propia se anota en las `fuentes` de la verificación con el número escrito igual que en la placa. Si la redacción acepta la cifra, la suma a `cifras` o `cifras_temas` de `data/control_excepciones.json`.

## Verificación independiente de los carruseles
Un agente distinto del que redactó escribe `data/verificacion/<id-edicion>.json` con `{"edicion", "hora", "carruseles": {tema_id: {"estado": "ok"|"frenar", "motivos": [], "correcciones": [{"placa", "antes", "despues"}], "fotos": {"<n° de placa>": "ruta/del/banco.jpg"}, "placas_nuevas": [..], "copy": ".."}}}`. Recién con ese archivo sale el aviso: `scripts/verificacion.py` aplica las correcciones, vuelve a correr `control_arte.py` y `control_precision.py`, y el aviso manda los 3 primeros carruseles "ok" que pasan todo, con placas, copy y paquete de Illustrator. Sin verificación a las 11:45 y las 15:45 el aviso dice "No salió nada: falta la verificación independiente".

## Ideas de carrusel, al grano (pedido de la redacción, 1/12/2026)
- **Portada gancho (pedido de la redacción, 2/12/2026, modelo Vértigo).** La portada da ganas de entrar sin explicar. Dice el hecho en su forma más sorprendente y seca, en 2 a 8 palabras, y nada más: "MENEM REELECTO", "BARROS SCHELOTTO, AFUERA", "EL LIBRO DE MILEI VENDIÓ SOLO 4 EJEMPLARES", "FALTAN PRESERVATIVOS Y TESTS DE VIH". La ironía cabe en una palabra ("solo"). Arriba, una etiqueta corta de contexto ("CÁMARA DE DIPUTADOS", "DÍA DE LUCHA CONTRA EL SIDA", "EN MERCADO LIBRE"). Otra forma es la cifra gigante con una línea chica abajo ("100.000 / personas se postularon al Cuerpo de Inteligencia de la Nación"). El quién, el cómo, la fecha y el porqué van en la placa 2, que arranca con el sujeto y el hecho en negrita. Mal: "Milei no descartó vetar los fondos de las universidades", que es una bajada entera. También sirven los modelos propios "Top corridas libertarias" y "Delitos graves de la juventud argentina (y cómo lidiar con ellos)". Lo frena la regla 7 de control_precision.py (8 palabras, 14 si lleva cifras). **Las portadas van sin punto final**, tampoco en cada golpe de la portada en dos golpes (regla 8, que revisa también la portada de data/fotos/<id>.json).
- **Estilo nuevo de las placas (2/12/2026): "vertigo".** La estructura de los posteos de Vértigo con el manual de marca de Soda. En `data/fotos/<id>.json` va `"estilo": "vertigo"`, `"etiqueta"` (contexto corto, como "Día de lucha contra el sida") y `"slides"` con cuatro diseños. `portada` lleva la foto a sangre con degradé, logo blanco, la etiqueta en una pastilla y el título seco en mayúsculas, con el remate entre *asteriscos* en celeste pálido y sin punto. `texto` va sobre fondo celeste Soda pleno, con el título en celeste pálido (renglones separados con `|`), el texto en blanco con el sujeto y el hecho en *negrita*, la foto abajo y el logo blanco al pie. **La fecha nunca es un elemento gráfico ni abre la placa ni va en negrita** (pedido de J, para no parecerse a Vértigo); va dentro de la oración, en texto normal. `cifra` es un número gigante sobre la foto fundida en celeste, con una línea abajo. `cierre` lleva la foto con velo, la pregunta en una caja celeste pálido y el logo blanco. Los colores son celeste 0A7DC8, celeste pálido BCE3F9, hueso F3F0EA y tinta 141414, sin amarillo ni rojo, y el logo siempre blanco o negro. Ejemplo en `criterio/2026-12-estilo-vertigo/`. **Diseño nuevo desde el 2/12/2026, aprendido del carrusel de Micaela García tal como lo publicó la redacción** (ver "Lo que cambió la redacción en Micaela", más abajo). Reemplaza al fondo celeste o negro liso: todas las placas llevan la foto a sangre en blanco y negro, con trama de semitono y velo oscuro, y el texto encima. En crímenes y femicidios `"fondo": "negro"` oscurece más el velo. Más opciones: en `portada`, `"foto_alto": 820` deja la foto arriba y el título sobre el fondo, para que no tape nada importante de la foto, y `"logo": "negro"` va cuando la foto es clara arriba. En `texto`, `"foto_arriba": true` sirve para los textos largos. También están los diseños `cronologia` (fecha, texto y ficha con foto) y `titular`, y en `cierre`, `"cita": true` pone una frase textual sobre la foto. Los textos van cortos, de dos párrafos breves con el sujeto y el hecho en negrita, y sin paréntesis largos. Antes de entregar se corre `scripts/vista_previa.py "<paquete>"`, que dibuja las placas con los mismos datos del .jsx. Lo arma `scripts/exportar_illustrator.py <edición> <tema> <carpeta> [--arte archivo]`.
- **La noticia del día va en la placa 2 (o en la portada si es de estadística), nunca después.** El contexto que la audiencia ya conoce (qué fue $LIBRA, quién es el acusado) va después y en una línea, o no va.
- **Fechas, una sola regla (regla 11 de `control_precision.py`).** El hecho principal lleva su fecha, pero la fecha va **dentro de la oración, en texto normal, nunca en negrita y nunca abriendo la placa**. Va primero el sujeto y el hecho en negrita, y después la fecha. Bien: "*Maximiliano Pullaro confirmó el calendario electoral de Santa Fe*, el martes 1 de diciembre." Mal: "*El martes 1 de diciembre*, Pullaro confirmó…", "Desde el 1 de enero, las farmacias…", "Hoy…", "Ayer…". El control frena una placa que empieza con una fecha o que tiene una fecha entre asteriscos.
- El orden es la noticia, el dato o documento que la prueba, la consecuencia para los pibes y las pibas, y el cierre con una pregunta.
- "Pero, pero, pero… ¿Y nosotros qué?" se usa **solo cada tanto**, como mucho en uno de los 6 carruseles del día. Hay que variar con otros recursos de Soda, como la cifra gigante, la cita textual en grande, la ironía de lista ("Delitos graves…"), el "Mientras tanto…" o el "¿Y ahora?".

## Ideas de carrusel (lecciones de la redacción, 30/11/2026)
Salen del carrusel "España giró a la derecha", publicado el 30/11 (referencia 4 de `CRITERIO-SODA.md`).
- **Eje y arista.** El eje es el hecho (quién ganó, qué se decidió, qué pasó). La arista argentina se suma solo si está chequeada y toca a la audiencia de Soda; no se arma el carrusel para un nicho (por ejemplo "quienes tienen ciudadanía europea").
- **No adelantarse.** Una promesa se cuenta como promesa ("el PP promete derogarla") y lo que no se sabe se dice así ("todavía no se sabe"). No se afirman consecuencias que nadie confirmó.
- **La portada cumple.** Si la portada hace una pregunta, alguna placa la responde.
- **Temas internacionales (pedido de la redacción, 1/12/2026).** Cuando el carrusel trata un hecho de otro país (elecciones, guerras, cumbres, crisis), **la primera placa ya es la estadística**, sin portada aparte. Lleva los números duros con cifras grandes (quién ganó y quién perdió, con bancas, votos o porcentajes, con la fuente oficial o el escrutinio y su fecha) y un gancho periodístico que los lea en una frase, por ejemplo "PP 132 · PSOE 116 · Vox 52. *La derecha se quedó con España.*". Después viene el desarrollo, el ángulo argentino y el cierre. En la `idea_carrusel`, el campo `portada` lleva esa placa de estadística con su gancho. El carrusel de España del 30/11 rindió menos de lo esperado porque contó el resultado con palabras y no con números.
- **Arco.** La portada gancho, el hecho en la placa 2 (sujeto y hecho en negrita y la fecha dentro de la oración, en texto normal), una placa de cifra, de cita textual o de cronología según el tema, el ángulo argentino o la consecuencia, y un cierre que pregunta a la audiencia. "Pero, pero, pero… ¿Y nosotros qué?" va solo cada tanto. Las ideas van en **5 placas** (portada, 3 interiores y cierre).
- **Datos de las placas.** Cada dato va 🟢. Lo que está en un solo medio, o solo en un título, no entra en las placas. Si hay un documento primario (un programa electoral, el BOE, el Boletín Oficial, un informe), se lee el documento y se cita textual, y el tipo de norma o la mayoría que hace falta se confirma ahí. Si una cifra cambia según la fuente o mide otra cosa (por ejemplo turnos contra solicitudes), se redondea ("cientos de miles") y la discrepancia va a `alertas`.
- **"Por qué importa" y claves.** Valen las mismas reglas. No se afirma algo de memoria, por ejemplo cuál es la comunidad extranjera más grande; se usa el dato oficial (Censo, INDEC) o se saca.
- **Audiovisual.** Se proponen fotos que muestren el hecho, con medio y fecha. Si el tema es un trámite, la foto tiene que mostrar el trámite (el cartel del organismo, el documento, los papeles en la mano). Se proponen también chiches (íconos, stickers con borde blanco, sellos y flechas a mano), porque sin ellos el diseño queda sobrio.

## Lecciones de las comparaciones (leer antes de escribir)
Cada carrusel que la redacción publica se compara con lo que armó el motor (`scripts/comparacion.py`). Las lecciones quedan en `criterio/comparaciones/lecciones.md`: las que se repitieron en 2 carruseles o más son reglas; las demás son ejemplos de un caso, que orientan pero no se copian donde no corresponden. Leerlo entero antes de redactar las ideas.

## Lo que cambió la redacción en Micaela (2/12/2026)
La redacción reescribió el carrusel de Micaela García antes de publicarlo. Lo publicado es la referencia (placas en `criterio/comparaciones/2026-12-02-micaela-garcia-pavon/publicado/`). Desde el 2/12/2026 vale para todos los carruseles, y sobre todo para los casos judiciales.

**Ética**
- **La portada de un caso judicial lleva la cara del acusado o condenado** (su ficha o una foto del juicio), nunca la sonrisa de la víctima. La víctima aparece al final, con las palabras de su familia.
- **Se nombra, no se califica.** La portada dice "Perpetua para *Néstor Pavón*", no "Perpetua para el otro femicida". El rol jurídico va en la volanta ("Condenaron al coautor del femicidio de Micaela García"). Si la sentencia no está firme, se dice. Lo controla la regla 12 de `control_precision.py`.
- Las fotos íntimas de la familia (un abrazo, un velorio) no van si no aportan información.

**Narrativa**
- **El centro es lo que cambió.** Una placa explica en qué consiste la novedad y por qué importa. En Micaela fueron dos preguntas: "¿Qué cambió en este juicio?" (Pavón pasó de encubridor a coautor) y "¿Por qué importa este fallo?". Para eso está el diseño `preguntas`.
- **La historia se cuenta como historia.** Una cronología repartida en dos placas, con la línea de tiempo que sigue de una a la otra (`"sigue": true` en la primera y `"viene": true` en la segunda). Los antecedentes (como la Ley Micaela) entran como un hito más y no ocupan una placa entera.
- **Voces.** Se suman las voces de las personas afectadas (la abuela, el papá), con cita textual chequeada y quién la dijo. Se buscan en `data/voces/indice.json` antes de escribir, y el fallo se explica leyendo su fuente primaria en `data/primarias/`.
- **Postura.** Soda toma posición cuando los hechos la sostienen ("casi una década de impunidad parcial", "la pelea de la familia y del movimiento de mujeres"). No es neutral frente a la violencia de género.
- Arco de un caso judicial: portada con el nombre y la pena → historia (cronología 1) → giro y voz (cronología 2 con cita) → qué cambió y por qué importa (`preguntas`) → cierre con la cita de la familia y la foto de la víctima.

**Escritura**
- **Pretérito, no presente histórico.** "Desapareció", "recibió", "revocó"; nunca "sale", "es condenado", "le dan".
- **Textos cortos.** Se sacan los incisos que no suman.
- **Nombres completos entre paréntesis** (pedido de J). La versión corta va en el texto y el nombre completo de la institución o del cargo va entre paréntesis, para que la redacción lo deje o lo saque según el caso: "El tribunal (de Juicio y Apelaciones de Gualeguay) condenó…", "La Corte Suprema (de Justicia de la Nación) revocó…". La regla de no dejar nada sin identificar sigue vigente: el paréntesis la cumple.
- **Lo secundario afuera.** En Micaela la redacción sacó la pena de cinco años por encubrimiento de 2017. El dato era correcto, pero no sumaba a la noticia. Cada cifra de una placa tiene que tener su fuente (la regla 13 de `control_precision.py` frena la que no aparece en ninguna nota ni documento oficial) y además ganarse el lugar.
- En la cronología la fecha es el rótulo de cada hito ("Abril de 2017"). Es la única excepción a la regla 11.

**Placas con diseño en `idea_carrusel.placas`**
Cada placa puede ser un texto ("Título|texto con *negrita*") o un objeto con `layout`, que GitHub dibuja tal cual y al que le busca las fotos solo:
- `{"layout": "cronologia", "titulo": "Casi una década de reclamo", "sigue": true, "hitos": [{"fecha": "Abril de 2017", "texto": "…", "nombre": "Wagner"}]}`: hasta 3 hitos. El hito con `nombre` lleva una ficha con la foto de esa persona, que elige el verificador. Sin `titulo` y con `"viene": true` es la continuación, y puede cerrar con `"cita": "“…”"` y `"cita_rotulo": "Las palabras de…"`.
- `{"layout": "preguntas", "secciones": [{"titulo": "¿Qué cambió|en este juicio?", "texto": "…"}, {"titulo": "¿Por qué importa|este fallo?", "rotulo": "Porque rompe con casi una|década de impunidad parcial", "texto": "…"}]}`
- `{"layout": "texto", "titulo": "…", "rotulo": "…", "texto": "…"}`: el rótulo es la frase en caja, opcional.
- `{"layout": "cierre", "cita": true, "titulo": "“Mi Negra se comportó como una *leona*”", "texto": "Lo dijo Néstor “Yuyo” García, el papá de Micaela, después del veredicto."}`
- En la portada, `|` corta el renglón ("Perpetua para|*Néstor Pavón*") y `etiqueta` es la volanta.

## Citas de video y fotos de archivo (desde el 2/12/2026)
**Citas de video.** Las mejores citas de un hecho (lo que dijo la familia después de un fallo, lo que dijo un ministro en una conferencia) muchas veces están en un video y no en el texto de la nota. Cuando cambia `data/edicion.json`, el workflow `audiovisual.yml` busca los videos de las notas fuente de los 5 temas (YouTube, `<video>`, VideoObject), baja solo el audio, lo transcribe con whisper.cpp en español y deja `data/transcripciones/<id_edicion>/<tema_id>.json`. Cada video trae `url`, `medio` (el de la nota donde estaba), `canal`, `duracion_s`, `texto` (segmentos con segundo y `minuto`) y `citas` (frases completas con su minuto).
- Termina unos 15 minutos después de la edición, antes de la verificación. El que escribe la edición puede no tenerlas todavía: en `idea_carrusel.audiovisual` conviene anotar qué video de la nota vale la pena escuchar, y el verificador suma la cita.
- Es un reconocimiento automático: **toda cita sale marcada `"verificar": true`**. Una cita de video se atribuye igual que una escrita: quién la dijo (nombre completo y cargo o parentesco), en qué ocasión y el medio con el minuto ("Lo dijo Néstor García, el papá de Micaela, en la entrevista de TN, minuto 3:12"). Nunca "según [medio]". Si no se puede confirmar quién habla (el audio no lo dice, el video no lo muestra en la nota), la cita no va.
- Se corrige solo lo que el audio deja claro. Una frase entrecortada, con palabras que no cierran o repetida no se usa. Si no hay `data/transcripciones` para el tema, o el video no tenía voz, no pasa nada: se sigue con el texto de las notas.

**Fotos de archivo del caso.** En un caso con historia (Micaela García, 2017-2026) las fotos de las notas del día no alcanzan: la redacción usó la ficha policial de 2017 y las marchas con carteles de búsqueda. `arte_auto.py` ahora suma al banco, si el tema corresponde a un caso de `data/casos/casos.json` (por `palabras` o por el nombre completo de un protagonista), fotos de notas viejas del caso (la cronología, `archivo.notas` y las notas viejas que junta `casos.py`) y de Wikimedia Commons (`archivo.wikimedia`, con coincidencia exacta del nombre, para no traer a otra persona). Si el tema no tiene caso pero las notas hablan de hechos de hace años, busca por los nombres propios del título. También marca como de archivo las fotos de las notas del día cuyo epígrafe dice "archivo" o nombra un año anterior.
- Esas fotos llevan `"es_archivo": true`, `"anio"` y su epígrafe en `data/fotos/<id>.json`, y pasan todas las reglas de `control_arte.py` (sin agrandar, sin frames de video, sin fotos chicas o comprimidas). Para que un caso viejo tenga fotos de archivo, cargarlo en `casos.json` aunque esté `"cerrado"`, con `"archivo": {"wikimedia": ["Micaela García"], "notas": [{"url", "medio", "anio"}]}`.
- **Una foto de archivo presentada junto a un hecho nuevo se aclara en la placa**, en el texto ("en una foto de 2017", "la ficha policial de 2017") o con la fecha en la oración. Ninguna foto de otro año puede parecer del día del hecho.
- Se prefieren las fotos de las notas del día, y las de archivo solo cuando suman (la cara del acusado, la historia). Las reglas de ética de "Lo que cambió la redacción en Micaela" siguen valiendo.

## Casos en desarrollo (desde el 30/11/2026)
Son hechos que la redacción quiere seguir a medida que pasa el tiempo. Están en `data/casos/casos.json` y se ven en `casos.html` (botón "CASOS EN DESARROLLO"). El rastrillo de cada hora corre `scripts/casos.py`, que junta en `data/casos/notas/<id>.json` las notas de cada caso activo.
En cada edición de las 11 y 15 h, para cada caso con `estado` "activo":
1. Leer `data/casos/notas/<id>.json` y quedarse con las notas posteriores al `actualizado` del caso. Abrir las notas completas (con curl) cuando el título no alcance.
2. Si hay una novedad real (detención, imputación, audiencia, fallo, declaración, dato nuevo), sumar un ítem al principio de `cronologia` con `fecha`, `texto`, `semaforo` y `fuentes`, con el mismo criterio de semáforo que la edición. Una nota que repite lo ya dicho no es novedad.
3. Actualizar lo que haya cambiado en `resumen`, `protagonistas`, `causa`, `preguntas_abiertas` y `proxima_fecha`, y poner `actualizado` con la hora de la edición. Si no hubo novedades, no se toca el caso, para que el aviso de la portada solo aparezca cuando de verdad pasó algo.
4. Si la novedad es un giro fuerte, sumar o renovar `idea_carrusel` en el caso, con las reglas de "Ideas de carrusel".
5. Si aparece un nombre o una palabra que el rastrillo no está buscando (un imputado nuevo, otra estación, otra fiscalía), sumarla a `busquedas` y a `palabras`. Si se cuelan notas de otro tema, sumar el término a `excluir`.
6. **Nunca se cierra un caso.** Solo la redacción cambia `estado` a "cerrado".
7. Precisión y estilo, iguales que en la edición (nombre completo y cargo, fiscalía y juzgado con nombre, sin "según [medio]", sin dos puntos).

**Sugerir casos nuevos.** Si un tema de la edición lleva tres días o más en los medios, tiene giros previsibles (causa judicial, conflicto, investigación) y le pega a la audiencia de Soda, sumarlo a `sugeridos` de `data/casos/casos.json` con `titulo`, `por_que`, `fuentes` y `propuesto`. Entra como caso solo con el OK de la redacción. No repetir un sugerido que ya está.
**Sumar `data/casos` y `casos.html` al `git add`** junto con los archivos de siempre.

## Medios del mismo dueño
En `data/fuentes.json`, los medios con el mismo campo `grupo` cuentan como **una sola fuente** para el semáforo. Hoy La Capital y Rosario3 son del mismo grupo (Gustavo Scaglione), así que un dato que publican solo esos dos queda en 🟡. Para el 🟢 hace falta otro medio de la lista de un dueño distinto o una fuente primaria.

## Secciones y periodistas
- **Secciones.** Cada tema lleva `seccion` con uno de estos valores exactos, que el sitio usa para agruparlos: "Política", "Economía", "Juventud y educación" o "Sociedad y cultura". La agenda general (lo que más cubren los medios) la arma el sitio solo a partir de `data/candidatos.json`.
- **Periodistas.** La lista editable está en `data/periodistas.json`, y el rastrillo marca en `data/crudo.json` las notas de cada uno (campo `periodistas`). En cada edición, `periodistas` es una lista con un objeto por periodista que haya publicado o haya sido noticia en las últimas 48 h, con
  - `nombre` y `rol` tal como figuran en `data/periodistas.json`;
  - `notas`, con sus columnas o notas recientes (`titulo`, `url`, `fecha`);
  - `temas`, con los temas de los que está hablando;
  - `posicion`, de una o dos oraciones, que dice cómo se posiciona y siempre atribuye la opinión a la persona ("Carlos Pagni, columnista político de La Nación, sostiene que…"). Acá sí se atribuye, porque la posición del periodista es justamente el dato; se resume lo que dice la columna, sin adjetivos propios ni interpretaciones.
  Si un periodista no publicó nada en 48 h, no se incluye.

## Precisión periodística (regla de la redacción, obligatoria)
- **Jamás "un" o "una" para algo identificable.** Nada de "una fiscalía", "un juez", "un informe", "una encuesta", "un funcionario". Siempre se dice qué o quién es: "Rodrigo Cuesta, fiscal general ante la Cámara en lo Contencioso Administrativo Federal", "Martín Cormick, juez a cargo del Juzgado Contencioso Administrativo Federal N.° 11", "el Decreto 759/2025".
- Si el dato no está en los títulos, **hay que buscarlo**: leer la nota completa (los links directos se pueden leer con curl) o buscar en las otras notas del crudo. Si aun así no aparece, esa mención se saca del texto y el dato faltante va a `alertas` o `a_chequear`; nunca queda la mención genérica.
- Siglas desarrolladas la primera vez y personas con nombre completo y cargo la primera vez.
- En las placas, el nombre completo de una institución o de un cargo va entre paréntesis después de la forma corta ("el tribunal (de Juicio y Apelaciones de Gualeguay)"), para que la redacción decida si lo deja.

## Estilo de redacción (pedido de la redacción)
Esto vale para los resúmenes, las claves, el "por qué importa" y las ideas de carrusel.
- Escribir de forma directa, afirmativa y fluida. Si algo se puede afirmar en positivo, se afirma; no usar contrastes innecesarios del tipo "no es X, sino Y" o "no se trata de X, sino de Y".
- No usar dos puntos dentro de los textos redactados. Los títulos de los medios citados se copian tal cual.
- Preferir oraciones conectadas, con punto y coma cuando unen ideas de la misma explicación, a una seguidilla de frases cortas.
- No cerrar con fórmulas como "en resumen" o "en definitiva", ni con una frase que repita lo ya dicho.

## Límites
- No reproducir notas completas: solo resúmenes propios con link.
- No usar fotos de personas sacadas de la web.
- No iniciar sesión en ninguna red. Nunca contraseñas.
- **Siempre gratis**: nada de APIs ni servicios pagos.

## Diseño "poder" y luto; el texto nunca tapa una cara (J, 2/12/2026, noche)
- **El diseño a sangre en blanco y negro (velo negro, polvo, trama) es solo para asesinatos y luto** (`"fondo": "negro"` en data/fotos). arte_auto lo pone si el TÍTULO es un crimen o una muerte y el tema no es una ley, un proyecto o una política sobre delitos (Ficha Limpia salió en luto el 3/12 por error). La curaduría puede decidirlo con `"luto": true` o `"luto": false` en `idea_carrusel`. Todo lo demás va con el diseño **"poder"**: fotos en color, azul profundo 0C2B66 pleno detrás del texto que se abre hacia la foto, rótulos celeste, títulos en celeste pálido. Sin texturas.
- **El texto nunca va encima de una cara.** exportar_illustrator.py detecta las caras (YuNet de OpenCV, gratis, plantillas/modelos/) y elige dónde va el texto: arriba o abajo, cambia el encuadre o baja la foto a una franja que llega hasta el texto. En la portada, si el título taparía una cara, la foto va arriba y el título abajo sobre el azul. En el cierre, la caja de la pregunta se mueve a donde no haya caras.


## Línea editorial de Soda (J, 3/12/2026)
Soda hace periodismo. Los escándalos y errores de los funcionarios se cuentan con dureza, con hechos y fuentes, sin suavizar. **Jamás se insulta** a nadie, y en especial a ningún funcionario nacional, ni se lo llama corrupto o chorro sin condena: se cuenta la causa. Regla 14 de control_precision.py (scripts/insultos.py).

## Lo que marcó la redacción el 3/12/2026 (devolución de Malena sobre PASO, pobreza UCA y YPF)
- **Placa 2 corta.** La noticia en una o dos oraciones. Lo secundario (quién firmó, cuántas firmas tuvo la minoría) va afuera.
- **Palabras simples, nunca de abogado.** "Anuló la condena", no "revirtió el fallo"; "compró el juicio", no "adquirió los derechos litigiosos"; "un tribunal de arbitraje del Banco Mundial", no "CIADI". Que lo entienda cualquiera.
- **Explicar el caso desde el origen.** Un tema con historia (YPF) arranca con "¿Qué es el caso…?": qué pasó, cuándo, quién reclama y por qué. No se da por sabido.
- **Portada y foto de portada con gancho.** Una pregunta o un dato que pique, y la cara de quien decide (Karina Milei en las PASO), no una sala de comisión.
- **El verbo justo para el Gobierno.** Cuando un funcionario descarta un dato, la portada dice "lo niega", no "lo rechazó".
- **No dejar parado al Gobierno por falta de contexto.** Si un funcionario descalifica una medición, el carrusel explica cómo mide cada uno y qué críticas tiene la oficial (canasta del INDEC con consumos de 2004/05), y si el funcionario usó antes la misma fuente cuando le convenía (Capital Humano celebró a la UCA en diciembre de 2024).
- **No repetir lo que Soda ya hizo.** Antes de proponer las 5 ideas, correr `python3 scripts/repetidos.py --lista` (temas que salieron por mail en los últimos 7 días) y no proponer ninguno de esos. Es ley en código: `scripts/repetidos.py` frena antes del mail el carrusel que repite tema y entra la idea siguiente. Solo la redacción puede pedir que un tema vuelva, con una edición especial. Las PASO salieron el 2/12 a la noche y volvieron a salir el 3/12 a las 15.
- **Segunda vuelta (3/12, 17 h):**
  - Las siglas plurales llevan artículo: "sin las PASO", no "sin PASO".
  - "Destacó" es positivo. Para un funcionario que usa un dato cuando le conviene, decir lo que hizo: "usó los datos".
  - La pregunta del cierre se entiende sola: "¿A vos te alcanza la plata a fin de mes?", no "¿A vos te alcanza?".
  - Cada frase con su verbo bien conjugado: "con la reforma se suma Ficha Limpia", no "la misma ley suma Ficha Limpia".
  - En redes se dice "tuiteó", no "lo dijo en X".
  - Correlación de tiempos: "le pidió que no lo hiciera", no "que no lo haga".
  - Una comparación tiene que decir con qué compara ("con los gastos de 2017 y 2018, que el INDEC todavía no usa, la pobreza daría…").
  - En un juicio, explicar por qué se reclama ("el estatuto obligaba a ofrecer comprar las acciones; el Estado no lo hizo").

## Lo que no se sabe, no se afirma (8/12/2026, error del carrusel de senadores)
En el carrusel de senadores se escribió que la votación de 2024 fue "sin registro" y que lo que dijo Milei "nadie lo puede probar". Era falso. Hubo video, versión taquigráfica y periodistas en el recinto, y los dos verificadores lo habían marcado. La redacción lo sacó antes de publicar.
- **Si los hechos no dan para el ángulo elegido, se cambia el ángulo.** Nunca se acomodan ni se inventan datos para que cierre. Si no aparece otro ángulo, se avisa a la redacción antes de escribir.
- **Lo que no se sabe se dice que no se sabe, o no va.** Nada de "tiene que haber sido así".
- **Frases absolutas.** "Sin registro", "no hay pruebas", "nadie puede probar", "nunca", "jamás", "ningún", "el único" solo van si una fuente lo dice con esas palabras. Lo frena la regla 15 de `control_precision.py`.
- **Ante un dato de una votación, una sesión o un expediente, primero la fuente primaria** (versión taquigráfica, acta, Boletín Oficial), después la prensa.
- El respaldo de cada frase es una herramienta interna para chequear. **Las placas siguen en el estilo de Soda**, simples y directas, sin tecnicismos.

## Cómo narrar (9/12/2026, lecturas de Narrativas III: Hebe Uhart, Masterplots y géneros periodísticos)
Es una guía de redacción y no está en el código. Las citas son de *Las clases de Hebe Uhart* (Liliana Villanueva) y de las presentaciones de Andrea Basconi, que están en `~/Desktop/JM/0_SODA/Claude/Referencias/NARRATIVAS III 2025/` (con el texto en `_texto/`).
- **Elegir el género antes de escribir.** Un hecho del día se cuenta como noticia, seco, con el hecho en la placa 2. Un caso con historia (un juicio, una causa larga) va como crónica, con cronología, escena y voces. Alguien que entra en escena (un funcionario nuevo, un acusado) va como perfil, con quién es, de dónde viene y qué hizo, todo con hechos. La postura de Soda no se mezcla con el dato. Va en su lugar, en el "por qué importa" o en el cierre, y solo cuando los hechos la sostienen (ver el apunte de Ética de TEA sobre no editorializar la noticia).
- **Nombrar el patrón de la historia** (de *Masterplots*). Puede ser ascenso y caída, alguien chico contra un poder grande, búsqueda de justicia o promesa contra resultado. El arco de placas sigue esa forma. Si los hechos no entran en el patrón, se cambia el patrón y nunca se fuerzan los hechos.
- **Una placa, una sola cosa.** Lo que no sirve a esa cosa se va, aunque sea correcto. "Jerarquizar es elegir, elegir es descartar".
- **Lo particular antes que la categoría.** El nombre, la cifra, el lugar o el objeto exacto. "Un jubilado de Quilmes que cobra $380.000" mejor que "los jubilados". "La pobreza no es un tema abstracto, la pobreza tiene detalles".
- **El hecho importa por su consecuencia.** Después de la noticia, una placa muestra a quién le cambia la vida y cómo. "El hecho en sí no importa sino la consecuencia".
- **El gancho con un "pero".** En la portada o en la placa 2 se juntan dos datos que chocan, y al final va el que tiene que pesar más. "No es lo mismo decir 'es chorro pero simpático' que 'es simpático pero chorro'".
- **Hechos, no adjetivos.** "Polémico", "escandaloso" o "insólito" no informan; el hecho que los justifica sí. "Los juicios de valor obturan".
- **Desconfiar del lenguaje oficial.** Si el Gobierno dice "reordenamiento" o "un confuso episodio", el carrusel dice con el verbo concreto qué pasó. "Confuso episodio" "sirve para decir y a la vez ocultar".
- **El dato final golpea solo.** La última placa antes del cierre termina en un hecho fuerte, sin dramatizar ni sacar moraleja. La pregunta del cierre plantea el problema y no lo resuelve.
- **Hilo entre placas.** Cada placa es corta, pero el carrusel se lee como una sola voz que va hilando y no como frases sueltas.
- **Lo que no se usa.** No se usan la primera persona, la metáfora ni la digresión. Soda habla como medio, una metáfora no tiene frase de fuente que la respalde (regla 16) y en 5 placas no hay lugar para desvíos. La ironía de una palabra ("solo") sigue valiendo.
