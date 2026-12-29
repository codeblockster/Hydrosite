import type {Basins,Status,Rivers,Inspection,Candidate} from './types';
async function get<T>(path:string,signal?:AbortSignal):Promise<T>{
 const response=await fetch('/api/v1/'+path,{signal,cache:'no-store'});
 if(!response.ok)throw Error('Data service unavailable ('+response.status+').');
 return response.json();
}
export const api={basins:(s?:AbortSignal)=>get<Basins>('basins',s),status:(s?:AbortSignal)=>get<Status>('model/status',s),rivers:(bbox:string,order:number,basin:string,s?:AbortSignal)=>get<Rivers>('rivers?experimental=true&'+new URLSearchParams({bbox,strahler_min:String(order),basin_id:basin}),s),inspect:(lat:number,lon:number,s?:AbortSignal)=>get<Inspection>('inspect?experimental=true&lat='+lat+'&lon='+lon,s),health:()=>get<{status:string}>('health'),candidates:(basin:string,offset:number,limit:number,signal:AbortSignal,excludeTrain=false,edsr=false)=>get<Candidate[]>('candidates?'+new URLSearchParams({experimental:"true",edsr:String(edsr),exclude_train:String(excludeTrain),basin_id:basin,offset:String(offset),limit:String(limit)}),signal)};
