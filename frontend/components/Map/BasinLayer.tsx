import L from 'leaflet';
import type {Basins} from '../../lib/types';
import {colors} from '../ui/TierBadge';
export function basinLayer(map:L.Map,basins:Basins,selected:string){
 const layer=L.geoJSON(basins,{style:f=>({color:colors[f?.properties.tier]||'#888',weight:selected===f?.properties.basin_id?3:1,fillOpacity:.09}),interactive:false}).addTo(map);
 if(selected){const f=basins.features.find(x=>x.properties.basin_id===selected);if(f?.geometry)map.fitBounds(L.geoJSON(f).getBounds(),{padding:[16,16]})}
 else map.fitBounds([[26.25,80],[30.5,88.3]]);
 return layer;
}
