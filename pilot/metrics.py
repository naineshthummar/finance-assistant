"""Score raw text separately from the evidence gate. Never infer a refusal from invalid syntax."""
import re
from decimal import Decimal

BRACKETS = re.compile(r'\[[^\]]*\]')
NUMBER = r'-?\d+(?:\.\d+)?'
CALL = re.compile(rf'(SUB|RATIO)\(\s*({NUMBER})\s*,\s*({NUMBER})\s*\)')


def content(raw):
    body = BRACKETS.sub('', raw).strip()
    call = CALL.fullmatch(body)
    if not call:
        return body
    op, first, second = call.groups()
    a, b = Decimal(first), Decimal(second)
    if op == 'SUB':
        return str(a - b)
    return str(100 * a / b) if b > 0 else ''


def valid_format(raw, rows, kind):
    from rag.generate import label
    raw = raw.strip()
    if raw == 'INSUFFICIENT':
        return True
    refs = BRACKETS.findall(raw)
    if not refs or not set(refs) <= {label(row) for row in rows}:
        return False
    body = BRACKETS.sub('', raw).strip()
    if not body or not raw.endswith(refs[-1]) or '[' in body or ']' in body:
        return False
    call = CALL.fullmatch(body)
    if kind in ('calculation', 'comparison'):
        return bool(call and call[1] == ('RATIO' if kind == 'calculation' else 'SUB')
                    and (call[1] != 'RATIO' or Decimal(call[3]) > 0))
    return not re.search(r'\b(?:RATIO|SUB)\b', body)


def audit(case, draft, rows):
    from .evaluate import score
    from rag.generate import checked, label
    raw = draft.strip()
    text = content(raw)
    content_ok = (raw == 'INSUFFICIENT' if case['kind'] == 'abstain'
                  else bool(text) and score(case, text)[0])
    valid = valid_format(raw, rows, case['kind'])
    answer = checked(raw, rows)
    correct, hit = score(case, answer)
    return dict(question=case['question'], kind=case['kind'], ticker=case['ticker'],
                raw=draft, answer=answer, correct=correct, page_hit=hit,
                context=[label(r) for r in rows], content_correct=content_ok,
                invalid_format=not valid, compliant=valid and (
                    raw == 'INSUFFICIENT' or answer != 'INSUFFICIENT'))
