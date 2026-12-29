import { useCallback, useEffect, useRef, useState } from 'react';
import { AttributionControl, Map, Marker, NavigationControl, ScaleControl, type LngLat, type RasterTileSource } from 'maplibre-gl';

import { api } from '../../lib/api';
import type { Basins, Inspection } from '../../lib/types';
import { basinBounds, basinLayer, nationalBounds } from './BasinLayer';
import { riverColor, riverLayer, riverWeight } from './RiverLayer';
import ReachDetails from './InspectPopup';
import TierBadge from '../ui/TierBadge';

const cartoKey = process.env.NEXT_PUBLIC_MAP_API_KEY?.trim();

type Query = { point: LngLat; state: 'loading' | 'failed' | 'ready'; row?: Inspection };

export default function Viewer({ basins, selected, revision }: { basins?: Basins; selected: string; revision: number }) {
  const container = useRef<HTMLDivElement>(null);
  const [layout,setLayout] = useState(0);
  const [map, setMap] = useState<Map | null>(null);
  const [mapFailed, setMapFailed] = useState(false);
  const [tilesFailed, setTilesFailed] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const returnFocus = useRef<HTMLElement | null>(null);
  const [query, setQuery] = useState<Query | null>(null);
  const [riverMessage, setRiverMessage] = useState('Loading rivers…');
  const [edsr,setEdsr] = useState(false);
  const [retry, setRetry] = useState(0);
  const [legendOpen, setLegendOpen] = useState(false);

  const inspect = useCallback(async (point: LngLat, origin: HTMLElement) => {
    pending.current?.abort();
    const request = new AbortController();
    pending.current = request;
    returnFocus.current = origin;
    setLegendOpen(false);
    setQuery({ point, state: 'loading' });
    try {
      const row = await api.inspect(point.lat, point.lng, request.signal);
      if (!request.signal.aborted) setQuery({ point, state: 'ready', row });
    } catch {
      if (!request.signal.aborted) setQuery({ point, state: 'failed' });
    }
  }, []);

  function dismiss() {
    pending.current?.abort();
    setQuery(null);
    returnFocus.current?.focus({ preventScroll: true });
  }

  useEffect(() => {
    const node = container.current!;
    function tiles() {
      const style = document.documentElement.dataset.theme === 'dark' ? 'dark_all' : 'light_all';

      return ['https://basemaps.cartocdn.com/rastertiles/' + style + '/{z}/{x}/{y}.png' +
        '?key=' + encodeURIComponent(cartoKey!)];
    }
    let viewer: Map;
    try {
      viewer = new Map({
        container: node, attributionControl: false, bounds: nationalBounds, fitBoundsOptions: { padding: 25 },
        minZoom: 3, maxZoom: 15, renderWorldCopies: false,
        dragRotate: false, pitchWithRotate: false, maxPitch: 0,
        style: {
          version: 8,
          sources: cartoKey ? {
            carto: {
              type: 'raster', tiles: tiles(), tileSize: 256, maxzoom: 19,
              attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors © <a href="https://carto.com/attributions">CARTO</a>'
            }
          } : {},
          layers: cartoKey ? [{ id: 'carto', type: 'raster', source: 'carto' }] : []
        }
      });
    } catch {
      setMapFailed(true);
      return;
    }
    if (cartoKey) viewer.addControl(new AttributionControl({ compact: false, customAttribution: [] }));
    viewer.addControl(new NavigationControl({ showCompass: false }), 'top-right');
    viewer.addControl(new ScaleControl({ unit: 'metric' }), 'bottom-left');
    viewer.on('style.load', () => {
      viewer.addSource('relief', {type:'image',url:'/nepal-relief.webp',
        coordinates:[[80,31],[89,31],[89,26],[80,26]]});
      viewer.addLayer({id:'relief',type:'raster',source:'relief',paint:{
        'raster-opacity':['interpolate',['linear'],['zoom'],6,document.documentElement.dataset.theme === 'dark' ? .26 : .8,11,0]
      }});
      setMap(viewer);
    });
    viewer.on('click', e => inspect(e.lngLat, viewer.getCanvas()));
    viewer.on('error', e => {
      if ('sourceId' in e && e.sourceId === 'carto') setTilesFailed(true);
    });
    viewer.on('sourcedata', e => {
      if (e.sourceId === 'carto' && e.sourceDataType === 'content') setTilesFailed(false);
    });
    const theme = new MutationObserver(() => {
      if(cartoKey) viewer.getSource<RasterTileSource>('carto')?.setTiles(tiles());
      if(viewer.getLayer('relief')) viewer.setPaintProperty('relief','raster-opacity',
        ['interpolate',['linear'],['zoom'],6,document.documentElement.dataset.theme === 'dark' ? .26 : .8,11,0]);
    });
    theme.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    let width = node.clientWidth;
    const observer = new ResizeObserver(() => {
      viewer.resize();
      if (Math.abs(node.clientWidth-width)>80) {
        width=node.clientWidth;
        setLayout(n=>n+1);
      }
    });
    observer.observe(node);
    return () => {
      theme.disconnect();
      observer.disconnect();
      pending.current?.abort();
      viewer.remove();
    };
  }, [inspect]);

  useEffect(() => {
    if (basins && map) return basinLayer(map, basins, selected);
  }, [map, basins, selected]);

  const geometry = basins?.features.find(f => f.properties.basin_id === selected)?.geometry;
  useEffect(() => {
    pending.current?.abort();
    setQuery(null);
    map?.fitBounds(basinBounds(geometry), { padding: 25, animate: false, maxZoom: 15 });
  }, [map, selected, geometry, revision, layout]);

  useEffect(() => {
    if (map) return riverLayer(map, selected, setRiverMessage, edsr);
  }, [map, selected, retry, edsr]);

  const point = query?.point;
  useEffect(() => {
    if (!point || !map) return;
    const element = document.createElement('span');
    element.className = 'inspection-pin';
    const marker = new Marker({ element }).setLngLat(point).addTo(map);
    heading.current?.focus({ preventScroll: true });
    return () => { marker.remove(); };
  }, [map, point]);

  if (mapFailed) return <p role="alert">The map requires WebGL 2. Enable hardware acceleration and reload.</p>;
  const tiers = [...new Set(basins?.features.map(f => f.properties.tier) ?? [])].sort();
  return <>
    <div className="map-frame">
      <div className="map" ref={container} aria-label="Nepal river map. Use arrow keys to pan."/>
      {!cartoKey && <span className="tile-error" title="Set NEXT_PUBLIC_MAP_API_KEY to enable CARTO tiles">Local terrain</span>}
      {tilesFailed && <span className="tile-error" role="status">CARTO basemap unavailable</span>}
      {!query && <div className="key-control">
        <button className="key-toggle" aria-expanded={legendOpen} onClick={() => setLegendOpen(!legendOpen)}>Map key {legendOpen ? '−' : '+'}</button>
        {legendOpen && <div className="map-key"><strong>Experimental score</strong>
          {['Below 0.20','0.20 to <0.80','0.80 to <0.98','0.98 and above'].map((label,i) =>
            <div key={label}><i style={{background:['#8796ab','#1689bd','#00b58c','#e79024'][i],height:3}}/>{label}</div>)}
          <strong>River order · width</strong>
          {[2, 5, 8].map(order => <div key={order}><i style={{ background: riverColor, height: riverWeight(order) }}/>Strahler {order}</div>)}
          <p>Relief · Copernicus DEM GLO-30</p>
          {tiers.length > 0 && <><strong>Basin boundaries</strong>{tiers.map(t => <TierBadge key={t} tier={t}/>)}</>}
        </div>}
      </div>}
      {query && <section className="inspector" aria-label="Reach inspection" onKeyDown={e => { if (e.key === 'Escape') dismiss(); }}>
        <div className="inspect-head"><h2 ref={heading} tabIndex={-1}>Nearest reach</h2><button onClick={dismiss} aria-label="Close inspection">×</button></div>
        <div role="status">{query.state === 'ready' && <span className="sr-only">Reach {query.row?.source_segment_id} found.</span>}{query.state === 'loading' && 'Finding nearest reach…'}{query.state === 'failed' && <>Reach inspection unavailable. <button className="link" onClick={() => inspect(query.point, returnFocus.current!)}>Retry</button></>}</div>
        {query.row && <ReachDetails row={query.row}/>}
      </section>}
    </div>
    <div className="map-tools"><select className="terrain-choice" aria-label="Map suitability layer" value={edsr?'edsr':'original'} onChange={e=>setEdsr(e.target.value==='edsr')}>
      <option value="original">Original · 30 m</option><option value="edsr">EDSR · ~15 m</option></select><span role="status">{riverMessage === 'Loading rivers…' ? '' : riverMessage || (selected && !geometry ? 'No boundary available for this group.' : 'Select a point to inspect a reach.')}</span>
      {riverMessage === 'Loading rivers…' && <span aria-hidden="true">Loading rivers…</span>}
      {riverMessage === 'River network unavailable.' && <button className="link" onClick={() => setRetry(i => i + 1)}>Retry</button>}
      <button className="inspect-center" disabled={!map} onClick={e => { if (map) inspect(map.getCenter(), e.currentTarget); }}>Inspect map center</button>
    </div>
  </>;
}
