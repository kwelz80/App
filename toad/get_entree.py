"""Print the Lunch Entree for a date (YYYY-MM-DD) from the NB HS lunch menu."""
import json, sys, urllib.request
ORG, MENU = 3925, 141538
day = sys.argv[1]
y, m, _ = day.split('-')
url = f"https://menus.healthepro.com/api/organizations/{ORG}/menus/{MENU}/year/{int(y)}/month/{int(m)}/date_overwrites"
req = urllib.request.Request(url, headers={"Accept": "application/json"})
data = json.load(urllib.request.urlopen(req, timeout=30))["data"]
for row in data:
    if row["day"] != day:
        continue
    s = json.loads(row["setting"])
    if s.get("days_off"):
        print("DAY OFF"); sys.exit(0)
    items = s["current_display"]; out = []; on = False
    for it in items:
        if it["type"] == "category":
            on = it["name"].strip().lower() == "lunch entree"
        elif on and it["type"] == "recipe":
            out.append(it["name"])
    print(" | ".join(out) if out else "NO ENTREE"); sys.exit(0)
print("NO MENU")
