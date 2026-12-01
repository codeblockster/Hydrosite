import type {Basins} from '../../lib/types';
import TierBadge from '../ui/TierBadge';
export default function BasinList({basins,selected,select}:{basins?:Basins;selected:string;select:(s:string)=>void}){
 const items=(basins?.features||[]).map(f=>f.properties);
 const row=(b:typeof items[number])=><button className={'basin '+(selected===b.basin_id?'active':'')} key={b.basin_id} onClick={()=>select(b.basin_id)}><span><strong>{b.basin_id.includes('OTHER')?b.basin_id:b.basin_name}</strong><label>{b.nepal_reaches.toLocaleString()} reaches · {b.nepal_area_km2?.toLocaleString(undefined,{maximumFractionDigits:0})??'Unknown'} km²</label></span><TierBadge tier={b.tier}/></button>;
 return <section className="list"><h2>River basins</h2><button className="reset" onClick={()=>select('')}>Show all Nepal</button>{items.filter(b=>!b.basin_id.includes('OTHER')).map(row)}<details><summary>Other outlet groups</summary>{items.filter(b=>b.basin_id.includes('OTHER')).map(row)}</details></section>
}
