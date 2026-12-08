from app.judge import ExecutionResult, evaluate_submission, normalize_output


class SequenceRunner:
    def __init__(self, results):
        self.results = iter(results)

    def execute(self, **kwargs):
        return next(self.results)


def result(exit_code=0, stdout="ok\n", stderr="", timed_out=False, oom=False, compiled=True):
    return ExecutionResult(exit_code, stdout, stderr, timed_out, 12, oom, compiled)


def test_output_normalization_ignores_whitespace():
    assert normalize_output("  1  2\n3 ") == "1 2 3"


def test_accepted_when_every_test_passes():
    runner = SequenceRunner([result(stdout="1 2\n"), result(stdout="0 1")])
    judged = evaluate_submission("print('ok')", "python", [
        {"input": "a", "expected_output": "1 2"},
        {"input": "b", "expected_output": "0 1"},
    ], 1000, 128, runner)
    assert judged["verdict"] == "Accepted"
    assert judged["passed_count"] == 2
    assert judged["total_count"] == 2


def test_wrong_answer_stops_at_first_failed_test():
    runner = SequenceRunner([result(stdout="wrong")])
    judged = evaluate_submission("", "python", [{"input": "", "expected_output": "right"}], 1000, 128, runner)
    assert judged["verdict"] == "Wrong Answer"
    assert judged["passed_count"] == 0


def test_timeout_and_memory_limit_verdicts():
    timeout = evaluate_submission("", "python", [{"input": "", "expected_output": ""}], 1000, 128,
                                  SequenceRunner([result(exit_code=124, timed_out=True)]))
    memory = evaluate_submission("", "python", [{"input": "", "expected_output": ""}], 1000, 128,
                                 SequenceRunner([result(exit_code=137, oom=True)]))
    assert timeout["verdict"] == "Time Limit Exceeded"
    assert memory["verdict"] == "Memory Limit Exceeded"


def test_compile_and_runtime_errors_are_distinguished():
    compile_error = evaluate_submission("", "cpp", [{"input": "", "expected_output": ""}], 1000, 128,
                                        SequenceRunner([result(exit_code=1, stderr="error", compiled=False)]))
    runtime_error = evaluate_submission("", "cpp", [{"input": "", "expected_output": ""}], 1000, 128,
                                        SequenceRunner([result(exit_code=1, stderr="crashed", compiled=True)]))
    assert compile_error["verdict"] == "Compilation Error"
    assert runtime_error["verdict"] == "Runtime Error"
