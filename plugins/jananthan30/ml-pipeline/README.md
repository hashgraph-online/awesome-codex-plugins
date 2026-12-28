<a href="https://jananthan30.github.io/ml-pipeline/watch.html">
  <picture>
    <source media="(max-width: 600px)" srcset="assets/seeds-small.png">
    <img src="assets/seeds-wide.png" width="100%" alt="ML Pipeline compares models locally. In a 35.1-second Codex run on 210 UCI Seeds samples, logistic regression won on validation and scored 0.9344 macro F1 on 42 untouched test rows. Watch the demo.">
  </picture>
</a>

**[Watch the 45-second biopsy demo](https://jananthan30.github.io/ml-pipeline/biopsy.html)** · [Play without installing](https://jananthan30.github.io/ml-pipeline/#play) · [Explore 30 datasets](https://jananthan30.github.io/ml-pipeline/industry.html) · [See the evidence](benchmarks/hosts/)

## Install

Choose your coding assistant. On macOS or Linux, you’ll need Git, curl, [uv](https://docs.astral.sh/uv/) and a signed-in CLI.

**Codex**

```sh
curl -fsSL https://raw.githubusercontent.com/jananthan30/ml-pipeline/v1.3.0/install.sh | sh -s -- codex
```

<details>
<summary><b>Claude Code</b> · Requires Python 3 for hooks</summary>

```sh
curl -fsSL https://raw.githubusercontent.com/jananthan30/ml-pipeline/v1.3.0/install.sh | sh -s -- claude
```

Installation passed. Model access blocked both live Claude runs before training. [Test details](benchmarks/hosts/)

</details>

## Run a sample locally

Open a new session and paste this prompt.

> Use ML Pipeline to run the bundled Seeds example in fast mode. Handle all gates autonomously.

## Run your own CSV

> Predict churn from customers.csv. Group by customer_id, exclude cancellation_date and handle all four gates autonomously.

ML Pipeline checks for leakage, compares models and saves a live report, fitted model and editable notebooks. A failed review stops the run.

Training stays local. Your host receives column names and study summaries. Usage charges may apply. [Data handling](SECURITY.md)

**[Full guide](GUIDE.md)** · [CLI options](GUIDE.md#run-your-own-csv) · [Sample report](https://jananthan30.github.io/ml-pipeline/sample.html) · [Give feedback](https://github.com/jananthan30/ml-pipeline/issues/new?template=first-run.yml) · [Apache 2.0](LICENSE)
