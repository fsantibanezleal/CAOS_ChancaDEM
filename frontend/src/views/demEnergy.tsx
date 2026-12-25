// The card "Where the energy went" of the particle-simulation view (requirement DM-078): one bar per case for the selected feed, its parts in a fixed order
// and color, against the measured energy per kilogram; under it the readings of a part under the pointer or the keyboard, the sentence, the table and the
// breaks by the size of the rock that broke. The bars are HTML boxes on one scale, so they follow the card's width with no measuring; every number is in
// the tables, and the parts are told apart by their order, their gap and the key as well as by their color.
import { PlotCard, useShellLang, useWorkbenchState } from '@fasl-work/caos-app-shell';
import { useState } from 'react';
import type { DemRun, Text } from '../lib/contract.types';
import { feedClassText, stopClause, type DemPoint } from './demModel';
import { ENERGY_NOTE, ENERGY_PARTS, energyBars, energyReading, energyRows, energyScale, energySentence, energySizeRows, type EnergyBar, type EnergyPartId } from './demEnergyModel';
import { useNum, useT } from './shared';

const pick = (t: Text, lang: 'en' | 'es'): string => t[lang];
const colorOf = (id: EnergyPartId): string => `var(${ENERGY_PARTS.find((p) => p.id === id)!.color})`;

function Swatch({ id }: { id: EnergyPartId }) {
  return <span className="cdem-energy-swatch" style={{ background: colorOf(id) }} aria-hidden="true" />;
}

/** The bars of a point on one scale, with the measured value as a dashed line; a part is read by the pointer or with the Tab key. */
export function EnergyBars({ run, point, onRead }: { run: DemRun; point: DemPoint; onRead: (t: Text | null) => void }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const bars = energyBars(run, point, num);
  const measured = point.measured.specific_energy_j_kg;
  const scale = energyScale(bars, measured);
  const at = (v: number) => `${(v / scale.max) * 100}%`;
  const label = (b: EnergyBar) => `${pick(b.name, lang)}${b.stopped ? `, ${pick(stopClause(b.stopped), lang)}` : ''}`;
  return (
    <div className="cdem-energy" data-energy-chart={point.id} data-energy-max={scale.max}>
      <div className="cdem-energy-plot">
        {bars.map((b) => (
          <div key={b.id} className="cdem-energy-row" data-energy-bar={b.id} data-stopped={String(b.stopped !== null)}>
            <span className="cdem-energy-name">{label(b)}</span>
            <div className="cdem-energy-track">
              {b.parts === null || b.total === null ? (
                <span className="cdem-energy-none">{t('no rock passed', 'no pasó roca')}</span>
              ) : (
                <>
                  <div className="cdem-energy-bar" style={{ width: at(b.total) }}>
                    {b.parts
                      .filter((p) => p.jPerKg > 0)
                      .map((p) => {
                        const reading = energyReading(b, p.id, num);
                        return (
                          <span
                            key={p.id}
                            className="cdem-energy-part"
                            data-energy-part={p.id}
                            style={{ flexGrow: p.jPerKg, background: colorOf(p.id) }}
                            role="img"
                            tabIndex={0}
                            aria-label={pick(reading, lang)}
                            onMouseEnter={() => onRead(reading)}
                            onMouseLeave={() => onRead(null)}
                            onFocus={() => onRead(reading)}
                            onBlur={() => onRead(null)}
                          />
                        );
                      })}
                  </div>
                  <span className="cdem-energy-total" style={{ left: at(b.total) }}>
                    {num(b.total, { digits: 3 })}
                  </span>
                </>
              )}
            </div>
          </div>
        ))}
        <div className="cdem-energy-over" aria-hidden="true">
          <span className="cdem-energy-measured" data-energy-measured={measured} style={{ left: at(measured) }}>
            <span className="cdem-energy-measured-label" data-side={measured / scale.max > 0.6 ? 'left' : 'right'}>
              {t('measured', 'medida')} {num(measured, { digits: 3 })}
            </span>
          </span>
        </div>
      </div>
      <div className="cdem-energy-axis" aria-hidden="true">
        {scale.ticks.map((v) => (
          <span key={v} style={{ left: at(v) }}>
            {num(v, { digits: 4 })}
          </span>
        ))}
      </div>
      <p className="cdem-energy-unit">{t('J per kilogram passed', 'J por kilogramo pasado')}</p>
    </div>
  );
}

/** Where the energy of the selected feed's three runs went: the bars, the sentence, the table of the parts and the breaks by size. */
export function EnergyCard({ run, point }: { run: DemRun; point: DemPoint }) {
  const lang = useShellLang();
  const num = useNum();
  const t = useT();
  const stateKey = useWorkbenchState()?.stateKey;
  const [reading, setReading] = useState<Text | null>(null);
  const feed = feedClassText(point.feed_class, num);
  const names = energyBars(run, point, num).map((b) => `${pick(b.name, lang)}${b.stopped ? `, ${pick(stopClause(b.stopped), lang)}` : ''}`);
  const value = (v: number | null) => (v === null ? t('no rock passed', 'no pasó roca') : `${num(v, { digits: 3 })}\u00a0J/kg`);
  const share = (s: number | null) => (s === null ? '' : ` (${num(s * 100, { digits: 2 })}\u00a0%)`);
  const size = (v: number) => num(v, { digits: 3 });
  return (
    <PlotCard title={{ en: `Where the energy went, ${feed} mm feed`, es: `Dónde se fue la energía, alimentación de ${feed} mm` }} lane="replay" provenance="published" dataKey={stateKey} note={ENERGY_NOTE}>
      <div className="cdem-vt cdem-energy-card" data-energy-card={point.id}>
        <p className="cdem-vt-summary" data-energy-sentence="">
          {pick(energySentence(run, point, num), lang)}
        </p>
        <EnergyBars run={run} point={point} onRead={setReading} />
        <p className="cdem-energy-slot" data-energy-slot="" data-state={reading === null ? 'rest' : 'read'} aria-live="polite">
          {reading === null ? t('Point at a part of a bar, or reach it with the Tab key, to read it.', 'Apunte a una parte de una barra, o llegue a ella con la tecla Tab, para leerla.') : pick(reading, lang)}
        </p>
        <ul className="cdem-key" aria-label={t('Parts of the bars', 'Partes de las barras')} data-energy-key="">
          {ENERGY_PARTS.map((p) => (
            <li key={p.id} className="cdem-key-item">
              <Swatch id={p.id} />
              {pick(p.name, lang)}
            </li>
          ))}
        </ul>
        <div className="cdem-tablewrap">
          <table className="caos-table" data-state="ready" data-energy-table={point.id}>
            <thead>
              <tr>
                <th>{t('Where it went', 'Dónde se fue')}</th>
                {names.map((n) => (
                  <th key={n}>{n}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {energyRows(run, point, num).map((r) => (
                <tr key={r.id} data-energy-row={r.id} data-detail={String(r.detail)}>
                  <th scope="row" className="cdem-model-name">
                    {r.part && <Swatch id={r.part} />}
                    {pick(r.name, lang)}
                  </th>
                  {r.values.map((v, i) => (
                    <td key={names[i]} data-label={names[i]}>
                      {value(v)}
                      {r.shares && share(r.shares[i])}
                    </td>
                  ))}
                </tr>
              ))}
              <tr data-energy-row="measured">
                <th scope="row" className="cdem-model-name">{t('Measured: net power over throughput', 'Medida: potencia neta sobre capacidad')}</th>
                {names.map((n) => (
                  <td key={n} data-label={n}>{value(point.measured.specific_energy_j_kg)}</td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
        <h3 className="cdem-vt-heading">{t('The breaks, by the size of the rock that broke', 'Los quiebres, por el tamaño de la roca que se quebró')}</h3>
        <div className="cdem-tablewrap">
          <table className="caos-table" data-state="ready" data-energy-sizes={point.id}>
            <thead>
              <tr>
                <th>{t('Size [mm]', 'Tamaño [mm]')}</th>
                {names.map((n) => (
                  <th key={n}>{n}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {energySizeRows(point).map((r) => (
                <tr key={r.fromMm} data-energy-size={r.fromMm}>
                  <th scope="row" className="cdem-model-name">{`${size(r.fromMm)} ${t('to', 'a')} ${size(r.toMm)}`}</th>
                  {r.cells.map((c, i) => (
                    <td key={names[i]} data-label={names[i]}>
                      {c === null ? t('none broke', 'ninguna se quebró') : `${num(c.jPerKg, { digits: 3 })}\u00a0J/kg, ${num(c.events, { decimals: 0 })}\u00a0${c.events === 1 ? t('rock', 'roca') : t('rocks', 'rocas')}`}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </PlotCard>
  );
}
