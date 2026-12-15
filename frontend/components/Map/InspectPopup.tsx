import type { Inspection } from '../../lib/types';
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
    'ML prediction': row.is_ml_prediction ? 'Yes' : 'No'
  };
  return <><div className="reach-id"><b>{row.source_segment_id}</b><TierBadge tier={row.tier}/></div>
    <p>{format.format(row.distance_m)} m from the query point · network-wide match</p>
    <dl className="measurements">{Object.entries(values).map(([name, value]) =>
      <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
    <details><summary>Data limitations</summary>{row.data_limitations.length ?
      <ul>{row.data_limitations.map((line, i) => <li key={i}>{line}</li>)}</ul> : <p>No limitations supplied.</p>}</details>
  </>;
}
