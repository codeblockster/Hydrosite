import type {ReactNode} from 'react';
import 'leaflet/dist/leaflet.css';
import './globals.css';
export const metadata={title:'HydroSite AI · Nepal river atlas'};
export default function Layout({children}:{children:ReactNode}){
 return <html lang="en"><body><header><div className="brand"><span aria-hidden>≋</span> HydroSite <b>AI</b></div><div className="atlas">Nepal river atlas</div></header>{children}</body></html>
}
