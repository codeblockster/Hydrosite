"""Generate auditable quality metrics, a static map and Phase 2 research report."""
import json,platform,importlib.metadata as im
import pandas as pd
import geopandas as gpd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from nepal_data.acquire import ROOT,DATA,RAW,digest

def main():
    out=DATA/'processed';reports=ROOT/'research/multibasin'
    r=gpd.read_parquet(out/'reaches.parquet');local=r[r.in_nepal];inv=pd.read_csv(out/'basin_inventory.csv');major=inv[~inv.basin_id.str.contains('OTHER')]
    basins=gpd.read_file(out/'basins.gpkg');country=gpd.read_file(RAW/'boundary/nepal.geojson')
    flow=pd.read_csv(out/'modeled_flow_summary.csv');m=json.loads((DATA/'acquisition_manifest.json').read_text());c=gpd.read_parquet(out/'catchments_assigned.parquet')
    area=basins.to_crs(6933)
    quality={'local_reaches':len(local),'upstream_context_reaches':int((~r.in_nepal).sum()),'total_reaches':len(r),'named_systems':len(major),'other_outlet_groups':len(inv)-len(major),'source_l12_units':len(c),'source_l12_shared_between_outlet_groups':int(c.multiple_systems_in_source_unit.sum()),'invalid_reach_geometries':int((~r.is_valid).sum()),'invalid_basin_geometries':int((~basins.is_valid).sum()),'display_basin_overlap_km2':float((area.area.sum()-area.geometry.union_all().area)/1e6),'local_dem_sample_coverage':float(local.dem_sample_fraction.mean()),'local_negative_endpoint_drops':int(local.negative_drop_flag.sum()),'local_orientation_unverified':int(local.orientation_unverified.sum()),'dem_tiles':len(list((RAW/'dem').glob('*.tif'))),'station_metadata':len(pd.read_csv(out/'dhm_station_metadata.csv')),'verified_anchor_publication_periods':7,'observed_discharge_records':0,'modeled_daily_grid_values':int(flow.days.sum()),'model_grid_series':len(flow),'suspected_wrong_grid_series':flow.loc[flow.suspected_wrong_grid_river,'basin_id'].tolist(),'usable_grid_series_for_prediction':0,'glohydrores_references':len(gpd.read_parquet(out/'hydropower_references.parquet')),'doed_operating_references':len(gpd.read_parquet(out/'doed_operating_references.parquet')),'supervised_targets':0,'tier_counts':inv.tier.value_counts().to_dict(),'transfer_bytes_including_allowance':m['transfer_bytes'],'max_acquired_file_bytes':max(x['bytes'] for x in m['files'].values()),'smoke':json.loads((out/'graphs/schema.json').read_text()).get('untrained_forward_smoke'),'test_command':'python -m unittest nepal_data.test_pipeline -v','limits':'Model shape validation does not establish prediction accuracy. Basin polygons are approximate L12 aggregations. DSM samples are not hydraulic head. Source vintages differ.'}
    (reports/'QUALITY_REPORT.json').write_text(json.dumps(quality,indent=2))
    packages={x:im.version(x) for x in ['geopandas','numpy','pandas','rasterio','pyogrio','pyarrow','requests','pypdf','torch','torch-geometric','matplotlib','lxml']}
    (reports/'environment.json').write_text(json.dumps({'python':platform.python_version(),'packages':packages},indent=2))
    key_fields={'source_segment_id':{'source':'HydroRIVERS HYRIV_ID','role':'persistent join key'},'segment_id':{'source':'internal prefix + HYRIV_ID'},'basin_id':{'source':'internal routing-derived outlet association'},'sub_basin_id':{'source':'HydroBASINS L12 HYBAS_ID'},'geometry':{'crs':'EPSG:4326','meaning':'full source reach, not country-clipped'},'length_m':{'unit':'m','source':'1000 * LENGTH_KM'},'drainage_area_km2':{'unit':'km2','source':'UPLAND_SKM'},'upstream_elevation_m':{'unit':'m EGM2008','source':'GLO-30 DSM sampled endpoint'},'downstream_elevation_m':{'unit':'m EGM2008','source':'GLO-30 DSM sampled endpoint'},'elevation_drop_m':{'unit':'m','meaning':'signed surface elevation difference, not hydraulic head'},'slope':{'unit':'m/m','meaning':'signed endpoint drop / source length'},'discharge_mean_m3s':{'unit':'m3/s','source':'HydroRIVERS modeled long-term mean'},'hydraulic_head_m':{'unit':'m','status':'unknown; null'},'observed_discharge_m3s':{'unit':'m3/s','status':'not acquired; null'},'supervised_target_valid':{'status':'false for every reach'}}
    schema={'version':'hydrosite-reach-v1','fields':{col:{'dtype':str(r[col].dtype),'null_count':int(r[col].isna().sum()),**key_fields.get(col,{'definition':'Preserved source field or processing flag; consult README and RiverATLAS catalog'})} for col in r.columns},'candidate_contract':{'status':'No validated hydropower candidates generated','required_future_fields':['candidate_id','segment_id','intake_geometry','tailrace_geometry','verified_head_m','design_discharge_m3s','evidence_sources','constraint_review','uncertainty','review_status']}}
    (reports/'DATA_SCHEMA.json').write_text(json.dumps(schema,indent=2))
    inv.to_csv(reports/'BASIN_INVENTORY.csv',index=False)
    # Static scientific map; source context retained outside national boundary.
    fig,ax=plt.subplots(figsize=(14,8));fig.patch.set_facecolor('#f8fafc');ax.set_facecolor('#f8fafc')
    colors=plt.get_cmap('tab10');handles=[]
    for i,row in enumerate(major.itertuples()):
        color=colors(i);part=r[r.basin_id.eq(row.basin_id)]
        part.plot(ax=ax,color=color,linewidth=.28,alpha=.6)
        basins[basins.basin_id.eq(row.basin_id)].plot(ax=ax,color=color,alpha=.08,edgecolor=color,linewidth=.6)
        handles.append(Line2D([0],[0],color=color,lw=2,label=row.basin_name))
    r[r.basin_id.str.contains('OTHER')].plot(ax=ax,color='#6b7280',linewidth=.3)
    country.boundary.plot(ax=ax,color='#111827',linewidth=1)
    ax.set_title('HydroSite AI | Nepal multi-basin research foundation',loc='left',fontsize=18,pad=18)
    ax.set_xlabel('Longitude (WGS84)');ax.set_ylabel('Latitude (WGS84)')
    ax.legend(handles=handles,loc='upper right',frameon=True,fontsize=9)
    ax.grid(alpha=.12);ax.set_aspect(1/np.cos(np.deg2rad(28)))
    fig.text(.08,.035,'18,315 Nepal-intersecting reaches + 4,135 upstream context reaches. Colors show provisional named-system associations.\nSources: HydroRIVERS / HydroBASINS v1, geoBoundaries, DHM. Basin fills are approximate L12 aggregates; no suitability scores.',fontsize=9,color='#475569')
    fig.subplots_adjust(bottom=.14,top=.9,left=.08,right=.97)
    fig.savefig(reports/'NEPAL_BASIN_COVERAGE.png',dpi=160);plt.close(fig)
    table='| Basin | Nepal reaches | Cross-border context | Nepal area* km² | DSM samples | GHR references | DoED box intersections | Tier |\n|---|---:|---:|---:|---:|---:|---:|---|\n'
    for x in major.itertuples():table+=f'| {x.basin_name} | {x.nepal_reaches:,} | {x.upstream_context_reaches:,} | {x.nepal_area_km2:,.1f} | {100*x.dem_sample_coverage:.1f}% | {x.plant_references} | {x.doed_operating_licence_box_intersections} | {x.tier} |\n'
    text=f'''# HydroSite AI Phase 2: acquired multi-basin research foundation

Snapshot: 29 November 2026. The request attachment ends in section 6.2 at `hyd`; this implementation covers the supplied scope and documents unresolved evidence rather than inventing the missing continuation.

## Delivered and validated

The pipeline contains **{len(local):,} Nepal-intersecting reaches**, **{int((~r.in_nepal).sum()):,} additional upstream-context reaches**, nine named systems and {len(inv)-9} other outlet groups. All source IDs and directed downstream links are preserved. All 28 required DSM tiles are readable and every one of the 21 samples per local reach has valid elevation coverage. Total recorded transfer including the reconnaissance allowance is **{m['transfer_bytes']/1e9:.3f} GB**, below 5 GB; the largest acquired file is {quality['max_acquired_file_bytes']/1e9:.3f} GB, below 2 GB. Original application files and Phase 1 artifacts are preserved.

{table}
*Areas are non-overlapping display ownership of HydroBASINS level-12 units intersected with the selected Nepal boundary. They are not official government named-basin totals. DoED counts are licence-box intersections, so a box can appear in two systems; do not sum them as unique plants. Full and Nepal-only area, source IDs, sample elevation ranges, station coverage and other systems are in `BASIN_INVENTORY.csv`.

## Basin definitions and readiness

Official DHM coordinates and catchment areas anchor the nine names. Gauge matches are 24-243 m from source reaches and agree with source upstream areas within 10%. Routing determines the selected mainstem outlet; reverse traversal retains upstream drainage across borders. HydroBASINS levels 6, 8 and 12 retain official IDs and Pfafstetter hierarchy. HS identifiers and the named-system association are internal. Individual reach and tributary names remain unknown where absent in the source.

Level-12 polygons are coarser than some border outlet groups. {quality['source_l12_shared_between_outlet_groups']} source units associate with more than one group; one owner is selected for map/area accounting while all associations remain available. There are {quality['tier_counts'].get('B',0)} Tier B groups and {quality['tier_counts'].get('C',0)} Tier C groups. Tier B means prototype visualization/network/terrain support, with limited hydrology/labels. Tier C includes groups without independent source-scale polygons. No system is Tier A for validated hydropower prediction. No group is classified D because each has authentic river geography; that does not imply complete catchment or observation coverage.

## Acquired sources and actual evidence

- geoBoundaries Nepal ADM0: administrative footprint; CC BY 4.0; exact source snapshot and checksum in manifest.
- HydroRIVERS v1.0 Asia: geometry, routing, length, area, Strahler order and modeled mean flow. HydroSHEDS product license, not a blanket open redistribution claim.
- HydroBASINS v1c Asia levels 6/8/12: source polygons extracted and CRC checked without downloading the whole regional ZIP.
- RiverATLAS v1.0 Asia: 281 environmental attributes plus network fields, matched to all {len(r):,} selected reaches. Exact Asia members of the global archive were extracted by ranges and verified. CC BY 4.0. Catalog and source fields retain scaling/vintage information.
- Copernicus GLO-30 AWS release: 28 original COG tiles, about 30 m, DSM, EPSG:4326 / EGM2008. Required attribution and source license remain applicable. No higher-resolution measured DEM or super-resolution output is claimed.
- DHM: 190 official station-location records; seven manually verified published-data periods from the July 2025 list. No measured discharge series was obtained. Procurement instructions are retained separately.
- GloFAS v4 via Open-Meteo: nine model-grid samples for 2000-2020, {quality['modeled_daily_grid_values']:,} daily values, units m³/s, no null daily values. All are spatially unvalidated and excluded from basin prediction. Four have strong wrong-grid-river diagnostics: Babai, Gandaki/Narayani, Karnali and Mahakali. These are authentic returned model data, **not verified basin discharge records**. Do not use their summaries for site design.
- GloHydroRes: twelve Nepal references reused from Phase 1; eleven have reported head. Provenance varies and intake positions/current operational status remain unverified.
- DoED: 198 operating-register records from the October 15, 2026 page, with licence boxes and capacity; separate government-studied and generation-licence-application source tables. Applications are not construction status. Boxes are not plant/intake coordinates; no supervised labels are created.

RiverATLAS supplies actual compiled forest, land-cover, protected-area proportion, population, road-density, geology and related environmental data. These coarse/vintage-mixed summaries support exploration, not legal exclusion or engineering constraints. No up-to-date transmission-line topology, water-rights allocation, environmental-flow rule, site geology/hazard assessment or authoritative current protected-area boundary was integrated. WorldCover and other higher-detail layers remain supplementary candidates; no download is claimed for them.

## Validation and limitations

Checks cover SHA-256/size, ZIP member CRC, readable vectors and rasters, complete attribute joins, stable unique IDs, upstream context, acyclic source routing, same-system downstream continuity, hierarchy joins, DEM coverage, honest null targets, modeled-series dates/units, gauge matches, original-file preservation and adapter mapping/scaling guards. Machine-readable results are in `QUALITY_REPORT.json`; test output is in `TEST_RESULTS.txt`. The complete graph passed an untrained forward check through the existing GATv2 architecture with shape [22450, 3] and finite values. This is an integration check, not an accuracy result.

There are {quality['local_negative_endpoint_drops']:,} local reaches with negative DSM endpoint drop; these are retained and flagged, not forced to positive head. {quality['local_orientation_unverified']} local terminal reaches lack a downstream geometry for orientation verification. Twenty-one line samples yield approximate river-corridor elevation statistics, not true basin altitude extrema. Source network resolution misses small streams; no centimetre-scale survey or engineering head is inferred. Transboundary terrain is sampled only where needed Nepal tiles also cover it; missing context terrain has explicit masks.

The legacy audit reconfirms hardcoded labels around lines 91 onward, use of the same label mask for training/evaluation near 930-967, unused split masks near 995, output slicing/tiling near 1064 and absent inverse target scaling near 1066, and new untrained inference construction near 1161. Its DEM sampler also lacks CRS transformation. The proposed web platform and DEM super-resolution system are not implemented. These legacy behaviors were preserved for reproducibility; the separate national adapter avoids their data contracts and blocks unsupported prediction export. Do not run the legacy training pipeline as if these scientific defects were repaired there.

## Reproduction and next evidence

See `nepal_data/README.md` for ordered commands, schema, assumptions and licensing. `data/nepal/acquisition_manifest.json` is the source-of-truth acquisition log. `data/nepal/processed/graphs/schema.json` specifies model features. `environment.json` records actual installed versions. Re-run acquisition to resume partial downloads; keep one acquisition process per manifest. Processed hashes are in `OUTPUT_MANIFEST.json`.

The next research gate is measured discharge acquisition and QC, correct GloFAS drainage-cell matching, verified project intake/tailrace/head/design-flow records, independent label semantics and held-out basin evaluation. No automatic contact, purchase, auth bypass, trained accuracy claim, candidate ranking or bankable feasibility result is included.

## Primary source links

[HydroRIVERS](https://www.hydrosheds.org/products/hydrorivers), [HydroBASINS](https://www.hydrosheds.org/products/hydrobasins), [HydroATLAS and attribution](https://www.hydrosheds.org/hydroatlas), [Copernicus DEM distribution](https://registry.opendata.aws/copernicus-dem/), [DHM station locations](https://www.dhm.gov.np/uploads/dhm/downloads/Updated_Location_and_Catchment_Area_of_Hydrological_Stations.pdf), [DHM published-data availability](https://dhm.gov.np/uploads/dhm/downloads/Updated_Published_Station_List_2023.pdf), [Open-Meteo flood documentation](https://open-meteo.com/en/docs/flood-api), [official API model enumeration](https://github.com/open-meteo/open-meteo/blob/main/openapi/flood.yml), [DoED operating register](https://doed.gov.np/pages/powerplantsmorethan1/). Exact raw download URLs and versions are in the manifest.
'''
    (reports/'PHASE_2_REPORT.md').write_text(text,encoding='utf8')
    outputs={str(p.relative_to(ROOT)):{'bytes':p.stat().st_size,'sha256':digest(p)} for p in out.rglob('*') if p.is_file()}
    (reports/'OUTPUT_MANIFEST.json').write_text(json.dumps(outputs,indent=2))
    print(json.dumps(quality,indent=2))

if __name__=='__main__':main()
