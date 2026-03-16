"""Quick test: run just the plan_node + gather_node to diagnose why findings = 0."""
import json
import sys
sys.path.insert(0, r"e:\osint_agent")

from config.settings import settings
from core.orchestrator import plan_node, gather_node
from core.state import InvestigationPhase

# Simulate initial state
state = {
    "mission": "Investigate jivansh.live",
    "available_modules": settings.get_available_modules(),
    "iteration_count": 0,
    "findings": [],
    "errors": [],
}

print("=" * 60)
print("STEP 1: PLANNING")
print("=" * 60)
plan_result = plan_node(state)
state.update(plan_result)

print(f"\nPhase: {state['phase']}")
print(f"Sub-tasks created: {len(state['sub_tasks'])}")
for t in state["sub_tasks"]:
    print(f"  - [{t.get('module')}] {t.get('description', '')[:80]}")
    print(f"    query: {json.dumps(t.get('query', {}))}")

print("\n" + "=" * 60)
print("STEP 2: GATHERING")
print("=" * 60)
gather_result = gather_node(state)
state.update(gather_result)

print(f"\nFindings: {len(state['findings'])}")
print(f"Errors: {len(state['errors'])}")

for i, f in enumerate(state["findings"]):
    print(f"\n  Finding {i+1}:")
    print(f"    Source: {f.get('source_module')} / {f.get('source_api')}")
    print(f"    Confidence: {f.get('confidence')}")
    data = f.get("data", {})
    print(f"    Data keys: {list(data.keys()) if isinstance(data, dict) else 'N/A'}")
    print(f"    Data preview: {json.dumps(data, default=str)[:200]}")

if state["errors"]:
    print("\nErrors:")
    for e in state["errors"]:
        print(f"  - {e}")

for t in state["sub_tasks"]:
    print(f"\n  Task [{t.get('id')}] module={t.get('module')} status={t.get('status')} error={t.get('error')}")
