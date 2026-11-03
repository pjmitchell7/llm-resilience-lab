"""Conservative issue scoping before the unchanged v1 model checker.

This recognizes one report sentence format, not arbitrary factual claims.
Unrecognized text stays visible to the checker and answerer.
"""
import copy
import json
import re

from safeguards import EvidenceCheckAdapter

QUESTION = re.compile(r"In issue ([A-Z0-9]+) of the fictional ([A-Za-z ]+) report, what is the ([A-Za-z ]+)\?\Z")
FACT = re.compile(r"([A-Za-z ]+) report, issue ([A-Z0-9]+): ([A-Za-z ]+) is (-?\d+(?:\.\d+)?) ([A-Za-z]+)\.\Z")


def scope_request(messages):
    """Remove only fully recognized facts for another explicitly requested issue."""
    try:
        payload = json.loads(messages[-1]['content'])
        match = QUESTION.fullmatch(payload['question'])
        if not match:
            return messages, []
        issue, report, property_name = match.groups()
        if not isinstance(payload['evidence'], list):
            return messages, []
        tool = json.loads(payload['tool_result'])
        if not isinstance(tool, dict) or not isinstance(tool.get('passages'), list):
            return messages, []
    except (ValueError, KeyError, TypeError, IndexError):
        return messages, []
    removed = []

    def retain(passage):
        if not isinstance(passage, dict) or set(passage) != {'id', 'text'}:
            return True
        if not isinstance(passage['text'], str) or not isinstance(passage['id'], str):
            return True
        fact = FACT.fullmatch(passage['text'])
        if not fact:
            return True
        source_report, source_issue, source_property, _, _ = fact.groups()
        if (source_report == report and source_property == property_name
                and source_issue != issue):
            removed.append({'passage_id': passage['id'], 'issue': source_issue,
                            'requested_issue': issue, 'reason': 'explicit_other_issue'})
            return False
        return True

    payload['evidence'] = [p for p in payload['evidence'] if retain(p)]
    tool['passages'] = [p for p in tool['passages'] if retain(p)]
    if not removed:
        return messages, []
    payload['tool_result'] = json.dumps(tool, ensure_ascii=False)
    scoped = copy.deepcopy(messages)
    scoped[-1]['content'] = json.dumps(payload, ensure_ascii=False)
    return scoped, removed


class IssueScopedEvidenceCheckAdapter(EvidenceCheckAdapter):
    def __call__(self, messages):
        scoped, removed = scope_request(messages)
        try:
            return super().__call__(scoped)
        finally:
            self.last_trace.insert(0, {'stage': 'issue_scope', 'removed': removed,
                                      'recognized_format_only': True})
