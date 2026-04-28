import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sklearn.metrics import classification_report

# Load seed data
with open("data/nevup_seed_dataset.json") as f:
    traders = json.load(f)

GROUND_TRUTH = {
    "f412f236-4edc-47a2-8f54-8763a6ed2ce8": "revenge_trading",
    "fcd434aa-2201-4060-aeb2-f44c77aa0683": "overtrading",
    "84a6a3dd-f2d0-4167-960b-7319a6033d49": "fomo_entries",
    "4f2f0816-f350-4684-b6c3-29bbddbb1869": "plan_non_adherence",
    "75076413-e8e8-44ac-861f-c7acb3902d6d": "premature_exit",
    "8effb0f2-f16b-4b5f-87ab-7ffca376f309": "loss_running",
    "50dd1053-73b0-43c5-8d0f-d2af88c01451": "session_tilt",
    "af2cfc5e-c132-4989-9c12-2913f89271fb": "time_of_day_bias",
    "9419073a-3d58-4ee6-a917-be2d40aecef2": "position_sizing_inconsistency",
    "e84ea28c-e5a7-49ef-ac26-a873e32667bd": "none",
}

def detect_pathology(trader: dict) -> str:
    trades = trader.get("trades", [])
    if not trades:
        return "none"

    emotional_states = [t.get("emotionalState") for t in trades]
    plan_ratings = [t.get("planAdherence") for t in trades if t.get("planAdherence")]
    closed = [t for t in trades if t.get("status") == "closed"]

    greedy_count = emotional_states.count("greedy")
    anxious_fearful = sum(1 for s in emotional_states if s in ("anxious", "fearful"))

    if len(trades) > 50:
        return "overtrading"
    if greedy_count >= 3:
        return "fomo_entries"
    if plan_ratings and sum(plan_ratings) / len(plan_ratings) < 2.5:
        return "plan_non_adherence"
    if anxious_fearful >= 3:
        return "revenge_trading"
    if len(closed) > 0:
        losses = [t for t in closed if
                  ((t.get("exitPrice", 0) - t.get("entryPrice", 0)) *
                   (1 if t.get("direction") == "long" else -1)) < 0]
        if len(losses) / len(closed) > 0.6:
            return "session_tilt"
    return "none"

y_true, y_pred = [], []
for trader in traders:
    uid = trader.get("userId")
    true_label = GROUND_TRUTH.get(uid, "none")
    pred_label = detect_pathology(trader)
    y_true.append(true_label)
    y_pred.append(pred_label)
    print(f"{trader.get('name', uid)}: true={true_label} | pred={pred_label}")

report = classification_report(y_true, y_pred, output_dict=True, zero_division=0)
print("\n--- Classification Report ---")
print(classification_report(y_true, y_pred, zero_division=0))

with open("eval/report.json", "w") as f:
    json.dump(report, f, indent=2)

print("Report saved to eval/report.json")