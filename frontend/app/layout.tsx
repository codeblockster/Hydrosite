import type { ReactNode } from 'react';
import 'maplibre-gl/dist/maplibre-gl.css';
import './hydrosite.css';
import './globals.css';

export const metadata = { title: 'HydroSite · Nepal river atlas' };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en" data-theme="light"><body>{children}</body></html>;
}
