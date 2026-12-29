# Kali Gandaki terrain pilot

The HydroBASINS level 12 catchment immediately upstream of the Devghat confluence on the western branch (4120837890) and its upstream network define the pilot. The 89 polygons total 11,728.2 km² by SUB_AREA. All 13,981,787 in-mask source pixels have coverage. The seven source tiles are listed in exclude.txt. The boundary includes the upstream catchment across administrative borders.

## Independent validation is pending

Original is Copernicus GLO-30, a surface model. Bicubic and EDSR are 2× upsampling products using the same aligned footprint. All files use geographic WGS84 with heights in metres referenced to EGM2008. The 0.5 arcsecond output spacing is nominally 15 m. It does not demonstrate 15 m effective resolution or bare-earth accuracy. context.tif is an unmasked processing intermediate. Use original.tif for the clipped data.

The existing phase4 EDSR training rule included western tiles. The separate heldout_model checkpoint was trained from scratch using model_integration/edsr.py, excluding all seven intersecting tiles. Seed 42, 2,240 training and 480 validation patches, best validation epoch 77. This model learns to reconstruct Copernicus elevations from 2×2 averages. It has no surveyed training targets. The metrics in heldout_model/terrain.json describe the separate eastern test tiles.

## Kali Gandaki reconstruction benchmark

Average adjacent source pixels in 2×2 blocks, reconstruct the original grid, and compare against original values. Errors are estimate minus reference in metres. Original is the target here. Nearest is a separate baseline.

|Method|MAE|RMSE|Bias|Reach drop MAE|Reach drop RMSE|Drop bias|
|---|---:|---:|---:|---:|---:|---:|
|Nearest|7.874|9.934|0.00012|4.871|6.809|-0.176|
|Bicubic|2.229|2.946|0.00005|2.104|2.840|-0.025|
|EDSR|1.667|2.221|-0.00027|1.476|2.045|-0.016|

Across 1,741 comparable reaches out of 1,742, drops are signed upstream minus downstream endpoint heights after applying the project orientation flags and bilinear sampling. The two drop_change_vs_original rows in metrics.csv describe changes at the finer spacing, not reconstruction errors. Approximate slopes use north–south spacing of 30.8 m and east–west spacing of 27.2 m. EDSR MAE rises from 0.985 m below 10 degrees to 2.347 m at 45 degrees or above. Elevation-band MAEs range from 1.375 to 1.779 m. See metrics.csv and reach_drops.csv for details.

## Independent comparison

Request documented RTK-GNSS ground elevations or a ground-classified LiDAR terrain model with survey date, vertical reference and uncertainties. Preserve original metadata. NASA ATL08 terrain profiles are an optional supplementary source for along-track checks. Obtain HDF5 granules from https://nsidc.org/data/atl08/versions/7 for 82.8791–84.4381 E and 27.7202–29.3337 N. Quality screening, segment footprint matching and vertical conversion are required before interpreting these as controls.

For screened point observations use controls_template.csv and save as controls.csv. Use WGS84 decimal degrees, unique IDs, EGM2008 orthometric metres and documented sources. For surveyed reach pairs supply the same reach_id with endpoint up and down. Never relabel ellipsoid heights as orthometric. Check acquisition dates, land cover and surface differences. The evaluator samples all grids at common coordinates, excludes missing observations and reports signed bias, MAE, RMSE and bands. It was smoke-tested with temporary inputs only. No independent metrics have been generated.

Run from the repository root using the data environment. The first three commands reproduce the pilot. Run the last command only after preparing controls.

    .\.venv-data\Scripts\python.exe -m research.kali.prepare
    .\.venv-data\Scripts\python.exe -m research.kali.train
    .\.venv-data\Scripts\python.exe -m research.kali.run
    .\.venv-data\Scripts\python.exe -m research.kali.evaluate

## ATL08 follow-up

All 356 subset files opened. After normalizing CMR suffixes, 17 of 373 catalog IDs have no local file. The 155 audit entries with missing components are absent beam groups. The other 1,981 groups contributed 923,388 segments. No missing group was treated as a zero measurement.

Run python research/kali/atl08.py D:\Downloads\ATL08_007-20261225_053652 and python -m research.kali.compare_atl08 in the project environment. geoid.tif is a regional window from https://cdn.proj.org/us_nga_egm08_25.tif. Subtract bilinearly sampled geoid undulation from ellipsoid height. Compare the 20 m terrain fits at their reported centers with bilinear grid samples. This is a point comparison with different spatial supports.

The exploratory screen requires in-basin centers, terrain photons present, height between 0 and 9000 m, snow-free land, no water, clear cloud and multiple scattering flags, at least five terrain photons and reported parent segment uncertainty between 0 and 2 m. This produced 3,152 observations from 69 files. The stricter comparison also requires terrain_flg=0 (reference DEM agreement). This condition may favor DEM agreement. It leaves 550 observations from 115 parent segments and 35 files at 192–1,447 m. Samples are clustered and exclude high mountains. Bias is raster minus ATL08.

|Screen|Method|MAE m|RMSE m|Bias m|
|---|---|---:|---:|---:|
|Strict|Original|1.354|2.967|0.856|
|Strict|Bicubic|1.311|2.902|0.734|
|Strict|EDSR|1.324|2.901|0.718|
|Broader|Original|2.572|5.029|2.007|
|Broader|Bicubic|2.374|4.837|1.656|
|Broader|EDSR|2.339|4.813|1.604|

The MAE ranking changes with screening. No clear advantage over bicubic is established. These satellite checks do not validate basin-wide accuracy, surveyed river drops or bare-earth correction.
