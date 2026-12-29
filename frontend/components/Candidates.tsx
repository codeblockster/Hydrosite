import { useCallback, useState } from 'react';
import TerrainComparison from './TerrainComparison';
import { api } from '../lib/api';
import { useResource } from '../lib/useResource';

const size = 25;
export default function Candidates({selected, select}: {selected:string; select:(id:string) => void}) {
  const [offset,setOffset] = useState(0);
  const [excludeTrain,setExcludeTrain] = useState(false);
  const [edsr,setEdsr] = useState(false);
  const [open,setOpen] = useState<number>();
  const load = useCallback((signal:AbortSignal) => api.candidates(selected,offset,size+1,signal,excludeTrain,edsr),[selected,offset,excludeTrain,edsr]);
  const {data,failed,retry} = useResource(load);
  const rows = data?.slice(0,size);
  const active=rows?.find(r=>r.source_segment_id===open);
  return <section className="surface-card section-card">
    <div className="panel-heading">
      <h2 className="card-title">Candidate reaches</h2>
      {selected && <button className="text-link" onClick={() => select('')}>Show all Nepal on map</button>}
    </div>
    {(rows?.[0]?.experimental || excludeTrain) && <>
      <p className="card-kicker">Select a reach ID to compare terrain profiles. Rankings use experimental suitability scores. Head estimates elevation range. Power assumes mean flow without losses. Original spread is the standard deviation of four original model scores.</p>
      <div className="pager">
        {rows?.[0]?.edsr_rank!=null && <select aria-label="Candidate ranking" className="terrain-choice" value={edsr?'edsr':'original'} onChange={e=>{setEdsr(e.target.value==='edsr');setOffset(0);setOpen(undefined);}}>
          <option value="original">Original ranking</option><option value="edsr">EDSR ranking</option>
        </select>}
        <label><input type="checkbox" checked={excludeTrain} onChange={e=>{setExcludeTrain(e.target.checked);setOffset(0);}}/> Hide training reaches</label>
        <a className="text-link" download href={'/api/v1/candidates/experimental.csv?'+new URLSearchParams({basin_id:selected,edsr:String(edsr),exclude_train:String(excludeTrain)})}>Download filtered CSV</a>
      </div>
    </>}
    {active && <section className="site-panel">
      <div className="panel-heading"><strong>Reach {active.source_segment_id} · {active.basin_id}</strong><button className="text-link" onClick={()=>setOpen(undefined)}>Close</button></div>
      <TerrainComparison row={active}/>
    </section>}
    {failed ? <p>Results unavailable. <button onClick={retry} className="link">Retry</button></p> :
      !rows ? <p>Loading candidates…</p> : !rows.length ? <p>No matching reaches.</p> :
      rows[0].experimental ? <div className="table-wrap"><table className="data-table">
        <thead><tr>{['Original #','EDSR #','Reach ID','Basin',edsr?'EDSR score':'Score','Head proxy (m)','Power (kW)','Original spread','Split','Report'].map(h=><th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map(r=><tr key={r.source_segment_id}>
          <td>#{r.nepal_rank?.toLocaleString('en')}</td><td>{r.edsr_rank ? '#'+r.edsr_rank.toLocaleString('en'):'—'}</td>
          <td>{r.edsr_rank ? <button className="text-link" onClick={()=>{setOpen(r.source_segment_id);requestAnimationFrame(()=>document.querySelector('.site-panel')?.scrollIntoView({block:'start'}));}}>{r.source_segment_id}</button>:r.source_segment_id}</td>
          <td><button className="text-link" onClick={()=>select(r.basin_id!)}>{r.basin_id}</button></td>
          <td>{(edsr?r.edsr_score:r.proxy_score)?.toFixed(6)}</td><td>{(edsr?r.edsr_head_m:r.proxy_head_m)?.toFixed(1)}</td>
          <td>{(edsr?r.edsr_power_kw:r.proxy_power_kw)?.toLocaleString('en',{maximumFractionDigits:1})}</td>
          <td>{r.model_spread?.toFixed(3)}</td><td>{r.split}</td><td>{r.edsr_rank && <a className="text-link" download href={'/api/v1/sites/'+r.source_segment_id+'/assessment.pdf'}>PDF</a>}</td>
        </tr>)}</tbody>
      </table></div> :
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
