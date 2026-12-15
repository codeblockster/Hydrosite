import json
r = json.load(open(r"C:\Users\kshit\Desktop\Projects\HydroSite AI\research\experiments\downstream_residual.json"))
print("Frozen variant:", r["frozen_variant"])
print("Cross-seed dev eqb head:", {k: round(v["copernicus_gross_head_proxy_m"], 2) for k, v in r["cross_seed_dev_equal_basin_mae"].items()})
print("Cross-seed dev eqb power:", {k: round(v["theoretical_power_proxy_kw"], 0) for k, v in r["cross_seed_dev_equal_basin_mae"].items()})
print("Winners:", r["winners"])
h = r["holdout"]
for k, v in h.items():
    hmae = v["copernicus_gross_head_proxy_m"]["equal_basin_mae"]
    pmae = v["theoretical_power_proxy_kw"]["equal_basin_mae"]
    print("  %s: head_eqb=%s power_eqb=%s" % (k, round(hmae, 2) if hmae else "NaN", round(pmae, 0) if pmae else "NaN"))
print("Direct proxy ref:", r["direct_proxy_reference"])
