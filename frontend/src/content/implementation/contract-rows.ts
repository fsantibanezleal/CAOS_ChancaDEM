// The rows of the contracts table on the Implementation page, transcribed from the contract catalog (docs/contracts/catalog.md):
// the identifier, the version, the schema identifier, what the contract governs and what a view does when its document is missing,
// in both languages. A pure module, so contract.test.ts holds it to the catalog without loading the page.

export const ROWS: { id: string; version: string; schema: string; governs: [string, string]; missing: [string, string] }[] = [
  {
    id: 'params-record',
    version: '1.0.1',
    schema: 'JSON Schema',
    governs: ['The operating point of each synthetic case: machine, closed-side setting, throw, speed, feed law, ore A times b and work index (contract 1).', 'El punto de operación de cada caso sintético: máquina, ajuste de lado cerrado, carrera, velocidad, ley del alimento, A por b del mineral e índice de trabajo (contrato 1).'],
    missing: ['No source table: the bake uses the registry cases. A rejected row is dropped with its reason and the others are baked.', 'Sin tabla de origen: el precálculo usa los casos del registro. Una fila rechazada se descarta con su razón y las demás se precalculan.'],
  },
  {
    id: 'hp500-survey',
    version: '1.0.1',
    schema: 'JSON Schema',
    governs: ['One measured survey of the HP500 secondary cone: F80, closed-side setting, feed rate and power (contract 1).', 'Un muestreo medido del cono secundario HP500: F80, ajuste de lado cerrado, tasa de alimentación y potencia (contrato 1).'],
    missing: ['No table: the real cases and the HP500 documents are skipped and the survey views say not available yet. A rejected row drops its case.', 'Sin tabla: los casos reales y los documentos HP500 se omiten y las vistas de muestreos dicen aún no disponible. Una fila rechazada descarta su caso.'],
  },
  {
    id: 'case-index',
    version: '2.0.0',
    schema: 'chancadem.index/v1',
    governs: ['The inventory of cases, the case the App opens on and the further files the site serves, among them the replay files of the particle simulation.', 'El inventario de casos, el caso en que abre la App y los demás archivos que sirve el sitio, entre ellos los archivos de reproducción de la simulación de partículas.'],
    missing: ['The site build stops, since there is no site without an inventory. Older than the product: stale, shown with both versions.', 'La compilación del sitio se detiene, pues no hay sitio sin inventario. Más antiguo que el producto: desactualizado, con ambas versiones.'],
  },
  {
    id: 'case-manifest',
    version: '1.1.1',
    schema: 'chancadem.manifest/v1',
    governs: ['One baked case: operating point, measured survey, lane verdict, metrics, expected ranges, context and source.', 'Un caso precalculado: punto de operación, muestreo medido, veredicto de carril, métricas, rangos esperados, contexto y fuente.'],
    missing: ['Partial: the selector marks the case not available yet and the other cases work.', 'Parcial: el selector marca el caso como aún no disponible y los demás casos funcionan.'],
  },
  {
    id: 'trace',
    version: '1.0.3',
    schema: 'chancadem.trace/v1',
    governs: ['The replay of one case: gradations on the sieve grid, classification curve, result scalars and two sweeps.', 'La reproducción de un caso: granulometrías en la malla, curva de clasificación, escalares del resultado y dos barridos.'],
    missing: ['Partial: the replay views say not available yet with the reason, and the live lane still runs from the manifest.', 'Parcial: las vistas de reproducción dicen aún no disponible con la razón, y el carril en vivo sigue corriendo desde el manifiesto.'],
  },
  {
    id: 'hp500-backbone',
    version: '1.0.1',
    schema: 'chancadem.hp500.backbone/v1',
    governs: ['The calibrated engine run on each of the ten surveys.', 'El motor calibrado corrido en cada uno de los diez muestreos.'],
    missing: ['Missing: the survey views of Experiments and Benchmark say not available yet; the real cases still replay.', 'Ausente: las vistas de muestreos de Experimentos y Benchmark dicen aún no disponible; los casos reales aún se reproducen.'],
  },
  {
    id: 'hp500-loo',
    version: '1.2.2',
    schema: 'chancadem.hp500.loo/v1',
    governs: ['CrusherCal: the leave-one-survey-out validation with its controls and predictive bands.', 'CrusherCal: la validación dejando un muestreo fuera, con sus controles y bandas predictivas.'],
    missing: ['Missing: the real-survey gauges show the measured values without a band and say why.', 'Ausente: los indicadores de muestreos reales muestran los valores medidos sin banda y dicen por qué.'],
  },
  {
    id: 'hp500-crusherbayes',
    version: '1.0.1',
    schema: 'chancadem.hp500.crusherbayes/v1',
    governs: ['CrusherBayes: the Bayesian calibration of the engine with a structural discrepancy, with its convergence, contraction table and verdict.', 'CrusherBayes: la calibración bayesiana del motor con una discrepancia estructural, con su convergencia, su tabla de contracción y su veredicto.'],
    missing: ['Missing: the Benchmark says not available yet with the reason, never a number from an older bake.', 'Ausente: el Benchmark dice aún no disponible con la razón, nunca un número de un precálculo anterior.'],
  },
  {
    id: 'hp500-comparison',
    version: '1.0.1',
    schema: 'chancadem.hp500.comparison/v1',
    governs: ['The paired comparison of the held-out methods: per target, the recommended method, the runner-up and every method’s paired gap to the recommended one with its 95 percent bootstrap interval and its wins.', 'La comparación pareada de los métodos reservados: por objetivo, el método recomendado, el segundo y la brecha pareada de cada método al recomendado con su intervalo bootstrap del 95 por ciento y sus victorias.'],
    missing: ['Missing: the gap callout of the comparison and the story’s certainty sentence say not available yet with the reason; the rest of the comparison reads hp500-loo.', 'Ausente: la anotación de brecha de la comparación y la frase de certeza del recorrido dicen aún no disponible con la razón; el resto de la comparación lee hp500-loo.'],
  },
  {
    id: 'hp500-subspace',
    version: '2.0.0',
    schema: 'chancadem.hp500.subspace/v2',
    governs: ['Three held-out predictors of the HP500 throughput and power against the setting-only line: the stiff-subspace engine, the multi-fidelity engine and the nested stack, each with its ten predictions, its paired gap to the line with its 95 percent bootstrap interval, the choices of every fold and the verdict of the accept and kill rules written before the run.', 'Tres predictores reservados del caudal y la potencia del HP500 frente a la recta de solo ajuste: el motor de subespacio rígido, el motor multifidelidad y el apilamiento anidado, cada uno con sus diez predicciones, su brecha pareada con la recta y su intervalo bootstrap de 95 por ciento, las elecciones de cada pliegue y el veredicto de las reglas de aceptación y descarte escritas antes de la corrida.'],
    missing: ['Missing: the Benchmark section of the three reparameterisations says not available yet with the reason, never a number from an older bake; the rest of the Benchmark reads the other HP500 documents.', 'Ausente: la sección del Benchmark de las tres reparametrizaciones dice aún no disponible con la razón, nunca un número de un precálculo anterior; el resto del Benchmark lee los otros documentos HP500.'],
  },
  {
    id: 'surrogate-model',
    version: '1.0.1',
    schema: 'chancadem.surrogate/v1',
    governs: ['The surrogate slot: its inference contract and its ONNX graphs.', 'La ranura del sustituto: su contrato de inferencia y sus grafos ONNX.'],
    missing: ['Training: the engine itself answers, labelled as the baseline.', 'Entrenando: responde el propio motor, rotulado como línea base.'],
  },
  {
    id: 'anomaly-model',
    version: '1.0.1',
    schema: 'chancadem.anomaly/v1',
    governs: ['The autoencoder slot: its inference contract and its ONNX graph.', 'La ranura del autocodificador: su contrato de inferencia y su grafo ONNX.'],
    missing: ['Training: the envelope gate answers, labelled as the baseline.', 'Entrenando: responde la compuerta de envolvente, rotulada como línea base.'],
  },
  {
    id: 'model-metrics',
    version: '1.0.1',
    schema: 'chancadem.model-metrics/v1',
    governs: ['The held-out evaluation of the two model slots.', 'La evaluación con datos retenidos de las dos ranuras de modelos.'],
    missing: ['Missing: the Benchmark model views say not available yet, never a number from an older bake.', 'Ausente: las vistas de modelos del Benchmark dicen aún no disponible, nunca un número de un precálculo anterior.'],
  },
  {
    id: 'dem-run',
    version: '5.0.0',
    schema: 'chancadem.dem.run/v5',
    governs: [
      'The particle simulation (the discrete element method of the package crushdem) on the laboratory jaw crusher at three operating points, beside the measurement and the population balance with a laboratory preset: nine verdicts per point against bands set before the runs, each run’s feed (the level it kept, the rate it released the batch at), what left the jaw over the walls and is not product, the rate the chamber kept beside the rate it was given, the law of the rolling resistance, where the energy of each run went, two calibrations judged apart (the open side read from the measured product, and the product’s case fed at the measured throughput, whose throughput is imposed by its feed while the chamber keeps up with it and held back when it does not), and one replay file of particle frames per point, with, as context that no verdict uses, what the source paper reports for its own simulation where it states it.',
      'La simulación de partículas (el método de elementos discretos del paquete crushdem) en la mandíbula de laboratorio en tres puntos de operación, junto a la medición y al balance poblacional con una configuración de laboratorio: nueve veredictos por punto contra bandas fijadas antes de las corridas, la alimentación de cada corrida (el nivel que mantuvo, la tasa a la que entregó el lote), lo que salió de la mandíbula por sobre las paredes y no es producto, la tasa que la cámara tomó junto a la que se le dio, la ley de la resistencia a la rodadura, dónde se fue la energía de cada corrida, dos calibraciones juzgadas aparte (el lado abierto leído del producto medido, y el caso del producto alimentado a la capacidad medida, cuya capacidad es impuesta por su alimentación mientras la cámara la siga y retenida si no), y un archivo de reproducción de cuadros de partículas por punto, con, como contexto que ningún veredicto usa, lo que el artículo fuente informa de su propia simulación donde lo declara.',
    ],
    missing: [
      'Partial: a run that did not complete is recorded as it stopped, with no window statistic, and the verdicts that need one are not compared. Missing: the particle view says not available yet with the reason, never a number from an older bake.',
      'Parcial: una corrida que no se completó se registra como se detuvo, sin estadístico de ventana, y los veredictos que lo necesitan no se comparan. Ausente: la vista de partículas dice aún no disponible con la razón, nunca un número de un precálculo anterior.',
    ],
  },
  {
    id: 'dem-history-match',
    version: '1.1.1',
    schema: 'chancadem.dem.history-match/v1',
    governs: [
      'The history matching of the laboratory-jaw particle simulation against the measured throughput and net power, read from the wave files of the study: the seven parameters and their ranges, the measurement of each feed, every calibration wave (each run with its ratios to the measurement, the region under each failed-run rule, the choke screen) and every held-out wave (each point with its ratios and whether it meets the held-out condition), and the verdict against the rules written before the runs: the box the region must reach, the held-out condition read per parameter set, the three kills with their evidence, and the result. Two documents carry it: the study of the seven parameters, and the study that adds the exponent of the size law of the fracture energy as an eighth, whose verdict adds a fourth kill (no single parameter set meets the held-out condition at both feeds) and the edge reading (the parameter sets that meet it all lie within 0.05 of the top of the exponent’s range, reported as at the edge of the physical range and not as an acceptance).',
      'El emparejamiento histórico de la simulación de partículas de la mandíbula de laboratorio con la capacidad y la potencia neta medidas, leído de los archivos de oleada del estudio: los siete parámetros y sus rangos, la medición de cada alimentación, cada oleada de calibración (cada corrida con sus razones a la medición, la región bajo cada regla de corridas fallidas, el filtro de atascos) y cada oleada reservada (cada punto con sus razones y si cumple la condición reservada), y el veredicto contra las reglas fijadas antes de las corridas: la caja que la región debe alcanzar, la condición reservada leída por conjunto de parámetros, las tres condiciones de descarte con su evidencia y el resultado. Dos documentos lo usan: el estudio de los siete parámetros, y el estudio que agrega como octavo el exponente de la ley de tamaño de la energía de fractura, cuyo veredicto agrega una cuarta condición de descarte (ningún conjunto de parámetros cumple la condición reservada en ambas alimentaciones) y la lectura del borde (los conjuntos que la cumplen están todos a menos de 0,05 del extremo superior del rango del exponente, informado como en el borde del rango físico y no como una aceptación).',
    ],
    missing: [
      'Missing: no view shows a history-matching number, never one from an older build; the size-law study’s document missing leaves the view with the seven-parameter study only. Pending: a wave file is absent, so the result says pending with the files and the clauses that need them are empty.',
      'Ausente: ninguna vista muestra un número del emparejamiento histórico, nunca uno de una versión anterior; sin el documento del estudio de la ley de tamaño la vista queda solo con el estudio de los siete parámetros. Pendiente: falta un archivo de oleada, así que el resultado dice pendiente con los archivos y las cláusulas que los necesitan quedan vacías.',
    ],
  },
  {
    id: 'dem-seed-replicates',
    version: '1.1.0',
    schema: 'chancadem.dem.seed-replicates/v1',
    governs: [
      'The replicates over seeds of wave 4 of the history matching with every run their readings rest on and those readings: per feed the variance between seeds and every point with its runs, the held-out condition on the mean, the calibration region read with and without the spread, the confirmation of the chosen points with new seeds, the runs of the confirmed points at the calibration feed, their runs at half the time step, what a stopped run only waited and the verdict.',
      'Las réplicas con distintas semillas de la oleada 4 del emparejamiento histórico, con todas las corridas en que se basan sus lecturas y esas lecturas: por alimentación la varianza entre semillas y cada punto con sus corridas, la condición reservada sobre el promedio, la región de calibración leída con y sin la dispersión, la confirmación de los puntos elegidos con semillas nuevas, las corridas de los puntos confirmados en la alimentación de calibración, sus corridas con la mitad del paso de tiempo, lo que una corrida detenida solo esperó y el veredicto.',
    ],
    missing: [
      'Missing: no view shows a number of the replicates, never one from an older build; every other document and view is unaffected. Pending: a replicate file, a calibration wave or the wave file of a feed with replicates is absent, so the result says pending with the files and the readings that need them are empty.',
      'Ausente: ninguna vista muestra un número de las réplicas, nunca uno de una versión anterior; los demás documentos y vistas no cambian. Pendiente: falta un archivo de réplicas, una oleada de calibración o el archivo de oleada de una alimentación con réplicas, así que el resultado dice pendiente con los archivos y las lecturas que los necesitan quedan vacías.',
    ],
  },
  {
    id: 'dem-drawn-chamber',
    version: '1.0.0',
    schema: 'chancadem.dem.drawn-chamber/v1',
    governs: [
      'The laboratory jaw in the chamber its paper draws: both chambers in section and where a rock of each feed is held, the measurement, every stored run with how it ended and whether it counts, the three feeds at each fitted friction against the acceptance box, where the energy of the corrected runs went and the least energy that two breakage laws ask for.',
      'La mandíbula de laboratorio en la cámara que su artículo dibuja: ambas cámaras en corte y dónde queda retenida una roca de cada alimentación, la medición, cada corrida guardada con cómo terminó y si cuenta, las tres alimentaciones en cada roce ajustado contra la caja de aceptación, dónde se fue la energía de las corridas corregidas y la energía mínima que piden dos leyes de quiebre.',
    ],
    missing: [
      'Missing: no view shows a number of these runs, never one from an older build; every other document and view is unaffected. Pending: a feed has fewer runs than the design, so its fitted friction says pending.',
      'Ausente: ninguna vista muestra un número de estas corridas, nunca uno de una versión anterior; los demás documentos y vistas no cambian. Pendiente: una alimentación tiene menos corridas que el diseño, así que su roce ajustado dice pendiente.',
    ],
  },
  {
    id: 'jaw-test',
    version: '1.0.0',
    schema: 'JSON Schema',
    governs: ['One laboratory jaw test with a varied feed: the mass of each feed and product class, the specific energy and the mixture.', 'Un ensayo de mandíbula de laboratorio con alimentación variada: la masa de cada clase de alimentación y de producto, la energía específica y la mezcla.'],
    missing: ['Missing: no table, the jaw study is not written and a stale one is removed. Partial: a rejected row or an absent published test; readiness lists the names and the study is not built (it takes all the published tests or none).', 'Ausente: sin tabla, el estudio de mandíbula no se escribe y uno anterior se elimina. Parcial: una fila rechazada o un ensayo publicado ausente; la disponibilidad lista los nombres y el estudio no se construye (toma todos los ensayos publicados o ninguno).'],
  },
  {
    id: 'jaw-tests-external',
    version: '1.0.0',
    schema: 'chancadem.jaw-tests-external/v1',
    governs: ['Stored predictions of a method the product does not run, with its weights, licence and protocol.', 'Predicciones guardadas de un método que el producto no ejecuta, con sus pesos, licencia y protocolo.'],
    missing: ['Missing: the file is absent, unreadable or of other tests; the study is built without the method and says why, never replaced by another.', 'Ausente: el archivo falta, no se lee o es de otros ensayos; el estudio se construye sin el método y dice por qué, nunca lo reemplaza otro.'],
  },
  {
    id: 'jaw-tests-study',
    version: '1.0.0',
    schema: 'chancadem.jaw-tests.study/v1',
    governs: ['The hold-out study of the open jaw tests: the tests, both protocols, every method\u2019s predictions and fold choices, the comparison and the rule written before any fit.', 'El estudio con ensayos dejados fuera de los ensayos de mandíbula abiertos: los ensayos, los dos protocolos, las predicciones de cada método y las elecciones de cada pliegue, la comparación y la regla escrita antes de cualquier ajuste.'],
    missing: ['Missing: the Benchmark section of the jaw tests says not available yet with the reason, never a number from an older bake. Partial: built without the stored predictions of a method, it says why. Stale: an engine version older than the product.', 'Ausente: la sección del Benchmark de los ensayos de mandíbula dice aún no disponible con la razón, nunca un número de un precálculo anterior. Parcial: construido sin las predicciones guardadas de un método, dice por qué. Desactualizado: una versión de motor anterior a la del producto.'],
  },
  {
    id: 'readiness',
    version: '1.0.1',
    schema: 'chancadem.readiness/v1',
    governs: ['What is real in a build, row by row, in one of six declared states.', 'Qué es real en una compilación, fila por fila, en uno de seis estados declarados.'],
    missing: ['The site build stops; if it cannot be loaded at run time the views keep working and each says readiness unknown.', 'La compilación del sitio se detiene; si no se puede cargar en ejecución las vistas siguen funcionando y cada una dice disponibilidad desconocida.'],
  },
  {
    id: 'api',
    version: '1.1.0',
    schema: 'OpenAPI',
    governs: ['The dormant read-only API, GET only.', 'La API inactiva de solo lectura, solo GET.'],
    missing: ['The API answers 503 with the declared state and never an empty body; the static readiness says missing while it is dormant.', 'La API responde 503 con el estado declarado y nunca un cuerpo vacío; la disponibilidad estática dice ausente mientras está inactiva.'],
  },
];

/** The ids and versions of the table, for the test that holds it to the catalog. */
export const CONTRACT_ROWS = ROWS.map((r) => ({ id: r.id, version: r.version }));
