import {useState} from 'react';
import BasinList from './BasinList';
import DataStatus from './DataStatus';
import type {Basins,Status} from '../../lib/types';
export default function Sidebar(props:{basins?:Basins;status?:Status;selected:string;select:(s:string)=>void}){
 const [open,toggle]=useState(true);
 return <><button className="toggle" aria-expanded={open} onClick={()=>toggle(!open)}>{open?'Hide inventory':'Show inventory'}</button>{open&&<nav><DataStatus status={props.status}/><BasinList {...props}/></nav>}</>
}
