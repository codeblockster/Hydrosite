import { LngLatBounds, Marker, type Map } from 'maplibre-gl';
import type { Geometry } from 'geojson';
import type { Basins } from '../../lib/types';
import { tierColor } from '../ui/TierBadge';

export const nationalBounds = new LngLatBounds([80, 26.25, 88.3, 30.5]);

export function basinBounds(geometry?: Geometry | null) {
  if (!geometry || (geometry.type !== 'Polygon' && geometry.type !== 'MultiPolygon')) return nationalBounds;
  const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
  const bounds = new LngLatBounds();
  for (const polygon of polygons) {
    for (const [lng, lat] of polygon[0] ?? []) bounds.extend([lng, lat]);
  }
  return bounds.isEmpty() ? nationalBounds : bounds;
}

export function basinLayer(map: Map, basins: Basins, selected: string) {
  const data = {
    type: 'FeatureCollection' as const,
    features: basins.features.filter(f => f.geometry).map(f => ({
      ...f, properties: { ...f.properties, color: tierColor(f.properties.tier) }
    }))
  };
  map.addSource('basins', { type: 'geojson', data });
  const before = map.getLayer('rivers') ? 'rivers' : undefined;
  map.addLayer({
    id: 'basin-fill', type: 'fill', source: 'basins',
    paint: {
      'fill-color': ['get', 'color'],
      'fill-opacity': ['case', ['==', ['get', 'basin_id'], selected], 0.25, 0.07]
    }
  }, before);
  map.addLayer({
    id: 'basin-outline', type: 'line', source: 'basins',
    paint: {
      'line-color': ['get', 'color'],
      'line-width': ['case', ['==', ['get', 'basin_id'], selected], 2.5, 1]
    }
  }, before);
  const labels: Marker[] = [];
  for (const feature of data.features) {
    if (selected || feature.properties.nepal_reaches < 3000) continue;
    const element = document.createElement('span');
    element.className = 'basin-label';
    element.textContent = feature.properties.basin_name;
    labels.push(new Marker({ element }).setLngLat(basinBounds(feature.geometry).getCenter()).addTo(map));
  }
  return () => {
    labels.forEach(label => label.remove());
    if (!map.style) return;
    map.removeLayer('basin-outline');
    map.removeLayer('basin-fill');
    map.removeSource('basins');
  };
}
