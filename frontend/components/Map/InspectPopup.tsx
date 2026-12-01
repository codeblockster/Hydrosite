import type {Inspection} from '../../lib/types';
export function popup(row:Inspection){
 const el=document.createElement('div');el.className='reach-popup';
 const title=document.createElement('strong');title.textContent='Reach '+row.source_segment_id;el.append(title);
 const values={'Tier':row.tier,'Sampled elevation':[row.terrain_min_m,row.terrain_max_m].map(v=>v?.toFixed(0)??'—').join(' – ')+' m','Drainage area':row.drainage_area_km2+' km²','Strahler order':row.ORD_STRA,'Screening score':row.screening_score?.toFixed(3)??'Unavailable','Click distance':Math.round(row.distance_m)+' m'};
 const list = document.createElement('dl');
 for (const [name, value] of Object.entries(values)) {
   const item = document.createElement('div');
   const term = document.createElement('dt');
   const detail = document.createElement('dd');
   term.textContent = name;
   detail.textContent = String(value);
   item.append(term, detail);
   list.append(item);
 }
 el.append(list);
 return el;
}
