import { useCallback, useState } from 'react';
import { api } from '../lib/api';
import { useResource } from '../lib/useResource';

const size = 25;
export default function Candidates({selected, select}: {selected:string; select:(id:string) => void}) {
  const [offset,setOffset] = useState(0);
  const load = useCallback((signal:AbortSignal) => api.candidates(selected,offset,size+1,signal),[selected,offset]);
  const {data,failed,retry} = useResource(load);
  const rows = data?.slice(0,size);
  return <section className="surface-card section-card">
    <div className="panel-heading">
      <h2 className="card-title">Candidate reaches</h2>
      {selected && <button className="text-link" onClick={() => select('')}>Show all Nepal on map</button>}
    </div>
    {failed ? <p>Results unavailable. <button onClick={retry} className="link">Retry</button></p> :
      !rows ? <p>Loading candidates…</p> : !rows.length ? <p>No matching reaches.</p> :
      <div className="table-wrap"><table className="data-table">
        <thead><tr>{['Reach ID','Basin','Tier','Screening score','Suitability','Feasibility','ML prediction'].map(h => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map(r => <tr key={r.source_segment_id}>
          <td>{r.source_segment_id}</td><td>{r.basin_id ? <button className="text-link" onClick={() => select(r.basin_id!)}>{r.basin_id}</button> : '—'}</td>
          <td>{r.tier}</td><td title={String(r.screening_score ?? '')}>{r.screening_score?.toFixed(4) ?? '—'}</td>
          <td>{r.suitability ?? '—'}</td><td>{r.feasibility ?? '—'}</td><td>{r.is_ml_prediction ? 'Yes' : 'No'}</td>
        </tr>)}</tbody>
      </table></div>}
    <div className="pager">
      <button className="button button-secondary" disabled={!offset} onClick={() => setOffset(offset-size)}>Previous</button>
      {rows?.length ? <span>{offset+1}–{offset+rows.length}</span> : null}
      <button className="button button-secondary" disabled={!data || data.length <= size} onClick={() => setOffset(offset+size)}>Next</button>
    </div>
  </section>;
}
