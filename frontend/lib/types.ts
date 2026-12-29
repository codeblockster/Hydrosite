import type {FeatureCollection,Geometry} from 'geojson';
export type Basin={basin_id:string;basin_name:string;tier:string;nepal_reaches:number;nepal_area_km2:number|null};
export type Basins=FeatureCollection<Geometry|null,Basin>;
export type Rivers=FeatureCollection<Geometry,{source_segment_id:number;ORD_STRA:number}>&{truncated:boolean};
export type GaugeSummary={glofas?:{nse:number;bias_pct:number;modeled_q40:number;modeled_q95:number}|null;station_id:number;name:string;reach_id:number;days:number;missing_days:number;q40_m3s:number;q95_m3s:number};
export type Status={trained:boolean;independently_validated:boolean;labels:number;supervised_targets:number;observed_discharge_records:number;gauge_audit?:GaugeSummary[];tier_counts:Record<string,number>;schema:object};
export type Preview={edsr_rank?:number;edsr_score?:number;edsr_head_m?:number;edsr_power_kw?:number;original_drop_m?:number;edsr_drop_m?:number;tile_edge?:boolean;experimental?:boolean;proxy_score?:number;proxy_head_m?:number;proxy_power_kw?:number;nepal_rank?:number;model_spread?:number;split?:'train'|'val'|'test';proxy_positive?:boolean};
export type Inspection=Preview & {suitability?:number;feasibility?:number;source_segment_id:number;terrain_min_m:number|null;terrain_max_m:number|null;basin_id?:string;drainage_area_km2:number|null;ORD_STRA:number|null;tier:string;screening_score:number|null;is_ml_prediction:boolean;distance_m:number;data_limitations:string[]};
export type Candidate=Preview & Pick<Inspection,'basin_id'|'suitability'|'feasibility'|'source_segment_id'|'tier'|'screening_score'|'is_ml_prediction'|'data_limitations'>;
