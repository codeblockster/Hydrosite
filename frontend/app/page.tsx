'use client';
import {useEffect,useState} from 'react';
import Map from '../components/Map/MapContainer';
import Sidebar from '../components/Sidebar/Sidebar';
import WarningBanner from '../components/ui/WarningBanner';
import {api} from '../lib/api';
import type {Basins,Status} from '../lib/types';
export default function Home(){
 const [basins,B]=useState<Basins>(),[status,S]=useState<Status>(),[error,E]=useState(''),[selected,select]=useState('');
 useEffect(()=>{const controller=new AbortController();Promise.all([api.basins(controller.signal),api.status(controller.signal)]).then(([b,s])=>{B(b);S(s)}).catch(e=>{if(!controller.signal.aborted)E(e.message)});return ()=>controller.abort()},[]);
 return <main><Sidebar basins={basins} status={status} selected={selected} select={select}/><section className="canvas">{error&&<aside role="alert">{error}</aside>}{status&&!status.independently_validated&&<WarningBanner/>}<Map basins={basins} selected={selected}/></section></main>
}
// TODO: Phase 4 — candidate ranking and AHP controls require validated outputs and reviewed weights.
// TODO: Phase 4 — DEM comparison and super-resolution require independent reference terrain.
