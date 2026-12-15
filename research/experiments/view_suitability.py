import json
r = json.load(open(r"C:\Users\kshit\Desktop\Projects\HydroSite AI\research\experiments\suitability_threshold.json"))
g = r["dev_results"]
def line(k):
    d = g[k]
    print("%-30s balacc=%.3f eqb=%.3f recall=%.3f prec=%.3f ap=%.3f roc=%.3f t=%.3f" % (
        k, d["balanced_accuracy"], d["equal_basin_balanced_accuracy"], d["positive_recall"],
        d["positive_precision"], d["pr_auc"], d["roc_auc"], d["threshold"]))
for k in ["GB8@0.5_dev", "GB8@tuned_dev", "RF8@tuned_dev", "logreg_BCE@tuned_dev", "logreg_BCE_classweight@tuned_dev"]:
    line(k)
print("tuned thr GB8", r["dev_tuning_thresholds"]["GB8"], "RF8", r["dev_tuning_thresholds"]["RF8"], "BCE", r["bce_thresholds"])
print("class weight eff pos:", r["dev_results"]["class_weight_from_trainfold"]["balanced_effective_pos_weight"])
a = r["archived_gb_0p5_test"]
print("archived GB@0.5 TEST balacc=%.3f eqb=%.3f ap=%.3f" % (a["balanced_accuracy"], a["equal_basin_balanced_accuracy"], a["pr_auc"]))
h = r["holdout_results"]
for k in ["GB8@0.5_test", "GB8@tuned_test", "RF8@tuned_test", "logreg_BCE@tuned_test", "logreg_BCE_classweight@tuned_test"]:
    d = h[k]
    print("%-30s balacc=%.3f eqb=%.3f t=%.3f" % (k, d["balanced_accuracy"], d["equal_basin_balanced_accuracy"], d["threshold"]))
