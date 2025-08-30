# Phase 3 Triage: Error Pattern Analysis
*Generated: 2025-08-30T10:32Z*

## Error Category Breakdown

### **PATTERN D: "object" Typing Issues** (HIGH IMPACT - 15+ errors)
**Root Cause**: Dictionaries typed as `object` instead of specific types  
**Location**: Primarily `core/learning_engine.py`, some utils/  
**Fix Strategy**: Add proper Dict type annotations

**Examples:**
```python
# core/learning_engine.py:454 - object has no attribute "append"
stats["quality_scores"].append(decision.quality_score)
# Fix: stats should be Dict[str, List[float]] not object

# core/learning_engine.py:465 - np.mean(object)
np.mean(stats["quality_scores"])
# Fix: Proper typing enables NumPy operations
```

### **PATTERN C: Constructor Arguments** (MEDIUM IMPACT - 8 errors)
**Root Cause**: Missing required arguments in constructor calls  
**Location**: `core/router.py`, `core/orchestrator.py`  
**Fix Strategy**: Same as Phase 1 - add missing arguments with defaults

**Examples:**
```python
# core/router.py:119 - Missing max_cost_per_task, max_latency_ms
self.model_router = ModelRouter(...)

# core/orchestrator.py:154 - Missing started_at, completed_at, progress_ledger  
self.state = OrchestratorState(workflow_id=workflow_id)
```

### **PATTERN B: More Optional[...] Sites** (LOW IMPACT - 3 errors)  
**Root Cause**: More `param: Type = None` needing Optional  
**Location**: `core/model_orchestrator.py`  
**Fix Strategy**: Same surgical approach as Phase 2

**Examples:**
```python
# core/model_orchestrator.py:218
task_id: str = None → task_id: Optional[str] = None
```

### **PATTERN E: Flake8 Hygiene** (QUICK WINS - 5 issues)
**Root Cause**: Unused imports, long lines  
**Location**: Various files  
**Fix Strategy**: Remove unused imports, format lines

**Examples:**  
```python
# core/model_orchestrator.py:16 - F401 unused import
import openai  # ← Remove if unused

# E501 line too long - Split long lines
```

### **PATTERN F: Type Mismatches** (COMPLEX - 4 errors)
**Root Cause**: Incompatible type assignments  
**Location**: Various  
**Fix Strategy**: Case-by-case analysis

## Recommended Phase 3 Attack Plan

### **🎯 Target: Pattern D (object typing) - Highest Impact**
- **Expected Reduction**: ~15 errors → ~8 errors (47% reduction)
- **Risk Level**: Low (type annotation improvements)
- **Files**: `core/learning_engine.py` primarily

### **Quick Wins: Pattern E (flake8) - Lowest Effort**
- **Expected Reduction**: Clean hygiene issues  
- **Risk Level**: Zero (imports/formatting)
- **Files**: `core/model_orchestrator.py`

## Specific Phase 3 Targets

### 1. `core/learning_engine.py` Object Typing
```python
# Lines 454-469 - stats dictionary needs proper typing
stats = {}  # Currently object
# Fix: stats: Dict[str, Union[List[float], int]] = {
#   "quality_scores": [],
#   "processing_times": [],  
#   "successes": 0,
#   "total": 0
# }
```

### 2. Constructor Arguments (Remaining)
- `core/router.py:119` - ModelRouter missing 2 args  
- `core/orchestrator.py` - Multiple constructor calls

### 3. Flake8 Quick Hygiene  
- Remove unused imports: `openai`, `anthropic`
- Format long lines (5 instances)

## Success Metrics
- **Phase 3A (object typing)**: Target 15+ errors → ~8 errors  
- **Phase 3B (constructors)**: Target ~8 errors → ~3 errors
- **Phase 3C (hygiene)**: Clean flake8 output

## Expected Final State
After Phase 3: **~3 remaining complex errors** (type mismatches, edge cases)  
**Total Progress**: 33 original → 3 remaining = **91% error reduction**

🎯 **Phase 3 Focus: core/learning_engine.py object typing = Biggest remaining impact!**