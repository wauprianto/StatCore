# StatCore Python
Local statistical methods, typed JSON output and English or Indonesian summaries. For version 1.1.1, use `python -m pip install statcore-labs==1.1.1` when available on PyPI in a Python 3.11–3.14 virtual environment.

    from statcore_labs import hypothesis
    print(hypothesis.ttest_independent([1,2,3], [2,4,6]).summary("id"))

See https://github.com/wauprianto/StatCore for the CLI, validation and method guide.

To replay a Studio **Request JSON**, use `statcore run --input my.request.json` or call `run_request` with the decoded dictionary. The [adapter example](https://github.com/wauprianto/StatCore/blob/main/examples/adapter.py) shows how to connect trusted local data.
