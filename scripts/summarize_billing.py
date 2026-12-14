#!/usr/bin/env python3
"""Summarize normalized offline CSV/JSON bills by period and currency."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path


def summarize(rows, first_line=1):
    if not isinstance(rows, list) or not rows:
        raise ValueError('输入须为非空账单行数组')
    groups = defaultdict(Decimal)
    invalid = []
    valid = 0
    for line, row in enumerate(rows, first_line):
        try:
            if not isinstance(row, dict):
                raise ValueError('行须为对象')
            keys = []
            for field in ('period', 'currency'):
                value = row.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(field + '须为非空字符串')
                keys.append(value.strip())
            value = row.get('amount')
            if value is None or isinstance(value, bool):
                raise ValueError('amount缺失或为布尔值')
            amount = Decimal(str(value))
            if not amount.is_finite():
                raise ValueError('amount不是有限数')
            groups[tuple(keys)] += amount
            valid += 1
        except (ValueError, InvalidOperation) as exc:
            reason = str(exc).strip()
            # Decimal 抛出的 InvalidOperation 会显示内部类名，对用户无意义
            if not reason or reason.startswith('[<class '):
                reason = 'amount无效'
            invalid.append({'source_row': line, 'reason': reason})
    return {'groups': [{'period': p, 'currency': c, 'amount': str(a)}
                       for (p, c), a in sorted(groups.items())],
            'input_rows': len(rows), 'valid_rows': valid, 'invalid_rows': invalid,
            'status': 'partial' if invalid and valid else 'failed' if invalid else 'complete',
            'scope': '所给账单样本；未验证资源健康；不同币种未折算'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    args = parser.parse_args()
    try:
        with args.input.open(encoding='utf-8-sig', newline='') as stream:
            if args.input.suffix.lower() == '.csv':
                rows = list(csv.DictReader(stream))
                first_line = 2
            else:
                rows = json.load(stream, parse_float=Decimal)
                first_line = 1
        result = summarize(rows, first_line)
        result['source'] = str(args.input.resolve())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result['invalid_rows'] else 0
    except (ValueError, OSError) as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    sys.exit(main())
