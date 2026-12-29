import type { Inspection } from '../../lib/types';
import TerrainComparison from '../TerrainComparison';
import TierBadge from '../ui/TierBadge';

const format = new Intl.NumberFormat('en', { maximumFractionDigits: 1 });
function elevation(low: number | null, high: number | null) {
  if (low != null && high != null) return format.format(low) + '–' + format.format(high) + ' m';
  if (low != null) return format.format(low) + ' m (minimum only)';
  if (high != null) return format.format(high) + ' m (maximum only)';
  return 'Unavailable';
}

export default function ReachDetails({ row }: { row: Inspection }) {
  const values = {
    'Basin ID': row.basin_id ?? 'Unavailable',
    'Sampled elevation': elevation(row.terrain_min_m, row.terrain_max_m),
    'Drainage area': row.drainage_area_km2 == null ? 'Unavailable' : format.format(row.drainage_area_km2) + ' km²',
    'Strahler order': row.ORD_STRA ?? 'Unavailable',
    'Screening score': row.screening_score?.toFixed(3) ?? 'Unavailable',
    ...(row.suitability != null ? { Suitability: row.suitability } : {}),
    ...(row.feasibility != null ? { Feasibility: row.feasibility } : {}),
    ...(row.experimental && row.edsr_rank==null ? {
      'Nepal rank': '#'+row.nepal_rank?.toLocaleString('en'),
      'Experimental score': row.proxy_score?.toFixed(6),
      'Head proxy': row.proxy_head_m?.toFixed(1)+' m',
      'Theoretical power': row.proxy_power_kw?.toLocaleString('en',{maximumFractionDigits:1})+' kW',
      'Model score spread (SD)': row.model_spread?.toFixed(3),
      'Data split': row.split === 'train' ? 'Training' : row.split === 'val' ? 'Validation' : 'Test'
    } : {}),
    'Validated ML output': row.is_ml_prediction ? 'Yes' : 'No'
  };
  return <><div className="reach-id"><b>{row.source_segment_id}</b><TierBadge tier={row.tier}/></div>
    <p>{format.format(row.distance_m)} m from the query point · network-wide match</p>
    <TerrainComparison row={row}/>
    <dl className="measurements">{Object.entries(values).map(([name, value]) =>
      <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
    {row.experimental && <p>Experimental elevation range and lossless power. A high score does not establish feasibility.</p>}
    <details><summary>Data limitations</summary>{row.data_limitations.length ?
      <ul>{row.data_limitations.map((line, i) => <li key={i}>{line}</li>)}</ul> : <p>No limitations supplied.</p>}</details>
  </>;
}
