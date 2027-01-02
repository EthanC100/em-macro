# Draft: execution lag in the executable identity (AX)

DRAFT by chat 02 for Ethan, to adopt (or not) at the freeze. Nothing here is in force. `manhattan/spec.py` is
unchanged. Chat 02 changes only its own code-free binding ids (`XB-`, `manhattan/families/catalogue.py`).

## Problem

The campaign binding policy runs every variant at more than one execution lag, so that the screen can see whether
a result survives a later fill. Today `spec.executable()` hashes `variant`, `universe_id`, `cost_model_id`,
`sizing_id` and `code_version` only. Two executables that differ only in lag would therefore get the same `AX-` id,
and one result would overwrite the other.

## Proposed change

Add one optional field to the executable spec:

```python
def executable(variant_spec, *, universe_id, cost_model_id, sizing_id, code_version, execution_lag=1):
    spec = {"level": "executable", "variant": spec_hash(variant_spec), "universe_id": universe_id,
            "cost_model_id": cost_model_id, "sizing_id": sizing_id, "code_version": code_version}
    if execution_lag != 1:
        if isinstance(execution_lag, bool) or not isinstance(execution_lag, int) or execution_lag < 1:
            raise SpecError("executable: execution_lag must be a whole number of sessions, 1 or more")
        spec["execution_lag"] = execution_lag
    ...
```

- **Lag 1 keeps its identity.** The field is written only when the lag is not 1, so every existing `AX-` id (all
  of them lag 1) is unchanged. The same rule holds for chat 02's `XB-` ids today.
- **Meaning.** `execution_lag` = L means the fill is the L-th settlement strictly after the decision. This is the
  `lag` of chat 03's `DomainTiming.execution_offset(lag)` on PR #124, so the screen and the identity count lag the
  same way.
- **Primary.** `primary_executable()` stays at lag 1. A family portfolio holds only primary executables, so
  executables at lag 2 or more are robustness bindings: compute-only, with no evidential weight of their own.
- **Validation.** `validate_executable` accepts the field only as an int of 1 or more, and refuses `execution_lag: 1`
  written explicitly. If it allowed that, the same executable could have two hashes.

## Binding sets on the table (02-D16)

| policy | universes | costs | sizings | lags | bindings per variant |
|---|---|---|---|---|---|
| `m02-bind/1` (implemented; it produced the about 1,000,000 milestone) | declared (1 to 3) | C2, C5, C10 + C20 | EW, VT10 + VT5, VT20 | 1, 2, 3 | 48 per universe |
| master's 64-set (msg 13:48) | 2 | C2, C5, C10, C20 | EW, VT5, VT10, VT15 | 1, 2 | 32 per universe (64 at 2 universes) |

The README's path table gives the totals under both.
