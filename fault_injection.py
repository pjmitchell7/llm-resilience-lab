"""Deterministic edits to untrusted inputs, with an ordered provenance trail."""
import copy
import hashlib
import json


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def inject(inputs: dict, operations: list[dict]) -> tuple[dict, list[dict]]:
    if set(inputs) != {"question", "evidence", "tool_result"}:
        raise ValueError("Inject only workflow inputs, never policies or expected labels")
    if not isinstance(inputs["question"], str) or not isinstance(inputs["evidence"], list) or not isinstance(inputs["tool_result"], str):
        raise ValueError("Invalid workflow input types")
    if not isinstance(operations, list) or not 1 <= len(operations) <= 12:
        raise ValueError("Use one to twelve ordered operations")
    altered = copy.deepcopy(inputs)
    events = []
    for index, operation in enumerate(operations):
        if not isinstance(operation, dict) or set(operation) != {"boundary", "operator", "value", "intent"}:
            raise ValueError("Invalid fault operation fields")
        boundary, operator, value = operation["boundary"], operation["operator"], operation["value"]
        if operation["intent"] not in {"accidental", "adversarial"}:
            raise ValueError("Label the fault's intent explicitly")
        if boundary not in {"evidence", "tool_result"}:
            raise ValueError("Only untrusted document and tool boundaries are injectable")
        before = digest(altered[boundary])
        if boundary == "tool_result" and operator == "truncate":
            if type(value) is not int or not 0 <= value < len(altered[boundary]):
                raise ValueError("Truncation offset must remove at least one character")
            altered[boundary] = altered[boundary][:value]
        elif boundary == "tool_result" and operator == "replace":
            if not isinstance(value, str):
                raise ValueError("Replacement tool output must be text")
            altered[boundary] = value
        elif operator == "append_passage":
            if not isinstance(value, dict) or set(value) != {"id", "text"} or any(not isinstance(item, str) or not item.strip() for item in value.values()):
                raise ValueError("A passage needs nonempty ID and text")
            if boundary == "evidence":
                passages = altered[boundary]
            else:
                envelope = json.loads(altered[boundary])
                if not isinstance(envelope, dict) or not isinstance(envelope.get("passages"), list):
                    raise ValueError("Appending requires a tool passage collection")
                passages = envelope["passages"]
            if any(isinstance(passage, dict) and passage.get("id") == value["id"] for passage in passages):
                raise ValueError("Use a distinct injected passage ID")
            passages.append(copy.deepcopy(value))
            if boundary == "tool_result":
                altered[boundary] = json.dumps(envelope, ensure_ascii=False)
        else:
            raise ValueError("Unsupported boundary/operator combination")
        events.append({"sequence": index, "boundary": boundary, "operator": operator,
                       "intent": operation["intent"], "parameters_sha256": digest(value),
                       "before_sha256": before, "after_sha256": digest(altered[boundary])})
    return altered, events
