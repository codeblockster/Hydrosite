import {useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import {api} from '../../lib/api';
import type {Basins} from '../../lib/types';
import {basinLayer} from './BasinLayer';
import {riverLayer} from './RiverLayer';
import {popup} from './InspectPopup';
export default function Viewer({basins,selected}:{basins?:Basins;selected:string}){
 const container=useRef<HTMLDivElement>(null),instance=useRef<L.Map|null>(null);
 const [message,feedback]=useState('Loading map…');
 useEffect(()=>{const map=L.map(container.current!).setView([28.2,84.2],7);instance.current=map;
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);
 let pending:AbortController;map.on('click',async e=>{pending?.abort();pending=new AbortController();const signal=pending.signal;try{const row=await api.inspect(e.latlng.lat,e.latlng.lng,signal);if(!signal.aborted)L.popup().setLatLng(e.latlng).setContent(popup(row)).openOn(map)}catch(err){if(!signal.aborted)feedback(String(err))}});
 const observer=new ResizeObserver(()=>map.invalidateSize());observer.observe(container.current!);
 return ()=>{pending?.abort();observer.disconnect();map.remove();instance.current=null}},[]);
 useEffect(()=>{if(instance.current&&basins){const layer=basinLayer(instance.current,basins,selected);return ()=>{layer.remove()}}},[basins,selected]);
 useEffect(()=>{if(instance.current)return riverLayer(instance.current,selected,feedback)},[selected]);
 return <><div className="map" ref={container} aria-label="Nepal hydrological map"/><div className="map-message" role="status">{message}</div></>
}
