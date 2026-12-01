import type {Status} from '../../lib/types';
export default function DataStatus({status:s}:{status?:Status}){return <section className="status"><h2>Data status</h2>{s?<><dl>{Object.entries({'Model trained':s.trained?'Yes':'No','Proxy-labeled reaches':s.labels.toLocaleString(),'Measured discharge records':s.observed_discharge_records}).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl><p>{Object.entries(s.tier_counts).map(([tier,n])=>n+' Tier '+tier).join(' · ')}</p></>:<p>Loading status…</p>}</section>}

