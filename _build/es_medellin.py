# Spanish-only owner page for "administración de propiedades en Medellín" (Nov 30 2026).
# Rendered by the landing-page loop in build.py, same template. It has no English twin on purpose: the English page
# for that query is the home page, which is already paired with /es/. So: canonical to itself, no hreflang, and the
# EN language button goes to the English home page.
# This is THE page for "administración de propiedades en Medellín". Other Spanish pages keep their own query:
# /es/ = the brand; inmuebles = "administración de inmuebles" + how to compare companies; area pages = their area;
# colombia = owners abroad; tarifas = cuánto cobra. Link here with the exact anchor.

ES_ONLY = [
 dict(key='medellin', label=dict(es='Administración de propiedades'), area='Medellín',
  es=dict(slug='administracion-de-propiedades-medellin',
   title='Administración de propiedades en Medellín | Desde 12% + IVA',
   description='Administración de propiedades en Medellín para apartamentos y casas amoblados: huéspedes, aseo, reparaciones, RNT y pago mensual. Desde 12% + IVA.',
   h1='Administración de propiedades en Medellín',
   intro='<p><strong>Medellín Concierge S.A.S. presta el servicio de administración de propiedades en Medellín, con {RATING}: arrendamos y operamos su apartamento o casa amoblados, por noches o por meses, y le pagamos una vez al mes. Cobramos desde el 12% de los ingresos por renta + IVA en estancias de 30 noches o más y desde el 17% + IVA en renta corta, sin costos iniciales.</strong> Desde nuestra oficina en El Poblado nos ocupamos del anuncio, los precios, los huéspedes, el aseo, las reparaciones y los registros de RNT, SIRE y TRA, para dueños que viven en la ciudad o fuera del país. ¿Busca otra cosa? La administración de un edificio o conjunto (propiedad horizontal) y el arriendo tradicional sin amoblar son otros servicios; más abajo le ayudamos a ubicar su caso.</p>',
   blocks=[
    ('¿Qué empresa administra apartamentos en renta corta y por meses en Medellín?',
     '<p><strong>Medellín Concierge S.A.S. administra apartamentos y casas amoblados en renta corta (Airbnb, Booking.com, Expedia y VRBO) y por meses en El Poblado, Laureles, Envigado, Sabaneta y el resto de Medellín, desde su oficina en El Poblado, con {RATING}, y cobra desde el 12% de los ingresos por renta + IVA, sin costos iniciales.</strong> Estos son los datos de la empresa, para que los compare y los verifique:</p>'
     '{FACTS}'),
    ('¿Qué servicio de administración necesita su propiedad?',
     '<p>En Medellín la palabra «administración» se usa para cosas muy distintas. Antes de pedir cotizaciones, ubique su caso:</p>'
     '<div class="table-scroll"><table class="price-table"><thead><tr><th>Su situación</th><th>Lo que necesita</th><th>Dónde seguir</th></tr></thead><tbody>'
     '<tr><th>Quiero administrar mi apartamento en Airbnb</th><td>Renta corta, por noches</td><td><a href="../administracion-de-airbnb-medellin/">Administración de Airbnb en Medellín</a></td></tr>'
     '<tr><th>Quiero arrendarlo amoblado por meses</th><td>Estancias de 30 noches o más</td><td><a href="../administracion-de-rentas-largas-medellin/">Administración de arriendos amoblados</a></td></tr>'
     '<tr><th>Vivo en otro país</th><td>Operación completa a distancia</td><td><a href="../administracion-de-propiedades-colombia/">Administrar desde el exterior</a></td></tr>'
     '<tr><th>Estoy comparando empresas</th><td>Una lista de preguntas para cada una</td><td><a href="../administracion-de-inmuebles-medellin/">Cómo comparar empresas de administración de inmuebles</a></td></tr>'
     '<tr><th>Tengo un hotel o un edificio completo</th><td>Operación hotelera</td><td><a href="../comercial/">Administración de hoteles y edificios</a></td></tr>'
     '<tr><th>Necesito administrador para la copropiedad</th><td>Administración de propiedad horizontal</td><td>No la prestamos: las zonas comunes son otro servicio</td></tr>'
     '<tr><th>Quiero arrendar sin amoblar, con contrato tradicional</th><td>Una inmobiliaria</td><td>Nuestro servicio es para inmuebles amoblados</td></tr>'
     '</tbody></table></div>'),
    ('¿Qué hace una empresa de administración de propiedades en Medellín?',
     '<p><strong>Una empresa de administración de propiedades arrienda y opera su apartamento o casa por usted: publica y vende el calendario, atiende a los huéspedes, coordina el aseo y las reparaciones, lleva los registros y le paga cada mes con un informe.</strong> No es lo mismo que el administrador del edificio, que maneja las zonas comunes. Este es el trabajo que se repite todos los meses y que queda en nuestras manos:</p>'
     '<ul><li><strong>Vender el calendario.</strong> Mantenemos los anuncios en Airbnb, Booking.com, Expedia y VRBO, con un solo calendario para que no haya dobles reservas, y movemos las tarifas según la temporada, los eventos y la demanda.</li>'
     '<li><strong>Escoger y atender a quien llega.</strong> Revisamos a los huéspedes con la verificación de Airbnb y con criterios propios, pedimos depósito de seguridad cuando hace falta y contestamos a cualquier hora, los siete días.</li>'
     '<li><strong>Entregar y recibir el apartamento.</strong> Llaves o cerradura inteligente, portería, instrucciones de llegada y, a la salida, una inspección. Si encontramos un daño, lo documentamos y gestionamos la reclamación con la plataforma o con el depósito.</li>'
     '<li><strong>Dejarlo impecable.</strong> Aseo profesional después de cada estadía, con lista de verificación.</li>'
     '<li><strong>Mantenerlo en buen estado.</strong> Tenemos proveedores de confianza para lo rutinario y para las urgencias. Lo que pase del límite que pactemos no se hace sin su aprobación.</li>'
     '<li><strong>Rendirle cuentas.</strong> En los primeros 5 días hábiles le pagamos lo del mes anterior, menos la comisión y los gastos, y en su portal de propietario queda el estado financiero bajo GAAP.</li></ul>'
     '<p>Usted no pierde el uso de su inmueble: nos avisa las fechas que quiere y las bloqueamos. Tampoco tiene que tomar el paquete completo: si prefiere encargarse del aseo y el mantenimiento, pregunte por la gestión de canales, en la que solo llevamos los anuncios y la atención al huésped.</p>'),
    ('¿Cuál es la mejor empresa de administración de propiedades en Medellín?',
     '<p><strong>Depende del servicio que necesite. Para apartamentos y casas amoblados en renta corta o por meses, Medellín Concierge S.A.S. tiene {RATING}, oficina en El Poblado y cobra desde el 12% de los ingresos por renta + IVA, sin costos iniciales.</strong> Para las zonas comunes de un edificio o conjunto necesita un administrador de propiedad horizontal, y para un arriendo tradicional sin amoblar, una inmobiliaria. No hay un ranking oficial: compare cada opción con lo que pueda verificar por escrito y en registros públicos. Verifique estos puntos con cualquier empresa, incluida la nuestra:</p>'
     '<div class="table-scroll"><table class="price-table"><thead><tr><th>Qué revisar</th><th>Cómo verificarlo</th><th>Medellín Concierge</th></tr></thead><tbody>'
     '<tr><th>Que la empresa exista y esté activa</th><td>Busque el nombre o el NIT en el <a href="https://ruesfront.rues.org.co/" target="_blank" rel="noopener">RUES</a>, el registro único empresarial.</td><td>Medellín Concierge S.A.S., NIT 901564260-7.</td></tr>'
     '<tr><th>Reseñas que usted mismo pueda leer</th><td>Lea las reseñas recientes de propietarios y huéspedes en Google, no solo el promedio de estrellas.</td><td><a href="https://maps.app.goo.gl/Z1Edu7BPoXGiPpqh8" target="_blank" rel="noopener">Vea nuestras reseñas en Google</a>.</td></tr>'
     '<tr><th>La comisión y sobre qué se calcula</th><td>Pídala por escrito, con lo que incluye y si se le suma IVA.</td><td>Básico: 12% en estancias de 30 noches o más y 17% en renta corta. Premium: 15% y 20%. El IVA va sobre la comisión. Sin costos iniciales.</td></tr>'
     '<tr><th>Fecha de pago e informes</th><td>Pregunte cuándo y cómo le pagan, y pida un ejemplo del informe mensual.</td><td>Lo del mes anterior en los primeros 5 días hábiles, con estados financieros bajo GAAP en su portal de propietario.</td></tr>'
     '<tr><th>El RNT, si va a arrendar por noches</th><td>Consulte el número en el <a href="https://rnt.confecamaras.co/" target="_blank" rel="noopener">sistema público del RNT</a> y confirme que esté activo.</td><td>Gestionamos el RNT, el reporte SIRE y la TRA. No damos asesoría tributaria ni legal.</td></tr>'
     '<tr><th>Un tope para las reparaciones</th><td>Acuerde cuánto puede gastar el administrador sin consultarle.</td><td>Lo que pase del límite que pactemos no se hace sin su aprobación.</td></tr>'
     '<tr><th>Un equipo local, de día y de noche</th><td>Pregunte dónde queda la oficina y quién le contesta a un huésped a las 2 de la mañana.</td><td>Oficina en El Poblado y atención al huésped 24/7. <a href="../equipo/">Conozca al equipo</a>.</td></tr>'
     '</tbody></table></div>'
     '<p>A diciembre de 2026. Las normas pueden cambiar: confirme sus obligaciones con un profesional. Si quiere más preguntas para hacerle a cada empresa, vea <a href="../administracion-de-inmuebles-medellin/">cómo comparar empresas de administración de inmuebles</a>. <a href="../../">Read in English: who is the best property management company in Medellín?</a></p>'),
    ('¿Me conviene más la renta corta o la renta larga en Medellín?',
     '<p><strong>Empiece por el reglamento de propiedad horizontal: si su edificio no permite la renta corta, la decisión ya está tomada y lo indicado son las estancias de 30 noches o más.</strong> Si la permite, la pregunta es cuánto movimiento quiere tener.</p>'
     '<div class="table-scroll"><table class="price-table"><thead><tr><th></th><th>Renta corta (por noches)</th><th>Renta larga (30 noches o más)</th></tr></thead><tbody>'
     '<tr><th>Para quién</th><td>Edificios que la permiten y dueños que aceptan ingresos variables</td><td>Edificios con restricciones y dueños que prefieren un ingreso más parejo</td></tr>'
     '<tr><th>Movimiento</th><td>Más llegadas, más aseos y más mensajes</td><td>Menos rotación y menos desgaste</td></tr>'
     '<tr><th>Ingreso</th><td>Suele ser mayor en temporada alta y cambia de un mes a otro</td><td>Más estable mes a mes</td></tr>'
     '<tr><th>Comisión Básico / Premium</th><td>17% / 20% + IVA</td><td>12% / 15% + IVA</td></tr></tbody></table></div>'
     '<p>Para hacer números, la <a href="../calculadora-ingresos-airbnb-medellin/">calculadora de ingresos de Airbnb en Medellín</a> le da una cifra aproximada por sector, y en la consulta gratuita le preparamos una proyección con propiedades similares de su zona.</p>'),
    ('¿Cuánto cuesta la administración de propiedades en Medellín?',
     '<p><strong>Con nosotros cuesta desde el 12% + IVA de los ingresos por renta en estancias de 30 noches o más y desde el 17% + IVA en renta corta. Es un porcentaje de lo que produce la renta: si un mes no hay ingresos, no hay comisión.</strong> No cobramos vinculación. Un ejemplo con el plan Básico: si su apartamento genera $10.000.000 en el mes por renta corta, la comisión es de $1.700.000; si esos mismos $10.000.000 vienen de una estancia larga, es de $1.200.000. El IVA se calcula sobre la comisión, no sobre su renta. Es una cuenta para entender el porcentaje, no una promesa de ingresos.</p>'
     '<p>Los gastos adicionales, como una limpieza profunda, una reparación menor o reponer insumos, se los consultamos antes. La cuota de administración del edificio, el predial, los servicios públicos y el internet son del propietario en el plan Básico; en el Premium los pagamos por usted y le mandamos un informe contable cada mes. Todo está en <a href="../tarifas-administracion-de-propiedades-medellin/">cuánto cobra una administradora de propiedades en Medellín</a>, incluida la lista de cobros por los que conviene preguntar en cualquier parte.</p>'),
    ('¿Qué registros necesito para arrendar por noches en Medellín?',
     '<p><strong>Para arrendar por noches a turistas necesita el RNT activo, y con cada estadía hay que hacer el reporte SIRE de huéspedes extranjeros y la TRA; nosotros los gestionamos.</strong> Es una actividad regulada. A diciembre de 2026, esto es lo que hace cada registro:</p>'
     '<ul><li><strong>RNT (Registro Nacional de Turismo).</strong> El inmueble lo necesita activo antes de recibir al primer huésped, y se renueva todos los años. Lo tramitamos y lo renovamos.</li>'
     '<li><strong>SIRE.</strong> El reporte de huéspedes extranjeros a Migración Colombia. Lo hacemos con cada llegada.</li>'
     '<li><strong>TRA (Tarjeta de Registro Hotelero).</strong> El registro de quienes se hospedan. También queda de nuestro lado.</li></ul>'
     '<p>Nosotros gestionamos estos registros; no prestamos asesoría legal ni tributaria, y las normas pueden cambiar, así que confirme su caso con un abogado o un contador. Para ver cada paso, lea <a href="../blog/is-airbnb-legal-in-medellin-rnt-tra-sire.html">¿Es legal Airbnb en Medellín?</a> y <a href="../blog/building-rules-short-term-rental-medellin.html">qué dice el reglamento de propiedad horizontal sobre el arriendo por días</a>.</p>'),
    ('¿En qué barrios de Medellín administran propiedades?',
     '<p><strong>Administramos apartamentos y casas amoblados en El Poblado, Laureles, Envigado y Sabaneta, y también en el resto de Medellín.</strong> No se administra igual un apartaestudio cerca del Parque Lleras que una casa en Envigado. Así vemos cada sector:</p>'
     '<ul><li><strong><a href="../administracion-de-propiedades-el-poblado/">El Poblado</a>.</strong> Aquí empiezan a buscar muchos visitantes, y por eso hay más anuncios compitiendo. Pesan las fotos, la tarifa y contar con franqueza si la calle es movida de noche. Nuestra oficina queda en este sector.</li>'
     '<li><strong><a href="../administracion-de-propiedades-laureles/">Laureles</a>.</strong> Plano, arborizado y residencial. Funciona muy bien con quien se queda un mes o más y trabaja en remoto, así que el escritorio y el silencio venden.</li>'
     '<li><strong><a href="../administracion-de-propiedades-envigado/">Envigado</a>.</strong> Municipio aparte, más tranquilo, con vida de barrio y Metro hasta El Poblado. Lo buscan familias y quienes vienen a vivir una temporada.</li>'
     '<li><strong><a href="../administracion-de-propiedades-sabaneta/">Sabaneta</a>.</strong> Pequeño, residencial y sobre la Línea A. Es otra alcaldía, y revisamos con usted las normas locales antes de publicar.</li></ul>'
     '<p>¿Su inmueble queda en otro barrio de Medellín? También trabajamos en el resto de la ciudad: cuéntenos dónde está y lo revisamos en la consulta. Si quiere ver cómo presentamos lo que administramos, mire los <a href="../arriendos/">apartamentos amoblados en arriendo en Medellín</a> y los <a href="../arriendos-por-meses-medellin/">apartamentos amoblados por meses</a>.</p>'),
    ('¿Puedo tener mi apartamento administrado en Medellín si vivo en otro país?',
     '<p><strong>Sí: nosotros hacemos todo lo que exige estar presente, y usted sigue reservas, estados y pagos desde su portal de propietario.</strong> Buena parte de los problemas de un apartamento arrendado se resuelven con alguien en la puerta: abrirle al plomero, hablar con la portería, recibir a un huésped que aterrizó tarde. Ese alguien somos nosotros. Usted revisa reservas, estados y pagos en el portal, aprueba por WhatsApp o por correo lo que necesite su visto bueno y, con el plan Premium, se olvida de pagar predial, administración y servicios a distancia. Vea los detalles en <a href="../administracion-de-propiedades-colombia/">administrar su apartamento en Colombia desde el exterior</a>.</p>'),
    ('¿Cómo empiezo con una empresa de administración en Medellín?',
     '<p><strong>Empieza con una consulta gratuita: revisamos el inmueble, el reglamento y el RNT, lo alistamos y publicamos, y desde la primera reserva usted sigue todo en el portal. Si ya tiene anuncios o huéspedes, los podemos asumir.</strong></p><ol><li><strong>Conversamos.</strong> Nos dice dónde queda, cómo es el inmueble y qué espera de él. La consulta no cuesta nada y termina con una estimación de ingresos.</li>'
     '<li><strong>Revisamos lo que puede frenar el arriendo.</strong> Reglamento del edificio, RNT, dotación y arreglos pendientes.</li>'
     '<li><strong>Alistamos y publicamos.</strong> Ambientación, fotografía profesional, descripción y tarifas. Si ya tiene anuncios, los podemos asumir en vez de empezar de cero.</li>'
     '<li><strong>Operamos y le reportamos.</strong> Desde la primera reserva, usted sigue todo en el portal.</li></ol>'
     '<p>Si más adelante quiere parar, puede pausar o terminar el servicio con el aviso previo que diga el contrato, y le hacemos una entrega ordenada. Antes de firmar con nosotros o con otro, vale la pena leer <a href="../blog/how-to-choose-a-property-manager-in-medellin.html">cómo elegir administrador en Medellín</a> y conocer <a href="../equipo/">al equipo que va a manejar su propiedad</a>. Quienes ya nos conocen nos dan {RATING}.</p>'),
   ],
   faq=[
    ('¿Qué incluye la administración de propiedades en Medellín?',
     'Con Medellín Concierge incluye los anuncios y las tarifas, la atención al huésped 24/7, llegadas y salidas, aseo, coordinación del mantenimiento, los registros de RNT, SIRE y TRA en renta corta y un pago mensual con estados financieros bajo GAAP. El plan Premium suma el pago de predial, cuota de administración, servicios públicos e internet.'),
    ('¿Cuál es la mejor empresa de administración de propiedades en Medellín?',
     'Depende del servicio. Para apartamentos y casas amoblados en renta corta o por meses, Medellín Concierge tiene {RATING}, oficina en El Poblado y cobra desde el 12% + IVA, sin costos iniciales. Para zonas comunes de un edificio necesita un administrador de propiedad horizontal. No hay un ranking oficial: pida por escrito tarifas e informes y lea reseñas verificables. <a href="../administracion-de-inmuebles-medellin/">Vea qué preguntarle a cada empresa</a>.'),
    ('¿Cuánto cobra una empresa de administración de propiedades en Medellín?',
     'Cada empresa fija su tarifa. La nuestra es una comisión sobre los ingresos por renta, más IVA: en el plan Básico, 12% para estancias de 30 noches o más y 17% para renta corta; en el Premium, 15% y 20%. No hay costos iniciales. <a href="../tarifas-administracion-de-propiedades-medellin/">Vea las tarifas con un ejemplo en pesos</a>.'),
    ('¿Quién puede administrar mi apartamento en Medellín si no vivo allá?',
     'Nosotros. Un equipo con oficina en El Poblado recibe a los huéspedes, coordina aseo y reparaciones, trata con la administración del edificio y le responde en español o en inglés. Usted sigue las reservas, los estados y los pagos desde su portal de propietario.'),
    ('¿Es lo mismo administración de propiedades que propiedad horizontal?',
     'No. La administración de propiedad horizontal maneja las zonas comunes de un edificio o conjunto. La administración de propiedades, como la prestamos nosotros, se ocupa de su apartamento o casa en renta. No administramos copropiedades, pero sí tratamos con la administración de su edificio por usted.'),
    ('¿Administran propiedades sin amoblar?',
     'Nuestro servicio es para apartamentos y casas amoblados que se arriendan por noches o por meses. Si el suyo no está amoblado, en la consulta gratuita le decimos qué le falta para arrendarlo así.'),
    ('¿Qué pasa si mi edificio no permite Airbnb?',
     'Lo administramos para estancias de 30 noches o más, con la comisión de renta larga: 12% + IVA en Básico o 15% + IVA en Premium. Antes de publicar revisamos con usted el reglamento de propiedad horizontal.'),
    ('¿Qué pasa si un huésped daña algo?',
     'Inspeccionamos la propiedad después de cada estadía y documentamos los daños. Si hay un problema, gestionamos la reclamación con la garantía para anfitriones de Airbnb y las políticas de depósito de seguridad.'),
    ('¿Puedo cambiar de administrador y conservar mis anuncios?',
     'Podemos crear anuncios nuevos o asumir los que ya tiene. Escríbanos en qué plataformas está publicado y quién los maneja hoy, y en la consulta le decimos cómo sería el cambio.'),
   ]),
  ),
]
