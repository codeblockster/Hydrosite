import { useState } from 'react';
import type { Basin, Basins } from '../../lib/types';
import type { Resource } from '../../lib/useResource';
import TierBadge from '../ui/TierBadge';

const count = new Intl.NumberFormat('en', { maximumFractionDigits: 0 });

export default function BasinList({ basins, selected, select }: {
  basins: Resource<Basins>; selected: string; select: (id: string) => void;
}) {
  const [search, setSearch] = useState('');
  const items = (basins.data?.features.map(f => f.properties) ?? []).filter(b =>
    (b.basin_name + ' ' + b.basin_id).toLowerCase().includes(search.trim().toLowerCase()));
  const outlets = items.filter(b => b.basin_id.includes('OTHER'));
  function row(b: Basin) {
    return <button className="basin-row" key={b.basin_id} aria-pressed={selected === b.basin_id} onClick={() => select(b.basin_id)}>
      <span><strong>{b.basin_id.includes('OTHER') ? b.basin_id : b.basin_name}</strong>
        <small>{count.format(b.nepal_reaches)} reaches · {b.nepal_area_km2 == null ? 'Area unavailable' : count.format(b.nepal_area_km2) + ' km²'}</small>
      </span><TierBadge tier={b.tier}/>
    </button>;
  }
  return <section><h2 className="card-title">River basins</h2>
    <input type="search" aria-label="Search basins" placeholder="Search by basin name or ID" value={search} onChange={e => setSearch(e.target.value)}/>
    <button className="national" aria-pressed={!selected} onClick={() => select('')}><span>All Nepal</span><span aria-hidden="true">{selected ? '↗' : '✓'}</span></button>
    {basins.failed ? <p role="status">Basin inventory unavailable. <button className="link" onClick={basins.retry}>Retry</button></p>
      : !basins.data ? <p>Loading basin inventory…</p> : !items.length ? <p>No matching basins.</p> : null}
    {items.filter(b => !b.basin_id.includes('OTHER')).map(row)}
    {outlets.length > 0 && <details className="outlets" open={!!search}><summary>Other outlet groups <small>{outlets.length}</small></summary>{outlets.map(row)}</details>}
  </section>;
}
