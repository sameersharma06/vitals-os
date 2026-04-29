from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import json
from typing import Any, Callable, Dict, List

try:
    from services.intelligence.test_suite.edge_cases import run_edge_case_tests
    from services.intelligence.test_suite.noise_tests import run_noise_tests
    from services.intelligence.test_suite.performance_tests import run_performance_tests
    from services.intelligence.test_suite.regression_tests import run_regression_tests
    from services.intelligence.test_suite.synthetic_tests import run_synthetic_tests
except ImportError:  # pragma: no cover
    from .edge_cases import run_edge_case_tests
    from .noise_tests import run_noise_tests
    from .performance_tests import run_performance_tests
    from .regression_tests import run_regression_tests
    from .synthetic_tests import run_synthetic_tests


SUMMARY_PATH = Path(__file__).with_name('latest_validation_summary.json')


def _print_result(result: Dict[str, Any]) -> None:
    state = 'PASS' if result['passed'] else 'FAIL'
    print(f"[{state}] {result['name']} :: {json.dumps(result['outputs'])}")


def run_validation() -> Dict[str, Any]:
    suites: List[tuple[str, Callable[[], List[Dict[str, Any]]]]] = [
        ('synthetic', run_synthetic_tests),
        ('noise', run_noise_tests),
        ('edge_cases', run_edge_case_tests),
        ('regression', run_regression_tests),
        ('performance', run_performance_tests),
    ]

    all_results: List[Dict[str, Any]] = []
    for suite_name, runner in suites:
        print(f"\n== Running {suite_name} tests ==")
        suite_results = runner()
        for result in suite_results:
            _print_result(result)
        all_results.extend(suite_results)

    passed = sum(1 for result in all_results if result['passed'])
    failed = len(all_results) - passed
    stability = 'high' if all(result['passed'] for result in all_results if 'regression' in result['name'] or 'repeatability' in result['name']) else 'moderate'
    edge_cases_handled = all(result['passed'] for result in all_results if result['name'] in {
        'empty_signal', 'very_short_signal', 'flatline_signal', 'constant_rr_intervals', 'sudden_rhythm_change'
    })
    performance_ok = all(result['passed'] for result in all_results if result['name'].startswith('perf_'))

    summary = {
        'validation': {
            'total_tests': len(all_results),
            'passed': passed,
            'failed': failed,
            'stability': stability,
            'edge_cases_handled': edge_cases_handled,
            'performance_ok': performance_ok,
        },
        'results': all_results,
    }
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2))
    print('\nValidation summary:')
    print(json.dumps(summary['validation'], indent=2))
    return summary


if __name__ == '__main__':
    run_validation()
