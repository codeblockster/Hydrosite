import type { Map, GeoJSONSource } from 'maplibre-gl';
import { api } from '../../lib/api';

export const riverColor = '#269fcb';
export const riverWeight = (order: number) => Math.max(0.65, (order - 1) * 0.44);

export function riverLayer(map: Map, basin: string, feedback: (state: string) => void, edsr=false) {
  const field = edsr ? 'edsr_score' : 'proxy_score';
  map.addSource('rivers', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
  map.addLayer({
    id: 'rivers', type: 'line', source: 'rivers',
    paint: {
      'line-color': ['case',['has',field],['step',['get',field],'#8796ab',0.2,'#1689bd',0.8,'#00b58c',0.98,'#e79024'],riverColor], 'line-opacity': 0.92,
      'line-width': ['max', 0.65, ['*', 0.44, ['-', ['to-number', ['get', 'ORD_STRA'], 1], 1]]]
    }
  });
  const source = map.getSource<GeoJSONSource>('rivers')!;
  let timer: ReturnType<typeof setTimeout>;
  let request: AbortController;
  function refresh() {
    clearTimeout(timer);
    request?.abort();
    request = new AbortController();
    const { signal } = request;
    timer = setTimeout(async () => {
      try {
        feedback('Loading rivers…');
        const result = await api.rivers(map.getBounds().toArray().flat().join(','), map.getZoom() < 7 ? 4 : 1, basin, signal);
        if (signal.aborted) return;
        await source.setData(result);
        if (signal.aborted) return;
        feedback(result.truncated ? 'Showing part of the river network. Zoom in for detail.' :
          result.features.length ? '' : 'No reaches in this view.');
      } catch {
        if (!signal.aborted) feedback('River network unavailable.');
      }
    }, 180);
  }
  feedback('Loading rivers…');
  refresh();
  map.on('moveend', refresh);
  return () => {
    request?.abort();
    clearTimeout(timer);
    map.off('moveend', refresh);
    if (map.style) {
      map.removeLayer('rivers');
      map.removeSource('rivers');
    }
  };
}
