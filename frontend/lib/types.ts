import type {FeatureCollection,Geometry} from 'geojson';
export type Basin={basin_id:string;basin_name:string;tier:string;nepal_reaches:number;nepal_area_km2:number|null};
export type Basins=FeatureCollection<Geometry|null,Basin>;
export type Rivers=FeatureCollection<Geometry,{source_segment_id:number;ORD_STRA:number}>&{truncated:boolean};
export type Status={trained:boolean;independently_validated:boolean;labels:number;supervised_targets:number;observed_discharge_records:number;tier_counts:Record<string,number>;schema:object};
export type Inspection={suitability?:number;feasibility?:number;source_segment_id:number;terrain_min_m:number|null;terrain_max_m:number|null;basin_id?:string;drainage_area_km2:number|null;ORD_STRA:number|null;tier:string;screening_score:number|null;is_ml_prediction:boolean;distance_m:number;data_limitations:string[]};
export type Candidate=Pick<Inspection,'basin_id'|'suitability'|'feasibility'|'source_segment_id'|'tier'|'screening_score'|'is_ml_prediction'|'data_limitations'>;
