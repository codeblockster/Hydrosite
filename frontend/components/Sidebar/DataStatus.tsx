import type { Status } from '../../lib/types';
import type { Resource } from '../../lib/useResource';

export default function DataStatus({ status }: { status: Resource<Status> }) {
  const data = status.data;
  return <details className="data-status" open><summary>Data status</summary>
    {data ? <dl className="measurements">{Object.entries({
      'Model trained': data.trained ? 'Yes' : 'No',
      'Independently validated': data.independently_validated ? 'Yes' : 'No',
      'Proxy-labeled reaches': data.labels.toLocaleString('en'),
      'Measured discharge records': data.observed_discharge_records.toLocaleString('en'),
      ...Object.fromEntries(Object.entries(data.tier_counts).map(([tier, n]) => ['Tier ' + tier + ' basins', n]))
    }).map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      : status.failed ? <p>Model status unavailable. <button className="link" onClick={status.retry}>Retry</button></p> : <p>Loading model status…</p>}
  </details>;
}
