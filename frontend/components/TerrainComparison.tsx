import { useCallback, useState } from 'react';
import type { Preview } from '../lib/types';
import { useResource } from '../lib/useResource';

type Samples = {original:number[];edsr:number[]};
const fmt = (v:number, digits:number) => v.toLocaleString('en',{maximumFractionDigits:digits,minimumFractionDigits:digits});

function Profile({id}:{id:number}) {
  const [index, setIndex] = useState(10);
  const load = useCallback(async (signal:AbortSignal):Promise<Samples> => {
    const response = await fetch('/api/v1/sites/'+id+'/profile',{signal});
    if (!response.ok) throw Error('Profile unavailable');
    return response.json();
  },[id]);
  const {data,failed,retry} = useResource(load);
  if(!data) return failed ? <button className="text-link" onClick={retry}>Retry elevation profile</button> : <p>Loading elevations…</p>;
  const values = [...data.original,...data.edsr];
  const min = Math.min(...values), max = Math.max(min+1,...values);
  const y = (v:number) => 122-108*(v-min)/(max-min);
  return <div className="elevation">
    <strong>Elevation profile · m</strong>
    <svg viewBox="0 0 320 144" role="img" aria-label="Original and EDSR elevation in metres along the reach" onPointerMove={e=>{
      const box=e.currentTarget.getBoundingClientRect();
      setIndex(Math.max(0,Math.min(20,Math.round(((e.clientX-box.left)*320/box.width-48)/13))));
    }}>
      {[0,.5,1].map(f=><g key={f}>
        <path d={'M48 '+(122-f*108)+'h260'} stroke="currentColor" opacity=".18"/>
        <text x="43" y={126-f*108} textAnchor="end">{fmt(min+f*(max-min),1)}</text>
        <text x={48+260*f} y="140" textAnchor="middle">{100*f}%</text>
      </g>)}
      <path d={'M'+(48+index*13)+' 10v115'} stroke="currentColor" opacity=".45"/>
      {(['original','edsr'] as const).map(k=><g key={k} className={k}>
        <polyline points={data[k].map((v,i)=>(48+13*i)+','+y(v)).join(' ')} stroke="currentColor" fill="none" strokeWidth="2" strokeDasharray={k==='edsr'?'5 3':undefined}/>
        <circle cx={48+index*13} cy={y(data[k][index])} r="3" fill="currentColor"/>
      </g>)}
    </svg>
    <input aria-label="Position along reach" type="range" min="0" max="20" value={index} onChange={e=>setIndex(+e.target.value)}/>
    <div className="profile-readout"><b>{index*5}%</b><span className="original">Original {fmt(data.original[index],1)} m</span><span className="edsr">EDSR {fmt(data.edsr[index],1)} m</span></div>
  </div>;
}

export default function TerrainComparison({row:r}:{row:Preview & {source_segment_id:number}}) {
  if(r.edsr_rank==null) return null;
  const metrics:[string,number,number,number][] = [
    ['Head (m)',r.proxy_head_m!,r.edsr_head_m!,2],
    ['Power (kW)',r.proxy_power_kw!,r.edsr_power_kw!,2],
    ['Score',r.proxy_score!,r.edsr_score!,6],
    ['Nepal rank',r.nepal_rank!,r.edsr_rank,0],
    ['Drop (m)',r.original_drop_m!,r.edsr_drop_m!,2]
  ];
  return <div className="terrain-compare">
    <strong>Terrain comparison · {r.split==='train'?'Training':r.split==='val'?'Validation':'Test'} reach</strong>
    <div className="terrain-scroll"><table>
      <thead><tr><th>Metric</th><th>Original</th><th>EDSR</th><th>Change</th></tr></thead>
      <tbody>{metrics.map(([name,a,b,n])=><tr key={name}><th>{name}</th><td>{fmt(a,n)}</td><td>{fmt(b,n)}</td><td>{a===b?'—':(b>a?'+':'')+fmt(b-a,n)}</td></tr>)}</tbody>
    </table></div>
    <Profile key={r.source_segment_id} id={r.source_segment_id}/>
    <p>EDSR estimates a 15 m grid from 30 m terrain. Head is an elevation range proxy. Power assumes no losses. Lower rank numbers are better.</p>
    {r.tile_edge && <p>Near a tile boundary. Reflected samples may affect this profile.</p>}
    <a className="button button-secondary" download href={'/api/v1/sites/'+r.source_segment_id+'/assessment.pdf'}>Download site assessment (PDF)</a>
  </div>;
}
