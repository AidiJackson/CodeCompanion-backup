# Constructor Error Analysis
*Generated: 2025-08-30T10:08Z*

## Error Categories Identified

### 1. 🎯 **PATTERN A: Example Instance Construction** (Most Common)
**Root Cause**: Example instances missing fields that became required  
**Pattern**: `EXAMPLE_X = ClassName(...)` missing required args  
**Scope**: 16+ errors in schemas/

**Examples:**
```python
# schemas/routing.py:436 - Missing max_cost_per_task, max_latency_ms
EXAMPLE_ROUTER = ModelRouter(available_models=MODEL_CAPABILITIES)

# schemas/ledgers.py:318 - Missing timing fields  
EXAMPLE_TASK_LEDGER = TaskLedger(
    task_id="task-001",
    # Missing: estimated_duration, actual_duration, started_at, completed_at
)
```

**Quick Fix Strategy**: Add missing fields with sensible defaults to example instances

### 2. 🔄 **PATTERN B: Optional[...] = None Issues** (Widespread)
**Root Cause**: More `= None` sites that need `Optional[...]`  
**Pattern**: `param: Type = None` → `param: Optional[Type] = None`  
**Scope**: 15+ errors in utils/

**Examples:**
```python
# utils/file_manager.py:24
def __init__(self, base_directory: str = None):  # ❌
def __init__(self, base_directory: Optional[str] = None):  # ✅

# utils/helpers.py:503  
features: List[str] = None  # ❌
features: Optional[List[str]] = None  # ✅
```

**Quick Fix Strategy**: Same surgical Optional[...] approach as before

### 3. ⚠️ **PATTERN C: Union-Attr Issues** (Lower Priority)  
**Root Cause**: More null-safety issues in scripts/  
**Pattern**: Accessing attributes on potentially None values  
**Scope**: 5+ errors in scripts/

**Example:**
```python
# scripts/launch_claude_code.py:33
p.stdin.write(BOOT + "\n")  # stdin might be None
```

### 4. 📦 **PATTERN D: Dict/Object Type Issues** (Complex)
**Root Cause**: "object" types where specific types expected  
**Pattern**: Generic object annotations need refinement  
**Scope**: 10+ errors in utils/

## Recommended Attack Order

### Phase 1: Example Instance Fixes (High Impact, Low Risk)
- Fix `EXAMPLE_ROUTER` constructor in schemas/routing.py
- Fix `EXAMPLE_TASK_LEDGER` constructor in schemas/ledgers.py  
- Fix `WorkItem` examples
- **Expected**: ~16 errors → ~11 errors

### Phase 2: utils/ Optional[...] Wave (Pattern Repeat)
- Apply same Optional[...] surgical fixes to utils/file_manager.py
- Apply to utils/helpers.py 
- **Expected**: ~11 errors → ~5 errors

### Phase 3: Cleanup Remaining (As Needed)
- Union-attr null guards in scripts/ (if priority)
- Dict/object type refinements (if priority)

## Key Insight
**Pattern A (example instances) represents the fastest wins** - these are isolated test/documentation objects that can be fixed with simple parameter additions without affecting real runtime behavior.

## Next Command
Ready to start with Pattern A fixes - the example instances in schemas/ files.