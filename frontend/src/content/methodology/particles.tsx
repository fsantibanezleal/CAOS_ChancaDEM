// A topic of the Methodology: the discrete element method with particle-replacement breakage, run by the published package crushdem on
// the laboratory jaw crusher of Barrios et al., and its comparison with the measurement and with the population balance (catalog row
// dem-run). The equations and the constants of the methods are written here (they are the methods); every number of the case and of the
// result, the machine, the settings, the ore, the bands, the measured, simulated and predicted values and the verdicts, is read from the
// committed document dem/jaw-lab.json when the topic opens, never typed. The numbers are held to the document by demdata.test.ts.
import { BarChart, Callout, Cite, DocSection, Equation, Figure, formatNumber, useFormat, useShellLang } from '@fasl-work/caos-app-shell';
import type { Tone } from '@fasl-work/caos-app-shell';
import { loadDemRun, loadIndex, useArtifact } from '../../api/artifacts';
import type { DemRun } from '../../lib/contract.types';
import { ReadinessNote } from '../../readiness/ReadinessNote';
import { LIMIT_SENTENCE, rollingNote, runStatusText } from '../../views/demModel';
import { Ready, TableWrap } from '../benchmark/shared';
import { P, L, useT } from '../bi';
import { BASIS_TEXT, QUANTITIES, completingLimit, energyShareOfMeasured, errorBars, incompletePoints, injectedShare, throughputRatio, verdictCounts, windowOverlapShare, type DemPoint, type DemQuantity } from './demdata';

const QUANTITY_LABEL: Record<DemQuantity, { en: string; es: string }> = {
  throughput: { en: 'Throughput', es: 'Capacidad' },
  net_power: { en: 'Net power', es: 'Potencia neta' },
  reduction_ratio: { en: 'Reduction ratio', es: 'Razón de reducción' },
};
/** The effective modulus of the ore against steel of the paper's Table 3 [Pa] (the package's study, section 1): the one constant the page sets against the contact the document states. */
const TABLE3_E_STAR_PA = 2.63e8;
const QUANTITY_UNIT: Record<DemQuantity, string> = { throughput: 'kg/h', net_power: 'kW', reduction_ratio: '' };
const QUANTITY_DECIMALS: Record<DemQuantity, number> = { throughput: 0, net_power: 3, reduction_ratio: 2 };
const VERDICT_LABEL = {
  met: { en: 'met', es: 'cumple' },
  'not met': { en: 'not met', es: 'no cumple' },
  'not compared': { en: 'not compared', es: 'no comparado' },
} as const;
const VERDICT_TONE: Record<string, Tone | undefined> = { met: 'good', 'not met': 'bad' };

/** The route of the particle tab of the Validation group, with the base path of the build. */
export const PARTICLES_ROUTE = `${import.meta.env.BASE_URL}app?view=validation&sub=particles`;

export function ParticleJaw() {
  const t = useT();
  const doc = useArtifact(async (s) => loadDemRun(await loadIndex(s), s), []);
  return (
    <DocSection
      title={{ en: 'Particle simulation on the laboratory jaw', es: 'Simulación de partículas en la mandíbula de laboratorio' }}
      area="method"
      kind="classical"
      refs={['barrios2020', 'crushdem', 'cundall1979', 'tsuji1992', 'mindlin1949', 'tavares2021', 'cleary2015', 'delaney2015', 'quist2016', 'napiermunn1996', 'sastri1994', 'donovan2003', 'king2000', 'johansson2017val']}
    >
      <P
        en={<>The discrete element method is no longer a frontier this product only cites: it is a method the product runs, offline, and compares. The particles are simulated by the published package crushdem <Cite id="crushdem" />, a soft-sphere engine in the family that starts with Cundall and Strack <Cite id="cundall1979" />, on the laboratory jaw crusher of Barrios et al. <Cite id="barrios2020" />, an open-access machine for which the paper reports the throughput, the net power and the product size distribution of three narrow feed classes. Breakage is by particle replacement, the family of Cleary and Sinnott <Cite id="cleary2015" />: a sphere that meets its breakage criterion is removed and replaced by smaller spheres. The criterion and the progeny come from the single-particle breakage model of Tavares <Cite id="tavares2021" />, whose progeny law is the same t10 family that sizes the progeny of the population balance of the engine <Cite id="napiermunn1996" />, which makes the two descriptions comparable on one ore.</>}
        es={<>El método de elementos discretos ya no es una frontera que este producto solo cita: es un método que el producto corre, fuera de línea, y compara. Las partículas las simula el paquete publicado crushdem <Cite id="crushdem" />, un motor de esferas blandas de la familia que comienza con Cundall y Strack <Cite id="cundall1979" />, en la mandíbula de laboratorio de Barrios et al. <Cite id="barrios2020" />, una máquina de acceso abierto para la cual el artículo informa la capacidad, la potencia neta y la distribución de tamaños del producto de tres clases estrechas de alimento. La fractura es por reemplazo de partículas, la familia de Cleary y Sinnott <Cite id="cleary2015" />: una esfera que cumple su criterio de fractura se retira y se reemplaza por esferas menores. El criterio y la progenie salen del modelo de fractura de partícula individual de Tavares <Cite id="tavares2021" />, cuya ley de progenie es la misma familia t10 que dimensiona la progenie del balance poblacional del motor <Cite id="napiermunn1996" />, lo que hace comparables las dos descripciones sobre un mismo mineral.</>}
      />
      <Ready a={doc} wait={{ en: 'Loading the particle-simulation document', es: 'Cargando el documento de la simulación de partículas' }}>
        {(d) => <Setup d={d} />}
      </Ready>
      <P
        en={<>The contact between two spheres is a Hertz normal spring with the restitution damping fitted by Tsuji, Tanaka and Ishida <Cite id="tsuji1992" />, and a tangential spring that keeps its history, after Mindlin <Cite id="mindlin1949" />, capped by Coulomb sliding. The effective quantities are the usual ones: E* and G* the effective Young and shear moduli of the pair, R* the effective radius, m* the effective mass, delta the overlap, v_n and v_t the normal and tangential relative velocities of the contact points. The normal force is not clamped at zero, as in the published model, so that the measured restitution matches the target. The law is the same in every case; the stiffness it carries, E*, is the one the document states for the case, above.</>}
        es={<>El contacto entre dos esferas es un resorte normal de Hertz con el amortiguamiento de restitución ajustado por Tsuji, Tanaka e Ishida <Cite id="tsuji1992" />, y un resorte tangencial que guarda su historia, según Mindlin <Cite id="mindlin1949" />, limitado por el deslizamiento de Coulomb. Las cantidades efectivas son las usuales: E* y G* los módulos efectivos de Young y de corte del par, R* el radio efectivo, m* la masa efectiva, delta el solape, v_n y v_t las velocidades relativas normal y tangencial de los puntos de contacto. La fuerza normal no se trunca en cero, como en el modelo publicado, para que la restitución medida coincida con la objetivo. La ley es la misma en todos los casos; la rigidez que lleva, E*, es la que el documento declara para el caso, arriba.</>}
      />
      <Equation
        tex={String.raw`F_n = \tfrac{4}{3}\,E^{*}\sqrt{R^{*}}\;\delta^{3/2} + \eta_n v_n,\quad \eta_n = \alpha(e)\sqrt{m^{*}\,k_{nd}},\quad k_{nd} = \tfrac{4}{3}\,E^{*}\sqrt{R^{*}\delta}; \qquad k_t = 8\,G^{*}\sqrt{R^{*}\delta},\quad \mathbf F_t = -k_t\boldsymbol\xi - \eta_t \mathbf v_t,\quad |\mathbf F_t| \le \mu\,\max(F_n, 0)`}
        caption={t(
          'The contact law: the Hertz normal force with the Tsuji damping eta_n, where alpha(e) is the polynomial fit of the coefficient of restitution e, and the Mindlin tangential force with its history xi, damped by eta_t, capped by the Coulomb friction mu times the compressive normal force. Units: m, kg, s, N, Pa.',
          'La ley de contacto: la fuerza normal de Hertz con el amortiguamiento de Tsuji eta_n, donde alpha(e) es el ajuste polinomial del coeficiente de restitución e, y la fuerza tangencial de Mindlin con su historia xi, amortiguada por eta_t, limitada por la fricción de Coulomb mu por la fuerza normal de compresión. Unidades: m, kg, s, N, Pa.',
        )}
      />
      <P
        en={<>A contact also resists rolling. Its law is built as the tangential force is: a spring, a dashpot and a slider on the rolling displacement, the form of Luding <Cite id="luding2008" /> that Ai and others compare with the constant torque <Cite id="ai2011" />. Below its limit the couple holds the sphere where it is; at the limit it is a constant couple against the rolling. The constant torque that the runs published before this law used fails on a small loaded sphere: one time step of it changes the spin by more than the spin the sphere has, so the torque turns it round at every step and its mean is zero. The sphere then has no resistance to rolling, by an amount that depends on the time step.</>}
        es={<>Un contacto también resiste la rodadura. Su ley se construye como la fuerza tangencial: un resorte, un amortiguador y un deslizador sobre el desplazamiento de rodadura, la forma de Luding <Cite id="luding2008" /> que Ai y otros comparan con el torque constante <Cite id="ai2011" />. Bajo su límite el par retiene la esfera donde está; en el límite es un par constante contra la rodadura. El torque constante que usaban las corridas publicadas antes de esta ley falla en una esfera pequeña y cargada: un paso de tiempo cambia su giro en más de lo que gira, así que el torque lo invierte en cada paso y su media es cero. La esfera queda sin resistencia a la rodadura, en una medida que depende del paso de tiempo.</>}
      />
      <Equation
        tex={String.raw`\mathbf v_r = R^{*}(\boldsymbol\omega_i - \boldsymbol\omega_j)_{\perp \mathbf n},\quad \mathbf Q = -k_r\boldsymbol\xi_r - \eta_r\mathbf v_r,\quad |\mathbf Q| \le \mu_r\max(F_n,0),\quad \mathbf M_i = R^{*}\mathbf Q; \qquad k_r = \tfrac14 k_t,\quad \eta_r = \tfrac1{20}\eta_t`}
        caption={t(
          'The rolling resistance: v_r is the rolling velocity of the two spheres across the normal n, xi_r the displacement it adds up to, Q the force that opposes it, held by the spring k_r and the dashpot eta_r up to the rolling friction mu_r times the compressive normal force, and M_i the couple on sphere i. The two shares are the package’s choice, for the time step. Units: m, kg, s, N.',
          'La resistencia a la rodadura: v_r es la velocidad de rodadura de las dos esferas a través de la normal n, xi_r el desplazamiento que acumula, Q la fuerza que se le opone, sostenida por el resorte k_r y el amortiguador eta_r hasta la fricción de rodadura mu_r por la fuerza normal de compresión, y M_i el par sobre la esfera i. Las dos fracciones son una elección del paquete, por el paso de tiempo. Unidades: m, kg, s, N.',
        )}
      />
      <P
        en={<>Every run keeps the account of its energy. In each step a contact takes from the motion the work of its three forces, and the breaks, the spheres that leave and what the chamber still holds take the rest. The sum of what the plates gave, what they got back, gravity and the feed equals the sum of where it went to round-off, because the integrator moves the spheres with the mean of the two half-step velocities; the document is refused when it does not. The account says where the model spends the energy. It does not say where a rock does: a contact of the model gives its elastic work back as it unloads, and a rock keeps a part of it.</>}
        es={<>Cada corrida lleva el balance de su energía. En cada paso un contacto toma del movimiento el trabajo de sus tres fuerzas, y los quiebres, las esferas que salen y lo que la cámara aún retiene toman el resto. La suma de lo que dieron las placas, lo que recuperaron, la gravedad y la alimentación es igual a la suma de adónde se fue, salvo redondeo, porque el integrador mueve las esferas con la media de las dos velocidades de medio paso; el documento se rechaza cuando no lo es. El balance dice dónde gasta la energía el modelo. No dice dónde la gasta una roca: un contacto del modelo devuelve su trabajo elástico al descargarse y una roca conserva una parte.</>}
      />
      <Equation
        tex={String.raw`\Delta W_c = \bigl(F_n v_n - \mathbf F_t\cdot\mathbf v - \mathbf M\cdot\boldsymbol\omega\bigr)\Delta t; \qquad W_{\mathrm{plates}} + W_{\mathrm{gravity}} + W_{\mathrm{feed}} = E_{\mathrm{breaks}} + E_{\mathrm{sliding}} + E_{\mathrm{damping}} + E_{\mathrm{rolling}} + E_{\mathrm{left}} + E_{\mathrm{held}}`}
        caption={t(
          'The energy account: Delta W_c is the energy that one contact takes from the motion in a time step, with v_n and v the normal and the whole relative velocity of the two contact points and omega their relative spin; W_plates is what the plates gave less what they got back. Units: J.',
          'El balance de energía: Delta W_c es la energía que un contacto toma del movimiento en un paso de tiempo, con v_n y v la velocidad relativa normal y la completa de los dos puntos de contacto y omega su giro relativo; W_plates es lo que dieron las placas menos lo que recuperaron. Unidades: J.',
        )}
      />
      <P
        en={<>Breakage follows the single-particle model of Tavares <Cite id="tavares2021" />. The specific fracture energy E of a particle of size d, in J/kg, is distributed as an upper-truncated lognormal with median E50(d), which falls with the size through the parameters E_inf, d0 and phi. Each sphere draws one uniform number when it appears, which fixes its fracture energy. In a bed the loading event of a sphere is the compressive work of its contacts, summed while it keeps loading, divided by its mass. A sphere that is loaded below its fracture energy is damaged, its energy falling to E(1 - D) with D from an implicit equation that has one coefficient, gamma, and a sphere that reaches it breaks.</>}
        es={<>La fractura sigue el modelo de partícula individual de Tavares <Cite id="tavares2021" />. La energía específica de fractura E de una partícula de tamaño d, en J/kg, se distribuye como una lognormal truncada por arriba con mediana E50(d), que baja con el tamaño mediante los parámetros E_inf, d0 y phi. Cada esfera sortea un número uniforme al aparecer, que fija su energía de fractura. En un lecho el evento de carga de una esfera es el trabajo de compresión de sus contactos, sumado mientras sigue cargándose, dividido por su masa. Una esfera cargada bajo su energía de fractura se daña, y su energía baja a E(1 - D) con D de una ecuación implícita que tiene un coeficiente, gamma, y una esfera que la alcanza se rompe.</>}
      />
      <Equation
        tex={String.raw`P(E) = \tfrac12\!\left[1 + \operatorname{erf}\!\frac{\ln E^{*} - \ln E_{50}}{\sqrt{2\sigma^{2}}}\right],\ \ E^{*} = \frac{E_{\max}E}{E_{\max} - E},\qquad E_{50}(d) = E_\infty\!\left[1 + \left(\frac{d_0}{d}\right)^{\varphi}\right],\qquad E_{\mathrm{event}} = \frac{1}{m}\sum_{\text{contacts}}\int e\,F_n\,v_n\,dt`}
        caption={t(
          'The single-particle model: P(E) is the probability that a particle breaks at the specific energy E (J/kg), sigma^2 the variance of the logarithm of the fracture energy and E_max its truncation (infinite for the plain lognormal); E50(d) is the median at size d (m); E_event is the specific energy of one loading event of a sphere of mass m, with e = k_j/(k_i + k_j) the share of the work that goes to the sphere, k = Y/(1 - nu^2), over the contacts that compress it (v_n > 0).',
          'El modelo de partícula individual: P(E) es la probabilidad de que una partícula se rompa con la energía específica E (J/kg), sigma^2 la varianza del logaritmo de la energía de fractura y E_max su truncamiento (infinito para la lognormal simple); E50(d) es la mediana al tamaño d (m); E_event es la energía específica de un evento de carga de una esfera de masa m, con e = k_j/(k_i + k_j) la parte del trabajo que recibe la esfera, k = Y/(1 - nu^2), sobre los contactos que la comprimen (v_n > 0).',
        )}
      />
      <P
        en={<>When a sphere breaks it is replaced. The progeny are sized by the t10 family: t10 follows the exponential law of the fragment model, in percent, and the other points of the cumulative curve, t_n, the mass passing 1/n of the parent size, follow from t10 through the regularised incomplete beta function with the tabulated exponents of Tavares <Cite id="tavares2021" />. The parent is removed and its progeny are written into free slots with its velocity and spin, so momentum is conserved and the kinetic energy can only fall. The mass below the smallest sphere that the run keeps is not a particle: it leaves as fines and is counted in the finest class of the product. The mass balance closes to round-off, and the Hertz energy that the placement of the progeny leaves in their overlaps, the energy the replacement injects, is bounded to a fraction of the energy the parent absorbed. Two rules, which the package adds to this replacement and which the case of the document uses, answer what a crusher imposes, a displacement. The first lets the pieces of a sphere broken between plates, or in a packed bed, keep the load the parent held towards the walls and the spheres around it, never more: without it the pieces cannot be placed without overlap in the gap, the replacement is refused service after service and the sphere stays whole while the plate closes on it; only the energy the pieces hold in excess of what the parent held counts as injected. The second is a failure overlap: a sphere pressed to the largest overlap that any of the single-particle tests of the paper survived breaks at the next service whatever its drawn fracture energy, because a lognormal without an upper end draws some spheres far stronger than the median, and a closing gap presses them without breaking them whatever the stiffness of the contact.</>}
        es={<>Cuando una esfera se rompe se reemplaza. La progenie se dimensiona con la familia t10: t10 sigue la ley exponencial del modelo de fragmentos, en porcentaje, y los demás puntos de la curva acumulada, t_n, la masa que pasa 1/n del tamaño del padre, salen de t10 mediante la función beta incompleta regularizada con los exponentes tabulados por Tavares <Cite id="tavares2021" />. El padre se retira y su progenie se escribe en espacios libres con su velocidad y su giro, de modo que se conserva el momento y la energía cinética solo puede bajar. La masa bajo la esfera más pequeña que la corrida conserva no es una partícula: sale como finos y se cuenta en la clase más fina del producto. El balance de masa cierra hasta el error de redondeo, y la energía de Hertz que la colocación de la progenie deja en sus solapes, la energía que inyecta el reemplazo, está acotada a una fracción de la energía que absorbió el padre. Dos reglas, que el paquete agrega a este reemplazo y que usa el caso del documento, responden a lo que impone un chancador, un desplazamiento. La primera deja que las piezas de una esfera rota entre placas, o en un lecho compacto, conserven la carga que el padre sostenía hacia las paredes y las esferas que lo rodeaban, nunca más: sin ella las piezas no se pueden colocar sin solape en la abertura, el reemplazo se rechaza servicio tras servicio y la esfera sigue entera mientras la placa se cierra sobre ella; solo la energía que las piezas sostienen por sobre la del padre cuenta como inyectada. La segunda es un solape de falla: una esfera presionada hasta el mayor solape que resistió cualquiera de los ensayos de partícula individual del artículo se rompe en el siguiente servicio sea cual sea su energía de fractura sorteada, porque una lognormal sin extremo superior sortea algunas esferas mucho más fuertes que la mediana, y una abertura que se cierra las presiona sin romperlas sea cual sea la rigidez del contacto.</>}
      />
      <Equation
        tex={String.raw`t_{10} = A\left[1 - \exp\!\left(-\,b'\,\frac{e\,E_k}{E_{50b}}\right)\right],\qquad t_n = 100\; I_{t_{10}/100}\!\left(\alpha_n,\ \beta_n\right),\qquad m_{\text{parent}} = \sum_k m_{\text{progeny},k} + m_{\text{fines}}`}
        caption={t(
          'The progeny law and the replacement: t10 in percent from the maximum A of one event, the dimensionless b-prime and the specific energy E_k available in the event, over the median fracture energy E_50b of the particles that broke (taken as E50 of the parent); t_n from the regularised incomplete beta function I with the exponents alpha_n and beta_n of Tavares; the replacement conserves the mass of the parent.',
          'La ley de progenie y el reemplazo: t10 en porcentaje a partir del máximo A de un evento, el b-prima sin dimensión y la energía específica E_k disponible en el evento, sobre la energía de fractura mediana E_50b de las partículas que se rompieron (tomada como E50 del padre); t_n a partir de la función beta incompleta regularizada I con los exponentes alpha_n y beta_n de Tavares; el reemplazo conserva la masa del padre.',
        )}
      />
      <Ready a={doc} wait={{ en: 'Loading the ore of the particle simulation', es: 'Cargando el mineral de la simulación de partículas' }}>
        {(d) => <OreAndProtocol d={d} />}
      </Ready>
      <P
        en={<>The population balance predicts the same three points with the engine of the product and a laboratory preset, with no parameter fitted to the throughput, the power or the product of this jaw. The throughput is the jaw capacity model of Sastri <Cite id="sastri1994" />, a closed form in the geometry, the speed, the size of the feed and the density, written below with the paper&apos;s equation numbers. The product is the engine&apos;s own: the classification, with the Whiten solve, applied to a narrow feed class, and the breakage matrix from the t10 law. The classification parameters are a first estimate of the literature, K1 equal to the closed side, K2 equal to the open side and K3 about 2.3 (section 2.1.3 of Donovan <Cite id="donovan2003" />). The only published ranges are those King gives for Symons cone crushers <Cite id="king2000" />, used here for a laboratory jaw for want of published jaw values: the eight corners of the intervals of the three parameters form a band around the first estimate, a sensitivity to cone-crusher ranges and never the published uncertainty of a jaw.</>}
        es={<>El balance poblacional predice los mismos tres puntos con el motor del producto y una configuración de laboratorio, sin ningún parámetro ajustado a la capacidad, la potencia ni el producto de esta mandíbula. La capacidad es el modelo de capacidad de mandíbulas de Sastri <Cite id="sastri1994" />, una forma cerrada en la geometría, la velocidad, el tamaño del alimento y la densidad, escrita abajo con los números de ecuación del artículo. El producto es el propio del motor: la clasificación, con la solución de Whiten, aplicada a una clase estrecha de alimento, y la matriz de fractura desde la ley t10. Los parámetros de clasificación son una primera estimación de la literatura, K1 igual al lado cerrado, K2 igual al lado abierto y K3 cerca de 2,3 (sección 2.1.3 de Donovan <Cite id="donovan2003" />). Los únicos rangos publicados son los que King da para chancadores de cono Symons <Cite id="king2000" />, usados aquí para una mandíbula de laboratorio a falta de valores publicados para mandíbulas: las ocho esquinas de los intervalos de los tres parámetros forman una banda alrededor de la primera estimación, una sensibilidad a rangos de chancadores de cono y nunca la incertidumbre publicada de una mandíbula.</>}
      />
      <Equation
        tex={String.raw`a = \frac{D\,T}{G - (S+T)}\ \ (N < N_c),\quad V_h = 60\,N\,w\left(S + \tfrac{T}{2}\right)a,\quad N_c = 66.4\left[\frac{G - (S+T)}{D\,T}\right]^{1/2},\quad W = V_h\,K_1 K_2 K_3\,d`}
        caption={t(
          'The jaw capacity model of Sastri (equations 2, 5, 8 and 9 of the paper): G the gape, w the width, S the closed-side setting, T the throw, D the depth between the jaws, all in metres; N the speed in strokes per minute and N_c the critical speed below which the capacity rises with the speed; V_h the volumetric capacity in m3/h; d the true density in t/m3; W the capacity in t/h.',
          'El modelo de capacidad de mandíbulas de Sastri (ecuaciones 2, 5, 8 y 9 del artículo): G la abertura de entrada, w el ancho, S el lado cerrado, T la carrera, D la profundidad entre las mandíbulas, todo en metros; N la velocidad en golpes por minuto y N_c la velocidad crítica bajo la cual la capacidad sube con la velocidad; V_h la capacidad volumétrica en m3/h; d la densidad verdadera en t/m3; W la capacidad en t/h.',
        )}
      />
      <Equation
        tex={String.raw`K_1 = 0.85 - \left(\frac{F_{av}}{G}\right)^{2.5},\qquad K_2 = 1.92\times 10^{-6.5\,T/G},\qquad D = 3.25\,G^{1.15}\ \ (G \le 0.25\ \mathrm{m}),\qquad \frac{E_{\mathrm{Bond}}}{W_i} = 10\left(\frac{1}{\sqrt{P_{80}}} - \frac{1}{\sqrt{F_{80}}}\right)`}
        caption={t(
          'The factors of the capacity (equations 10 to 12 of the paper): F_av the mean size of the feed class, K1 its feed factor and K2 its throw factor, here the capacity factors of Sastri and not the classification parameters of the Whiten model; K3 = 1.0 for a harder material. The last term is Bond’s energy per unit of work index, with P80 and F80 in micrometres, the form of the engine at a work index of one.',
          'Los factores de la capacidad (ecuaciones 10 a 12 del artículo): F_av el tamaño medio de la clase de alimento, K1 su factor de alimento y K2 su factor de carrera, aquí los factores de capacidad de Sastri y no los parámetros de clasificación del modelo de Whiten; K3 = 1,0 para un material más duro. El último término es la energía de Bond por unidad de índice de trabajo, con P80 y F80 en micrómetros, la forma del motor con un índice de trabajo igual a uno.',
        )}
      />
      <Ready a={doc} wait={{ en: 'Loading the population balance', es: 'Cargando el balance poblacional' }}>
        {(d) => <Preset d={d} />}
      </Ready>
      <Ready a={doc} wait={{ en: 'Loading the comparison', es: 'Cargando la comparación' }}>
        {(d) => <Result d={d} />}
      </Ready>
      <Callout variant="honest" title={t('What this topic does not claim', 'Lo que este tema no afirma')}>
        <P
          en={<>It does not claim that the particle simulation as crushdem implements it reproduces this jaw: what the document records at each point, met or not met, is the result, and the numbers below are the document&apos;s, not a reading of ours. That is a result about this implementation and not a refutation of the published study: the paper&apos;s own simulation agreed with its measurements (0.32 kW simulated against 0.34 kW measured for the 63/52 mm feed, and the change of throughput with the feed size well described) <Cite id="barrios2020" />, but it breaks a particle at a threshold force and replaces it with a fixed progeny set, whereas crushdem uses the energy-based model of Tavares with an ore derived from the paper&apos;s single-particle tests, and runs with the contact of the paper&apos;s single-particle curve. It does not claim a calibration of the product&apos;s case: the ore is derived from the single-particle tests of the paper and nothing in the ore, the preset or the settings of that case was adjusted to the throughput, the power or the product of the jaw. The one calibration is the second case, which reads the open side from the measured product, is named as one wherever it appears and is judged apart. It claims no accuracy beyond one seed, one realisation of each run, and no uncertainty across seeds. It is not bonded particles, nor polyhedra, nor wear, and it is not a cone crusher or the industrial machine of the rest of the App: the HP500 calibration and the leave-one-survey-out validation of the other topics stay where they were. The comparison is a test of the method on a machine with a measurement, in the way that Johansson et al. validate a simulation against laboratory experiments <Cite id="johansson2017val" />, and an industrial step of the method <Cite id="delaney2015" /> <Cite id="quist2016" /> is not run.</>}
          es={<>No afirma que la simulación de partículas tal como la implementa crushdem reproduzca esta mandíbula: lo que el documento registra en cada punto, cumple o no cumple, es el resultado, y las cifras siguientes son las del documento, no una lectura nuestra. Es un resultado sobre esta implementación y no una refutación del estudio publicado: la simulación del propio artículo coincidió con sus mediciones (0,32 kW simulados contra 0,34 kW medidos para el alimento 63/52 mm, y el cambio de la capacidad con el tamaño de alimento bien descrito) <Cite id="barrios2020" />, pero rompe una partícula en una fuerza umbral y la reemplaza por un conjunto fijo de progenie, mientras que crushdem usa el modelo energético de Tavares con un mineral derivado de los ensayos de partícula individual del artículo, y corre con el contacto de la curva de partícula individual del artículo. No afirma una calibración del caso del producto: el mineral se deriva de los ensayos de partícula individual del artículo y nada del mineral, de la configuración ni de los ajustes de ese caso se adaptó a la capacidad, la potencia ni el producto de la mandíbula. La única calibración es el segundo caso, que lee el lado abierto del producto medido, se nombra como tal donde aparece y se juzga aparte. No reclama precisión más allá de una semilla, una realización de cada corrida, y ninguna incertidumbre entre semillas. No son partículas ligadas, ni poliedros, ni desgaste, y no es un chancador de cono ni la máquina industrial del resto de la App: la calibración del HP500 y la validación dejando un muestreo afuera de los otros temas quedan donde estaban. La comparación es una prueba del método en una máquina con medición, como Johansson et al. validan una simulación contra experimentos de laboratorio <Cite id="johansson2017val" />, y un paso industrial del método <Cite id="delaney2015" /> <Cite id="quist2016" /> no se corre.</>}
        />
        <Ready a={doc} wait={{ en: 'Loading what the simulation does not reproduce', es: 'Cargando lo que la simulación no reproduce' }}>
          {(d) => <NotReproduced d={d} />}
        </Ready>
      </Callout>
    </DocSection>
  );
}

/** The case and the package: what is simulated, read from the document. */
function Setup({ d }: { d: DemRun }) {
  const f = useFormat();
  const i0 = { decimals: 0 } as const;
  const i1 = { decimals: 1 } as const;
  const lang = useShellLang();
  const classes = d.points.map((p) => p.feed_class).join(', ');
  const s = d.settings;
  const m = d.model;
  const c2 = d.second_case;
  const c3 = d.third_case;
  const stiffer = m.contact.e_star_ore_steel_pa / TABLE3_E_STAR_PA;
  const names = (qs: readonly DemQuantity[]) => {
    const w = qs.map((q) => QUANTITY_LABEL[q][lang].toLowerCase());
    return w.length < 2 ? w.join('') : `${w.slice(0, -1).join(', ')} ${lang === 'es' ? 'y' : 'and'} ${w[w.length - 1]}`;
  };
  return (
    <>
      <P
        en={<>The document is baked offline by <code>data-pipeline/run.py dem</code> with {d.package.name} {d.package.version} on its {d.package.backend} CPU backend and the seed {d.seed}. The machine is the {d.machine.name}: a feed opening of {f(d.machine.width_mm, i0)} by {f(d.machine.gape_mm, i0)} mm, a closed side of {f(s.css_mm, i1)} mm, in the product&apos;s case an open side of {f(s.oss_mm, i1)} mm (the closed side plus the throw of {f(d.machine.throw_mm, i0)} mm), a swing jaw at {f(s.frequency_hz, i1)} Hz ({f(s.speed_rpm, i0)} strokes per minute). Each run crushes a batch of {f(s.batch_kg, i1)} kg of one narrow feed class, {classes} mm, the three classes of the paper that carry a measured throughput, net power and product. The case is written to <a href={PARTICLES_ROUTE}>the Particle simulation tab</a> of the Validation group of the App, which replays the particles of each point in the section of the jaw with the swing plate moving, and draws the three sides on shared axes.</>}
        es={<>El documento se genera fuera de línea con <code>data-pipeline/run.py dem</code> con {d.package.name} {d.package.version} en su motor de CPU {d.package.backend} y la semilla {d.seed}. La máquina es la {d.machine.name}: una abertura de entrada de {f(d.machine.width_mm, i0)} por {f(d.machine.gape_mm, i0)} mm, un lado cerrado de {f(s.css_mm, i1)} mm, en el caso del producto un lado abierto de {f(s.oss_mm, i1)} mm (el lado cerrado más la carrera de {f(d.machine.throw_mm, i0)} mm), una mandíbula móvil a {f(s.frequency_hz, i1)} Hz ({f(s.speed_rpm, i0)} golpes por minuto). Cada corrida chanca un lote de {f(s.batch_kg, i1)} kg de una clase estrecha de alimento, {classes} mm, las tres clases del artículo que tienen capacidad, potencia neta y producto medidos. El caso se muestra en <a href={PARTICLES_ROUTE}>la pestaña Simulación de partículas</a> del grupo Validación de la App, que reproduce las partículas de cada punto en el corte de la mandíbula con la placa móvil en movimiento, y dibuja los tres lados en ejes compartidos.</>}
      />
      <P
        en={<>The document runs three cases of the model, all named settings of the package. The product&apos;s case has the contact of the paper&apos;s own single-particle curve (Fig. 6a), the stiffness of the paper&apos;s calibrated sphere: an effective modulus of {f(m.contact.e_star_ore_steel_pa / 1e9, { decimals: 2 })} GPa against steel and {f(m.contact.e_star_ore_ore_pa / 1e9, { decimals: 2 })} GPa between two spheres of the ore, about {f(stiffer, i0)} times the effective modulus of the paper&apos;s tabulated properties, which the paper&apos;s own curve contradicts. The pieces of a broken sphere keep the load their parent held (a fraction of {f(m.retained_load_fraction, i1)}), a sphere breaks at the failure overlap of {f(m.failure_overlap.value, { decimals: 3 })} of its radius (the largest overlap that any of the {f(m.failure_overlap.n_tests, i0)} single-particle tests survived, mapped with this contact), the throw is {f(m.throw_mm, i0)} mm and the nip angle {f(m.nip_angle_deg, i0)} degrees (assumed: the paper prints none, and its drawing of the machine shows the plates about 32 to 35 degrees apart, so the simulated chamber is narrower in angle than the drawn one). None of it reads a result of the jaw. The second case is a calibration, named as one: it reads the open side from the largest sieve with product in the measured product ({f(c2.observation.sieve_mm, i1)} mm, Fig. 7a), an open side of {f(c2.model.open_side_mm, i1)} mm and a throw of {f(c2.model.throw_mm, i1)} mm, and changes nothing else. It reads one observation of the jaw, so its {names(c2.held_out)} are held out, its {names(c2.informed)} is not, and its decisions are counted apart from those of the product&apos;s case. The third case is a calibration too, named as one: the product&apos;s case with its batch released at the measured throughput of each feed class ({c3.rate_source}). Its throughput is then set by its feed and is not a prediction, so its throughput verdict is imposed, never met or not met; its {names(c3.held_out)}, which no setting of it reads, are held out, and its decisions are counted apart from those of the other two cases.</>}
        es={<>El documento corre tres casos del modelo, todos ajustes con nombre del paquete. El caso del producto tiene el contacto de la propia curva de partícula individual del artículo (Fig. 6a), la rigidez de la esfera calibrada del artículo: un módulo efectivo de {f(m.contact.e_star_ore_steel_pa / 1e9, { decimals: 2 })} GPa contra acero y de {f(m.contact.e_star_ore_ore_pa / 1e9, { decimals: 2 })} GPa entre dos esferas del mineral, unas {f(stiffer, i0)} veces el módulo efectivo de las propiedades tabuladas del artículo, que la propia curva del artículo contradice. Las piezas de una esfera rota conservan la carga que sostenía su padre (una fracción de {f(m.retained_load_fraction, i1)}), una esfera se rompe en el solape de falla de {f(m.failure_overlap.value, { decimals: 3 })} de su radio (el mayor solape que resistió cualquiera de los {f(m.failure_overlap.n_tests, i0)} ensayos de partícula individual, transformado con este contacto), la carrera es de {f(m.throw_mm, i0)} mm y el ángulo de mordida de {f(m.nip_angle_deg, i0)} grados (supuesto: el artículo no imprime ninguno, y su dibujo de la máquina muestra las placas separadas unos 32 a 35 grados, así que la cámara simulada es más cerrada en ángulo que la dibujada). Nada de esto lee un resultado de la mandíbula. El segundo caso es una calibración, nombrada como tal: lee el lado abierto del mayor tamiz con producto en el producto medido ({f(c2.observation.sieve_mm, i1)} mm, Fig. 7a), un lado abierto de {f(c2.model.open_side_mm, i1)} mm y una carrera de {f(c2.model.throw_mm, i1)} mm, y no cambia nada más. Lee una observación de la mandíbula, así que su {names(c2.held_out)} quedan reservadas, su {names(c2.informed)} no, y sus decisiones se cuentan aparte de las del caso del producto. El tercer caso es también una calibración, nombrada como tal: el caso del producto con su lote liberado a la capacidad medida de cada clase de alimento ({c3.rate_source}). Su capacidad queda entonces fijada por su alimentación y no es una predicción, así que su veredicto de capacidad es impuesto, nunca cumple ni no cumple; su {names(c3.held_out)}, que ningún ajuste suyo lee, quedan reservadas, y sus decisiones se cuentan aparte de las de los otros dos casos.</>}
      />
      <ReadinessNote ids={['dem-run']} />
    </>
  );
}

/** The ore derived from the paper's single-particle tests, with the run protocol, read from the document. */
function OreAndProtocol({ d }: { d: DemRun }) {
  const t = useT();
  const f = useFormat();
  const lang = useShellLang();
  const i0 = { decimals: 0 } as const;
  const o = d.ore;
  const s = d.settings;
  const fm = d.model;
  const level = d.points.map((p) => p.simulation.feed.level_height_mm).find((h): h is number => h !== null) ?? null;
  const full = fm.feed_level === 1;
  const feedText =
    fm.feed === 'by_level' && fm.feed_level !== null
      ? {
          en: `It is fed by level: the feed admits nothing while any sphere in use reaches above ${level === null ? 'its level' : `${f(level, { decimals: 1 })} mm over the discharge opening`}, ${full ? 'the top of the plates, so the chamber is kept full to its feed opening' : `${f(fm.feed_level, { percent: true, decimals: 0 })} of the height of the plates`}, and what it admits is one layer of spheres, so no column of the batch stands over the opening, where spheres only a few of their sizes across can arch.`,
          es: `Se alimenta por nivel: la alimentación no admite nada mientras alguna esfera en uso llegue por encima de ${level === null ? 'su nivel' : `${f(level, { decimals: 1 })} mm sobre la abertura de descarga`}, ${full ? 'el borde superior de las placas, de modo que la cámara se mantiene llena hasta su abertura de entrada' : `${f(fm.feed_level, { percent: true, decimals: 0 })} de la altura de las placas`}, y lo que admite es una capa de esferas, de modo que ninguna columna del lote se levanta sobre la abertura, donde esferas de solo unos pocos tamaños de ancho pueden formar un arco.`,
        }
      : { en: 'The whole batch is offered at once in the channel above the plates.', es: 'El lote completo se ofrece de una vez en el canal sobre las placas.' };
  const rows: { key: string; en: string; es: string; value: string; unit: string; basis: { en: string; es: string } }[] = [
    { key: 'rho', en: 'Density', es: 'Densidad', value: f(o.density_kg_m3, { decimals: 0 }), unit: 'kg/m3', basis: { en: 'Table 3 of the paper', es: 'Tabla 3 del artículo' } },
    { key: 'einf', en: 'E_inf', es: 'E_inf', value: f(o.e_inf_j_kg, { decimals: 2 }), unit: 'J/kg', basis: { en: 'fitted to the two coarse single-particle classes of the paper', es: 'ajustado a las dos clases gruesas de partícula individual del artículo' } },
    { key: 'd0', en: 'd0', es: 'd0', value: f(o.d0_mm, { decimals: 1 }), unit: 'mm', basis: { en: 'same fit', es: 'el mismo ajuste' } },
    { key: 'phi', en: 'phi', es: 'phi', value: f(o.phi, { decimals: 2 }), unit: '', basis: { en: 'assumed: the value of a gneiss in Tavares', es: 'supuesto: el valor de un gneis en Tavares' } },
    { key: 'var', en: 'sigma^2', es: 'sigma^2', value: f(o.variance, { decimals: 1 }), unit: '', basis: { en: 'assumed: the data give a larger value, limited to the top of the range of Tavares', es: 'supuesto: los datos dan un valor mayor, limitado al extremo superior del rango de Tavares' } },
    { key: 'gamma', en: 'gamma', es: 'gamma', value: f(o.gamma, { decimals: 1 }), unit: '', basis: { en: 'assumed: the paper has no damage law', es: 'supuesto: el artículo no tiene ley de daño' } },
    { key: 'a', en: 'A', es: 'A', value: f(o.a_max_percent, { decimals: 1 }), unit: '%', basis: { en: 'assumed: the gneiss row of Tavares', es: 'supuesto: la fila del gneis de Tavares' } },
    { key: 'b', en: "b'", es: "b'", value: f(o.b_prime, { decimals: 3 }), unit: '', basis: { en: 'assumed: the same row', es: 'supuesto: la misma fila' } },
  ];
  return (
    <>
      <P
        en={<>The ore is derived, not calibrated to the jaw. The paper gives no breakage parameter of its ore: it breaks spheres by a force threshold calibrated on single-particle compression, with a fixed progeny set. The sample median of the breakage force of each of the 30 particles of a size class, digitised from the paper&apos;s figure, is mapped to the energy that a sphere holds between two steel plates in the contact the run uses, the stiffness of the paper&apos;s single-particle curve, so the ore and the contact agree; E_inf and d0 are fitted to the two coarse classes, and the finest class is left out with its misfit reported in the document. The parameters that the paper does not give are the values of one rock of the literature <Cite id="tavares2021" />, written as assumptions. Nothing in the table below was read from the jaw&apos;s throughput, power or product, and no ore property was tuned to reach a band. The choices of the derivation (the exponent of the size effect fixed, the finest class left out, the sample median of each class) are stated in the document&apos;s derivation field. The package&apos;s validation document says when each was made: the exponent was fixed and the finest class left out after a first trial run showed the free fit unusable, before any jaw run of its record, and the sample median replaced the lognormal median from the paper&apos;s text after earlier jaw runs of the package and their result were known; the ore with the other statistic was not run. The three changes of the model were made after the jaw results of the previous release were known, as the package&apos;s study discloses, each from the paper&apos;s single-particle data or from a statement of the model and none selected by its effect on the jaw.</>}
        es={<>El mineral se deriva, no se calibra a la mandíbula. El artículo no da ningún parámetro de fractura de su mineral: rompe esferas con un umbral de fuerza calibrado en compresión de partícula individual, con un conjunto fijo de progenie. La mediana muestral de la fuerza de fractura de cada una de las 30 partículas de una clase de tamaño, digitalizada de la figura del artículo, se transforma en la energía que una esfera retiene entre dos placas de acero en el contacto que usa la corrida, la rigidez de la curva de partícula individual del artículo, de modo que el mineral y el contacto concuerdan; E_inf y d0 se ajustan a las dos clases gruesas, y la clase más fina se deja fuera con su desajuste informado en el documento. Los parámetros que el artículo no da son los valores de una roca de la literatura <Cite id="tavares2021" />, escritos como supuestos. Nada de la tabla siguiente se leyó de la capacidad, la potencia ni el producto de la mandíbula, y ninguna propiedad del mineral se ajustó para alcanzar una banda. Las decisiones de la derivación (el exponente del efecto de tamaño fijo, la clase más fina fuera, la mediana muestral de cada clase) están declaradas en el campo de derivación del documento. El documento de validación del paquete dice cuándo se tomó cada una: el exponente se fijó y la clase más fina se dejó fuera después de que una primera corrida de prueba mostró que el ajuste libre no servía, antes de cualquier corrida de mandíbula de su registro, y la mediana muestral reemplazó a la mediana lognormal a partir del texto del artículo después de conocerse corridas anteriores de mandíbula del paquete y su resultado; el mineral con el otro estadístico no se corrió. Los tres cambios del modelo se hicieron después de conocer los resultados en la mandíbula de la versión anterior, como lo declara el estudio del paquete, cada uno a partir de los datos de partícula individual del artículo o de un enunciado del modelo y ninguno elegido por su efecto en la mandíbula.</>}
      />
      <TableWrap>
        <table className="caos-table" data-state="ready" data-dem="ore">
          <caption>{t('The ore of the particle simulation, as the document records it, with the basis of each value.', 'El mineral de la simulación de partículas, como lo registra el documento, con el fundamento de cada valor.')}</caption>
          <thead>
            <tr>
              <th className="caos-col-text">{t('Parameter', 'Parámetro')}</th>
              <th>{t('Value', 'Valor')}</th>
              <th className="caos-col-text">{t('Unit', 'Unidad')}</th>
              <th className="caos-col-text">{t('Basis', 'Fundamento')}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.key}>
                <td className="caos-col-text">{lang === 'es' ? r.es : r.en}</td>
                <td>{r.value}</td>
                <td className="caos-col-text">{r.unit}</td>
                <td className="caos-col-text">{r.basis[lang]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </TableWrap>
      <P
        en={<>The run is a batch. {feedText.en} The spheres are whole in the feed class, the time step is a fraction of the Rayleigh limit of the smallest sphere, and the smallest sphere kept is {f(s.minimum_sphere_mm, { decimals: 1 })} mm. A run is stopped when an overlap exceeds a fraction of the smaller radius of the pair, the stop rule of the package; in this version it has {s.overlap_ladder.length === 1 ? `one limit, ${f(s.overlap_ladder[0], { decimals: 1 })}` : `the limits ${s.overlap_ladder.map((v) => f(v, { decimals: 1 })).join(' and ')}, tried in order`}, so no run is repeated at a relaxed limit. A run may also end stalled, when no mass has passed for {f(s.stall_strokes, i0)} strokes, or at the limit of {f(s.max_strokes, i0)} strokes. A run that does not complete is recorded as it stopped, with the stroke and the mass it had passed, never repaired, and it has no window statistic and no decision. The steady window runs from the stroke at which a quarter of the product mass has passed to the one at which three quarters have; the throughput is the mass passed over the window&apos;s time, the net power the mean over the window of the power that the swing plate delivers to the bed (the force of the contacts on the plate times its velocity), and a standard error that takes the lag-1 autocorrelation of the strokes into account is recorded with each. The product is the mass passing the sieves of the document, with the breakage fines in the finest class.</>}
        es={<>La corrida es un lote. {feedText.es} Las esferas entran enteras en la clase de alimento, el paso de tiempo es una fracción del límite de Rayleigh de la esfera más pequeña, y la esfera más pequeña que se conserva es de {f(s.minimum_sphere_mm, { decimals: 1 })} mm. Una corrida se detiene cuando un solape supera una fracción del radio menor del par, la regla de parada del paquete; en esta versión tiene {s.overlap_ladder.length === 1 ? `un límite, ${f(s.overlap_ladder[0], { decimals: 1 })}` : `los límites ${s.overlap_ladder.map((v) => f(v, { decimals: 1 })).join(' y ')}, probados en orden`}, de modo que ninguna corrida se repite con un límite relajado. Una corrida puede también terminar estancada, cuando no ha pasado masa en {f(s.stall_strokes, i0)} golpes, o en el límite de {f(s.max_strokes, i0)} golpes. Una corrida que no se completa se registra tal como se detuvo, con el golpe y la masa que había pasado, nunca se repara, y no tiene estadístico de ventana ni decisión. La ventana estacionaria va desde el golpe en que ha pasado un cuarto de la masa del producto hasta aquel en que han pasado tres cuartos; la capacidad es la masa que pasó sobre el tiempo de la ventana, la potencia neta el promedio en la ventana de la potencia que la placa móvil entrega al lecho (la fuerza de los contactos sobre la placa por su velocidad), y con cada una se registra un error estándar que considera la autocorrelación de rezago 1 de los golpes. El producto es la masa que pasa por los tamices del documento, con los finos de fractura en la clase más fina.</>}
      />
    </>
  );
}

/** The laboratory preset and the measured side, read from the document. */
function Preset({ d }: { d: DemRun }) {
  const t = useT();
  const f = useFormat();
  const lang = useShellLang();
  const pr = d.preset;
  const r1 = (v: number[]) => `${f(v[0], { decimals: 2 })} ${lang === 'es' ? 'a' : 'to'} ${f(v[1], { decimals: 2 })}`;
  return (
    <>
      <P
        en={<>The preset is K1 = {f(pr.k1_over_css, { decimals: 1 })} times the closed side, K2 the open side and K3 = {f(pr.k3, { decimals: 1 })}, with the material factor of the capacity {f(pr.material_factor, { decimals: 1 })}. The ranges of King for Symons cone crushers that make the band are {r1(pr.k1_over_css_range)} for K1 over the closed side, {r1(pr.k2_over_css_range)} for K2 over the closed side and {r1(pr.k3_range)} for K3. The ore enters the population balance through one relation, the exponents of the two published t10 laws set equal: A times b is 3600 A b&apos; over E50 (A b in percent per kWh/t, E50 in J/kg), the algebra of the product and not a published conversion, and with it b depends on the size through E50, where the engine holds it constant. The energy per breakage event of the population balance is the engine&apos;s own rule, E_cs = 0.033 times the throw in mm times the speed in rpm over 350, in kWh/t, written for the plant machines and applied unchanged here (it gives {f(d.points[0].population_balance.specific_energy_kwh_t, { decimals: 3 })} kWh/t at this throw and speed). The population balance predicts no power: no work index, A, b or fracture energy of the ore is published, so only Bond&apos;s energy per unit of work index is returned, and the work index that the measured energy implies is in the table below as a number to read, not as a prediction.</>}
        es={<>La configuración es K1 = {f(pr.k1_over_css, { decimals: 1 })} veces el lado cerrado, K2 el lado abierto y K3 = {f(pr.k3, { decimals: 1 })}, con el factor de material de la capacidad {f(pr.material_factor, { decimals: 1 })}. Los rangos de King para chancadores de cono Symons que forman la banda son {r1(pr.k1_over_css_range)} para K1 sobre el lado cerrado, {r1(pr.k2_over_css_range)} para K2 sobre el lado cerrado y {r1(pr.k3_range)} para K3. El mineral entra al balance poblacional por una sola relación, los exponentes de las dos leyes t10 publicadas igualados: A por b es 3600 A b&apos; sobre E50 (A b en porcentaje por kWh/t, E50 en J/kg), el álgebra del producto y no una conversión publicada, y con ella b depende del tamaño a través de E50, donde el motor lo mantiene constante. La energía por evento de fractura del balance poblacional es la regla propia del motor, E_cs = 0,033 por la carrera en mm por la velocidad en rpm sobre 350, en kWh/t, escrita para las máquinas de planta y aplicada sin cambios aquí (da {f(d.points[0].population_balance.specific_energy_kwh_t, { decimals: 3 })} kWh/t con esta carrera y velocidad). El balance poblacional no predice potencia: no se publica un índice de trabajo, A, b ni energía de fractura del mineral, así que solo se devuelve la energía de Bond por unidad de índice de trabajo, y el índice de trabajo que implica la energía medida está en la tabla siguiente como un número para leer, no como una predicción.</>}
      />
      <TableWrap>
        <table className="caos-table" data-state="ready" data-dem="points">
          <caption>
            {t(
              'The three operating points: the feed class, its mean size and its analytic F80, the measurement with its source, and the population balance’s capacity with its factors. The paper tabulates only one power; the other values are digitised from its figures.',
              'Los tres puntos de operación: la clase de alimento, su tamaño medio y su F80 analítico, la medición con su fuente, y la capacidad del balance poblacional con sus factores. El artículo tabula una sola potencia; los demás valores se digitalizan de sus figuras.',
            )}
          </caption>
          <thead>
            <tr>
              <th className="caos-col-text">{t('Feed class (mm)', 'Clase de alimento (mm)')}</th>
              <th>{t('Mean size (mm)', 'Tamaño medio (mm)')}</th>
              <th>F80 (mm)</th>
              <th>{t('Measured throughput (kg/h)', 'Capacidad medida (kg/h)')}</th>
              <th>{t('Measured net power (kW)', 'Potencia neta medida (kW)')}</th>
              <th>{t('Measured P80 (mm)', 'P80 medido (mm)')}</th>
              <th>{t('Implied work index (kWh/t)', 'Índice de trabajo implícito (kWh/t)')}</th>
              <th>V_h (m3/h)</th>
              <th>K1 / K2</th>
            </tr>
          </thead>
          <tbody>
            {d.points.map((p) => {
              const c = p.population_balance.capacity;
              return (
                <tr key={p.id}>
                  <td className="caos-col-text">{p.feed_class}</td>
                  <td>{f(p.feed_mean_mm, { decimals: 1 })}</td>
                  <td>{f(p.feed_f80_mm, { decimals: 1 })}</td>
                  <td>{f(p.measured.throughput_kg_h.value, { decimals: 0 })}</td>
                  <td>{f(p.measured.net_power_kw.value, { decimals: 3 })}</td>
                  <td>{f(p.measured.p80_mm, { decimals: 2 })}</td>
                  <td>{f(p.measured.implied_work_index_kwh_t, { decimals: 1 })}</td>
                  <td>{f(c.volumetric_m3_h, { decimals: 3 })}</td>
                  <td>{`${f(c.feed_factor, { decimals: 3 })} / ${f(c.throw_factor, { decimals: 3 })}`}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </TableWrap>
      <P
        en={<>The bands were set before any run of the product&apos;s case, in the plan of the particle simulation: throughput within {f(d.bands.throughput_relative, { percent: true, decimals: 0 })}, net power within {f(d.bands.net_power_relative, { percent: true, decimals: 0 })} and the reduction ratio, F80 over P80, within {f(d.bands.reduction_ratio_relative, { percent: true, decimals: 0 })}, the relative error being the difference over the second value. The operating points, the bands, the machine, the ore and the settings of the product&apos;s case are fixed without reading any measured throughput, power or product (the contact and the failure overlap read the paper&apos;s single-particle tests, which are not a result of the jaw), and a test of the pipeline replaces the measured values and checks that only the verdicts move. The second case reads one observation of the measured product, the largest sieve with product ({f(d.second_case.observation.sieve_mm, { decimals: 1 })} mm), so it is a calibration. A verdict is <em>met</em> inside the band, <em>not met</em> outside it and <em>not compared</em> when a value is absent; a verdict that rests on a window also says whether it is resolved, that is, whether the nearer edge of the band is more than two standard errors from the window mean.</>}
        es={<>Las bandas se fijaron antes de cualquier corrida del caso del producto, en el plan de la simulación de partículas: capacidad dentro de {f(d.bands.throughput_relative, { percent: true, decimals: 0 })}, potencia neta dentro de {f(d.bands.net_power_relative, { percent: true, decimals: 0 })} y la razón de reducción, F80 sobre P80, dentro de {f(d.bands.reduction_ratio_relative, { percent: true, decimals: 0 })}, siendo el error relativo la diferencia sobre el segundo valor. Los puntos de operación, las bandas, la máquina, el mineral y los ajustes del caso del producto se fijan sin leer ninguna capacidad, potencia ni producto medidos (el contacto y el solape de falla leen los ensayos de partícula individual del artículo, que no son un resultado de la mandíbula), y una prueba del pipeline reemplaza los valores medidos y verifica que solo se mueven los veredictos. El segundo caso lee una observación del producto medido, el mayor tamiz con producto ({f(d.second_case.observation.sieve_mm, { decimals: 1 })} mm), así que es una calibración. Un veredicto es <em>cumple</em> dentro de la banda, <em>no cumple</em> fuera de ella y <em>no comparado</em> cuando falta un valor; un veredicto que descansa en una ventana dice además si está resuelto, es decir, si el borde más cercano de la banda queda a más de dos errores estándar de la media de la ventana.</>}
      />
    </>
  );
}

const cell = (v: number | null, q: DemQuantity, f: ReturnType<typeof useFormat>, na: string) => (v === null ? na : f(v, { decimals: QUANTITY_DECIMALS[q] }));

/** The result: one table of the three sides and their verdicts, one figure of the errors, read from the document. */
function Result({ d }: { d: DemRun }) {
  const t = useT();
  const f = useFormat();
  const lang = useShellLang();
  const na = t('not available', 'no disponible');
  const all = verdictCounts(d);
  const bars = errorBars(d);
  const bases = [...new Set(bars.filter((b) => b.basis).map((b) => b.basis as string))];
  const data = bars.map((b) => ({
    id: b.id,
    group: { id: b.pointId, label: { en: `Feed ${b.feedClass} mm`, es: `Alimento ${b.feedClass} mm` } },
    label: { en: `${QUANTITY_LABEL[b.quantity].en}, ${b.side === 'simulation' ? 'particle simulation, product\u2019s case' : 'population balance'}`, es: `${QUANTITY_LABEL[b.quantity].es}, ${b.side === 'simulation' ? 'simulación de partículas, caso del producto' : 'balance poblacional'}` },
    value: b.errorPct,
    tone: VERDICT_TONE[b.verdict],
    hint: { en: `${VERDICT_LABEL[b.verdict].en}, band ${f(b.band, { percent: true, decimals: 0 })}`, es: `${VERDICT_LABEL[b.verdict].es}, banda ${f(b.band, { percent: true, decimals: 0 })}` },
  }));
  return (
    <>
      <P
        en={<>The document states {f(all.total, { decimals: 0 })} verdicts of the product&apos;s case and the population balance, one per quantity for each pair of sides at each point, and {f(all.met, { decimals: 0 })} are met, {f(all.notMet, { decimals: 0 })} are not met and {f(all.notCompared, { decimals: 0 })} are not compared. The second case, a calibration, is counted apart and is not among them: the Particle simulation tab states its decisions in a table of their own. The table gives the two comparisons with the measurement; the third pair, the population balance against the particle simulation, is in the document and in the Particle simulation tab. A value is not compared when a side is absent, because a run did not complete or because the population balance predicts no power.</>}
        es={<>El documento declara {f(all.total, { decimals: 0 })} veredictos del caso del producto y del balance poblacional, uno por magnitud para cada par de lados en cada punto, y {f(all.met, { decimals: 0 })} cumplen, {f(all.notMet, { decimals: 0 })} no cumplen y {f(all.notCompared, { decimals: 0 })} no se comparan. El segundo caso, una calibración, se cuenta aparte y no está entre ellos: la pestaña Simulación de partículas declara sus decisiones en una tabla propia. La tabla da las dos comparaciones con la medición; el tercer par, el balance poblacional contra la simulación de partículas, está en el documento y en la pestaña Simulación de partículas. Un valor no se compara cuando falta un lado, porque una corrida no se completó o porque el balance poblacional no predice potencia.</>}
      />
      <TableWrap>
        <table className="caos-table" data-state="ready" data-dem="result">
          <caption>
            {t(
              'The measurement, the particle simulation (the product\u2019s case) and the population balance at the three points, with the relative error of each side against the measurement and its verdict; the particle simulation carries its standard error over the steady window and whether its verdict is resolved.',
              'La medición, la simulación de partículas (el caso del producto) y el balance poblacional en los tres puntos, con el error relativo de cada lado contra la medición y su veredicto; la simulación de partículas lleva su error estándar sobre la ventana estacionaria y si su veredicto está resuelto.',
            )}
          </caption>
          <thead>
            <tr>
              <th className="caos-col-text">{t('Feed (mm)', 'Alimento (mm)')}</th>
              <th className="caos-col-text">{t('Quantity', 'Magnitud')}</th>
              <th>{t('Measured', 'Medido')}</th>
              <th>{t('Particle simulation', 'Simulación de partículas')}</th>
              <th>{t('Error', 'Error')}</th>
              <th className="caos-col-text">{t('Verdict', 'Veredicto')}</th>
              <th>{t('Population balance', 'Balance poblacional')}</th>
              <th>{t('Error', 'Error')}</th>
              <th className="caos-col-text">{t('Verdict', 'Veredicto')}</th>
            </tr>
          </thead>
          <tbody>
            {d.points.flatMap((p) =>
              QUANTITIES.map((q) => {
                const sm = p.verdicts.simulation_vs_measured[q];
                const pm = p.verdicts.population_balance_vs_measured[q];
                const se = q === 'throughput' ? p.simulation.throughput_se_kg_h : q === 'net_power' ? p.simulation.net_power_se_kw : null;
                const resolved = sm.resolved === null ? '' : sm.resolved ? t(', resolved', ', resuelto') : t(', not resolved', ', no resuelto');
                const verdict = (v: typeof sm, extra: string) => `${VERDICT_LABEL[v.verdict][lang]}${v.verdict === 'not compared' && v.basis ? ` (${BASIS_TEXT[v.basis]?.[lang] ?? v.basis})` : ''}${extra}`;
                return (
                  <tr key={`${p.id}-${q}`} data-verdict-simulation={sm.verdict} data-verdict-balance={pm.verdict}>
                    <td className="caos-col-text">{p.feed_class}</td>
                    <td className="caos-col-text">{`${QUANTITY_LABEL[q][lang]}${QUANTITY_UNIT[q] ? ` (${QUANTITY_UNIT[q]})` : ''}`}</td>
                    <td>{cell(sm.second, q, f, na)}</td>
                    <td>{sm.first === null ? na : `${cell(sm.first, q, f, na)}${se !== null ? ` ± ${f(se, { decimals: QUANTITY_DECIMALS[q] })}` : ''}`}</td>
                    <td>{sm.relative_error === null ? na : f(sm.relative_error, { percent: true, decimals: 0 })}</td>
                    <td className="caos-col-text">{verdict(sm, resolved)}</td>
                    <td>{pm.first === null ? na : cell(pm.first, q, f, na)}</td>
                    <td>{pm.relative_error === null ? na : f(pm.relative_error, { percent: true, decimals: 0 })}</td>
                    <td className="caos-col-text">{verdict(pm, '')}</td>
                  </tr>
                );
              }),
            )}
          </tbody>
        </table>
      </TableWrap>
      <Figure
        caption={t(
          `The relative error against the measurement of the particle simulation and of the population balance, for the throughput, the net power and the reduction ratio at the three feed classes, in percent, read from the committed document. A bar in the colour of a met verdict is inside its band; a bar of a not met verdict is outside it; a value that is not compared has no bar and is listed as not available. The bands are ${f(d.bands.throughput_relative, { percent: true, decimals: 0 })} for the throughput, ${f(d.bands.net_power_relative, { percent: true, decimals: 0 })} for the net power and ${f(d.bands.reduction_ratio_relative, { percent: true, decimals: 0 })} for the reduction ratio.`,
          `El error relativo contra la medición de la simulación de partículas y del balance poblacional, para la capacidad, la potencia neta y la razón de reducción en las tres clases de alimento, en porcentaje, leído del documento versionado. Una barra del color de un veredicto que cumple está dentro de su banda; una barra de un veredicto que no cumple está fuera; un valor que no se compara no tiene barra y se lista como no disponible. Las bandas son ${f(d.bands.throughput_relative, { percent: true, decimals: 0 })} para la capacidad, ${f(d.bands.net_power_relative, { percent: true, decimals: 0 })} para la potencia neta y ${f(d.bands.reduction_ratio_relative, { percent: true, decimals: 0 })} para la razón de reducción.`,
        )}
      >
        <BarChart
          title={{ en: 'Relative error against the measurement per point, side and quantity', es: 'Error relativo contra la medición por punto, lado y magnitud' }}
          orientation="horizontal"
          axis={{ label: { en: 'Relative error', es: 'Error relativo' }, unit: '%', format: { decimals: 0 } }}
          data={data}
          values={false}
          legend={[
            { tone: 'good', label: { en: 'Inside the band (met)', es: 'Dentro de la banda (cumple)' } },
            { tone: 'bad', label: { en: 'Outside the band (not met)', es: 'Fuera de la banda (no cumple)' } },
          ]}
        />
      </Figure>
      <L
        items={bases.map((b) => ({
          en: <>Not compared because {BASIS_TEXT[b]?.en ?? b}.</>,
          es: <>No comparado porque {BASIS_TEXT[b]?.es ?? b}.</>,
        }))}
      />
    </>
  );
}

/** What the comparison leaves open, in the document's terms: the runs that did not complete, the decisions, what the rules did and the limits. Nothing here types the direction or the cause of a result: each value is read from the document, and each cause named is a limit of the document or a statement of the package's study. */
function NotReproduced({ d }: { d: DemRun }) {
  const f = useFormat();
  const lang = useShellLang();
  const num = (v: number, o?: { digits?: number; decimals?: number }) => formatNumber(v, lang, o);
  const i0 = { decimals: 0 } as const;
  const i1 = { decimals: 1 } as const;
  const i2 = { decimals: 2 } as const;
  const stopped = incompletePoints(d);
  const secondStopped = d.points.filter((p) => p.second_case.status !== 'complete');
  const thirdStopped = d.points.filter((p) => p.third_case.status !== 'complete');
  const done = d.points.filter((p): p is DemPoint => p.simulation.status === 'complete');
  const lim = (p: DemPoint) => completingLimit(p);
  const list = (xs: string[]) => (xs.length === 0 ? (lang === 'es' ? 'ningún alimento' : 'no feed') : xs.map((x) => `${x} mm`).join(', '));
  const items: { en: React.ReactNode; es: React.ReactNode }[] = [];
  stopped.forEach((p) => {
    const run = runStatusText(p.simulation, num, false);
    items.push({
      en: <>The run of the {p.feed_class} mm feed in the product&apos;s case did not complete. {run.en} The document states no window statistic for it and the verdicts that need one are not compared. The state of the document is {d.state}.</>,
      es: <>La corrida del alimento {p.feed_class} mm en el caso del producto no se completó. {run.es} El documento no declara estadístico de ventana para ella y los veredictos que lo necesitan no se comparan. El estado del documento es {d.state === 'partial' ? 'parcial' : d.state}.</>,
    });
  });
  secondStopped.forEach((p) => {
    const run = runStatusText(p.second_case, num, false);
    const stalled = p.second_case.status === 'stalled';
    items.push({
      en: <>The run of the second case (the calibration of the open side) at the {p.feed_class} mm feed did not complete. {run.en} The document states no window statistic for it and its decisions are not compared.{stalled ? <> The package&apos;s study measured where the spheres of its stalled coarse batches were held: none inside the crushing chamber; they bridge at the throat of the chamber, level with the pivot of the swing plate, where the plate hardly moves, and in the feed hopper of the model above it. The hopper is an assumption of the package (the paper gives the feed opening and no hopper) and the model has no operator who clears a bridge: a limit of the feed model, not a result about the jaw.</> : null}</>,
      es: <>La corrida del segundo caso (la calibración del lado abierto) en el alimento {p.feed_class} mm no se completó. {run.es} El documento no declara estadístico de ventana para ella y sus decisiones no se comparan.{stalled ? <> El estudio del paquete midió dónde estaban las esferas de sus lotes gruesos estancados: ninguna dentro de la cámara de chancado; forman un puente en la garganta de la cámara, a la altura del pivote de la placa móvil, donde la placa casi no se mueve, y en la tolva de alimentación del modelo sobre ella. La tolva es un supuesto del paquete (el artículo da la abertura de alimentación y ninguna tolva) y el modelo no tiene un operador que despeje un puente: un límite del modelo de alimentación, no un resultado sobre la mandíbula.</> : null}</>,
    });
  });
  thirdStopped.forEach((p) => {
    const run = runStatusText(p.third_case, num, false);
    items.push({
      en: <>The run of the third case (the calibration fed at the measured throughput) at the {p.feed_class} mm feed did not complete. {run.en} The document still states the rate it was given, {f(p.third_case.feed.rate_kg_h ?? 0, i0)} kg/h, and none of its three decisions, the imposed one included, is compared.</>,
      es: <>La corrida del tercer caso (la calibración alimentada a la capacidad medida) en el alimento {p.feed_class} mm no se completó. {run.es} El documento declara igual la tasa que se le dio, {f(p.third_case.feed.rate_kg_h ?? 0, i0)} kg/h, y ninguna de sus tres decisiones, la impuesta incluida, se compara.</>,
    });
  });
  done.forEach((p) => {
    const tr = throughputRatio(p);
    const en = energyShareOfMeasured(p);
    const w = windowOverlapShare(p);
    items.push({
      en: (
        <>
          {p.feed_class} mm, the product&apos;s case: the run completes at the overlap limit {lim(p) === null ? '' : f(lim(p) as number, i1)} in {f(p.simulation.strokes, i0)} strokes. Its throughput is {tr === null ? '' : f(tr, i2)} times the measured one, {f(p.simulation.throughput_kg_h ?? 0, i0)} against {f(p.measured.throughput_kg_h.value, i0)} kg/h. The energy the swing plate delivers is {p.simulation.specific_energy_j_kg === null ? '' : f(p.simulation.specific_energy_j_kg, i0)} J/kg against {f(p.measured.specific_energy_j_kg, i0)} J/kg derived from the measured power over the measured throughput ({en === null ? '' : f(en, { percent: true, decimals: 0 })} of it). The product P80 is {p.simulation.p80_mm === null ? '' : f(p.simulation.p80_mm, i1)} mm against {f(p.measured.p80_mm, i1)} mm measured, a reduction ratio of {p.simulation.reduction_ratio === null ? '' : f(p.simulation.reduction_ratio, i2)} against {f(p.measured.reduction_ratio, i2)}.
          {w ? <> {f(w.above, i0)} of the {f(w.strokes, i0)} strokes of the window ran above the reference overlap of {f(d.settings.overlap_reference, i1)} of the smaller radius.</> : null}
          {p.simulation.spheres_above_open_side ? <> {f(p.simulation.spheres_above_open_side, i0)} spheres larger than the open side are in the product, the largest of {f(p.simulation.largest_product_mm ?? 0, i1)} mm against the open side of {f(d.settings.oss_mm, i1)} mm.</> : null}
        </>
      ),
      es: (
        <>
          {p.feed_class} mm, el caso del producto: la corrida se completa en el límite de solape {lim(p) === null ? '' : f(lim(p) as number, i1)} en {f(p.simulation.strokes, i0)} golpes. Su capacidad es {tr === null ? '' : f(tr, i2)} veces la medida, {f(p.simulation.throughput_kg_h ?? 0, i0)} contra {f(p.measured.throughput_kg_h.value, i0)} kg/h. La energía que entrega la placa móvil es {p.simulation.specific_energy_j_kg === null ? '' : f(p.simulation.specific_energy_j_kg, i0)} J/kg contra {f(p.measured.specific_energy_j_kg, i0)} J/kg derivados de la potencia medida sobre la capacidad medida ({en === null ? '' : f(en, { percent: true, decimals: 0 })} de ella). El P80 del producto es {p.simulation.p80_mm === null ? '' : f(p.simulation.p80_mm, i1)} mm contra {f(p.measured.p80_mm, i1)} mm medido, una razón de reducción de {p.simulation.reduction_ratio === null ? '' : f(p.simulation.reduction_ratio, i2)} contra {f(p.measured.reduction_ratio, i2)}.
          {w ? <> {f(w.above, i0)} de los {f(w.strokes, i0)} golpes de la ventana corrieron sobre el solape de referencia de {f(d.settings.overlap_reference, i1)} del radio menor.</> : null}
          {p.simulation.spheres_above_open_side ? <> Hay {f(p.simulation.spheres_above_open_side, i0)} esferas mayores que el lado abierto en el producto, la mayor de {f(p.simulation.largest_product_mm ?? 0, i1)} mm contra el lado abierto de {f(d.settings.oss_mm, i1)} mm.</> : null}
        </>
      ),
    });
  });
  const second = d.points.flatMap((p) => (['throughput', 'net_power', 'reduction_ratio'] as const).map((q) => p.verdicts.second_case_vs_measured[q].verdict));
  const sMet = second.filter((v) => v === 'met').length;
  const sNot = second.filter((v) => v === 'not met').length;
  const sNc = second.filter((v) => v === 'not compared').length;
  items.push({
    en: <>The second case, a calibration of the open side, is judged apart: of its {f(second.length, i0)} verdicts {f(sMet, i0)} are met, {f(sNot, i0)} are not met and {f(sNc, i0)} are not compared, and its reduction ratio is not held out because the open side was read from a size of the measured product. None of them is added to the counts of the product&apos;s case.</>,
    es: <>El segundo caso, una calibración del lado abierto, se juzga aparte: de sus {f(second.length, i0)} veredictos {f(sMet, i0)} cumplen, {f(sNot, i0)} no cumplen y {f(sNc, i0)} no se comparan, y su razón de reducción no está reservada porque el lado abierto se leyó de un tamaño del producto medido. Ninguno se suma a los conteos del caso del producto.</>,
  });
  const third = d.points.flatMap((p) => (['throughput', 'net_power', 'reduction_ratio'] as const).map((q) => p.verdicts.third_case_vs_measured[q].verdict));
  const tImp = third.filter((v) => v === 'imposed').length;
  const tHeld = third.filter((v) => v === 'held_back').length;
  const tMet = third.filter((v) => v === 'met').length;
  const tNot = third.filter((v) => v === 'not met').length;
  const tNc = third.filter((v) => v === 'not compared').length;
  items.push({
    en: <>The third case, the calibration fed at the measured throughput, is judged apart too: of its {f(third.length, i0)} verdicts {f(tImp, i0)} are imposed (its throughput, which its feed sets while the chamber keeps up with it), {f(tHeld, i0)} are held back (its throughput where the level held the feed back and the chamber did not take the set rate), {f(tMet, i0)} are met, {f(tNot, i0)} are not met and {f(tNc, i0)} are not compared. Its net power and its product are what it adds: what the model gives for them when the chamber is fed at the rate the paper measured instead of kept full. None of them is added to the counts of the other two cases.</>,
    es: <>El tercer caso, la calibración alimentada a la capacidad medida, también se juzga aparte: de sus {f(third.length, i0)} veredictos {f(tImp, i0)} son impuestos (su capacidad, que fija su alimentación mientras la cámara la sigue), {f(tHeld, i0)} son retenidos (su capacidad donde el nivel retuvo la alimentación y la cámara no tomó la tasa fijada), {f(tMet, i0)} cumplen, {f(tNot, i0)} no cumplen y {f(tNc, i0)} no se comparan. Su potencia neta y su producto son lo que aporta: lo que da el modelo para ellos cuando la cámara se alimenta a la tasa que midió el artículo en vez de mantenerse llena. Ninguno se suma a los conteos de los otros dos casos.</>,
  });
  const blocks = d.points.flatMap((p) => [p.simulation, p.second_case, p.third_case]);
  const escaped = blocks.reduce((n, b) => n + (b.escaped_spheres ?? 0), 0);
  const escapedG = blocks.reduce((m, b) => m + (b.escaped_kg ?? 0), 0) * 1000;
  items.push({
    en: <>A sphere whose centre crosses the discharge plane outside the discharge opening, one thrown over the hopper walls, is removed and counted apart in the mass balance and never as product: over the {f(blocks.length, i0)} runs {f(escaped, i0)} {escaped === 1 ? 'sphere' : 'spheres'} left that way, {f(escapedG, i1)} g in all.</>,
    es: <>Una esfera cuyo centro cruza el plano de descarga fuera de la abertura de descarga, una lanzada por sobre las paredes de la tolva, se retira y se cuenta aparte en el balance de masa y nunca como producto: en las {f(blocks.length, i0)} corridas {f(escaped, i0)} {escaped === 1 ? 'esfera salió' : 'esferas salieron'} así, {f(escapedG, i1)} g en total.</>,
  });
  const rules = done.map((p) => p.simulation.breakage);
  if (done.length) {
    const inj = done.map((p) => injectedShare(p)).filter((v): v is number => v !== null);
    const per = (b: (typeof rules)[number], feed: string) => ({ en: `${feed} mm: ${f(b.kept_load, i0)} replacements kept load (${f(b.kept_load_energy_j, i1)} J) and ${f(b.forced_breaks, i0)} spheres broke at the failure overlap`, es: `${feed} mm: ${f(b.kept_load, i0)} reemplazos conservaron carga (${f(b.kept_load_energy_j, i1)} J) y ${f(b.forced_breaks, i0)} esferas se rompieron en el solape de falla` });
    const parts = done.map((p, k) => per(rules[k], p.feed_class));
    items.push({
      en: <>What the two rules of the replacement did in the runs of the product&apos;s case: {parts.map((x) => x.en).join('; ')}.{inj.length ? <> The energy the replacement injects is at most {f(Math.max(...inj), { percent: true, decimals: 1 })} of the energy the particles absorbed.</> : null}</>,
      es: <>Lo que hicieron las dos reglas del reemplazo en las corridas del caso del producto: {parts.map((x) => x.es).join('; ')}.{inj.length ? <> La energía que inyecta el reemplazo es como máximo {f(Math.max(...inj), { percent: true, decimals: 1 })} de la energía que absorbieron las partículas.</> : null}</>,
    });
  }
  const pbMet = (q: DemQuantity) => d.points.filter((p) => p.verdicts.population_balance_vs_measured[q].verdict === 'met').map((p) => p.feed_class);
  items.push({
    en: <>The population balance is inside its band for the throughput at {list(pbMet('throughput'))} and for the reduction ratio at {list(pbMet('reduction_ratio'))}; it states no power.</>,
    es: <>El balance poblacional está dentro de su banda para la capacidad en {list(pbMet('throughput'))} y para la razón de reducción en {list(pbMet('reduction_ratio'))}; no declara potencia.</>,
  });
  items.push({
    en: <>What the package&apos;s study of crushdem 0.7.0 found about the causes, against what its design expected: that with the contact alone the overlaps would stay under the limit for more of a run while held spheres were still refused their replacement is confirmed, and on the two coarser feeds those runs complete under the limit, so the contact is what removes the failed runs; that the throughput stays above the measured one at every feed, with a discharge per stroke that hardly depends on the feed, is confirmed, and the second case confirms that the open side sets the discharge at the two coarser feeds; the two rules of the replacement do what they state and change the result little on those feeds. That study fed every batch at once. The package&apos;s study of the feed, with its predictions written before its runs, found that fed by level to the top of the plates every coarse seed completes, where fed at once some seeds stall with their spheres arched above the plates; that the throughput at the middle and the fine feed moves by less than the spread over the coarse seeds, though the window power and energy per kilogram move by more than their own spread over those seeds and one decision changes, the second case&apos;s net power at the fine feed; and that fed at the measured throughput the chamber keeps up at the three feeds, its hold-up bounded, while its energy per kilogram stays far below the measured one. How the batch enters the chamber therefore removes the stall and does not explain the shortfall of energy; runs fed at a rate set their own throughput, so they cannot say what sets its excess. Which of the limits below accounts for the departure from the measurement is not decided by this document.</>,
    es: <>Lo que halló el estudio del paquete de crushdem 0.7.0 sobre las causas, frente a lo que su diseño esperaba: que con el contacto solo los solapes se mantendrían bajo el límite durante más tiempo de la corrida mientras las esferas retenidas seguirían sin reemplazo queda confirmado, y en los dos alimentos más gruesos esas corridas se completan bajo el límite, de modo que el contacto es lo que elimina las corridas fallidas; que la capacidad se mantiene sobre la medida en todos los alimentos, con una descarga por golpe que casi no depende del alimento, queda confirmado, y el segundo caso confirma que el lado abierto fija la descarga en los dos alimentos más gruesos; las dos reglas del reemplazo hacen lo que enuncian y cambian poco el resultado en esos alimentos. Ese estudio alimentó cada lote de una vez. El estudio del paquete sobre la alimentación, con sus predicciones escritas antes de sus corridas, halló que alimentadas por nivel hasta la parte superior de las placas todas las semillas gruesas se completan, donde alimentadas de una vez algunas semillas se detienen con sus esferas formando un arco sobre las placas; que la capacidad en los alimentos intermedio y fino cambia menos que la dispersión entre las semillas gruesas, aunque la potencia y la energía por kilogramo de la ventana se mueven más que su propia dispersión entre esas semillas y cambia una decisión, la potencia neta del segundo caso en el alimento fino; y que alimentada a la capacidad medida la cámara la sigue en los tres alimentos, con su retención acotada, mientras su energía por kilogramo queda muy por debajo de la medida. Cómo entra el lote a la cámara elimina por lo tanto la detención y no explica el déficit de energía; las corridas alimentadas a una tasa fijan su propia capacidad, de modo que no pueden decir qué fija su exceso. Cuál de los límites siguientes explica la desviación respecto de la medición no lo decide este documento.</>,
  });
  d.limits.forEach((l) => items.push({ en: <>{LIMIT_SENTENCE[l.code].en}</>, es: <>{LIMIT_SENTENCE[l.code].es}</> }));
  const rolling = rollingNote(d);
  if (rolling) items.push({ en: <>{rolling.en}</>, es: <>{rolling.es}</> });
  return (
    <>
      <p>{lang === 'es' ? 'Lo que la comparación con la medición deja abierto, en los términos del documento:' : 'What the comparison with the measurement leaves open, in the document’s terms:'}</p>
      <L items={items} />
    </>
  );
}
