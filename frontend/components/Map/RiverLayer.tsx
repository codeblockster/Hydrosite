import L from 'leaflet';
import {api} from '../../lib/api';
export function riverLayer(map:L.Map,basin:string,feedback:(s:string)=>void){
 const layer=L.geoJSON(undefined,{interactive:false,style:f=>({color:'#16708b',weight:Math.max(.8,(f?.properties.ORD_STRA||1)*.45),opacity:.85})}).addTo(map);
 let timer:ReturnType<typeof setTimeout>, request:AbortController;
 function refresh(){clearTimeout(timer);request?.abort();request=new AbortController();const signal=request.signal;
 timer=setTimeout(async()=>{try{feedback('Loading rivers…');const data=await api.rivers(map.getBounds().toBBoxString(),map.getZoom()<8?4:1,basin,signal);if(signal.aborted)return;layer.clearLayers().addData(data);feedback(data.truncated?'Showing major reaches · zoom in for detail':'Click the map to inspect a reach')}
 catch(e){if(!signal.aborted)feedback(String(e))}},180)}
 map.on('moveend',refresh);refresh();return ()=>{request?.abort();clearTimeout(timer);map.off('moveend',refresh);layer.remove()}
}
