"""RAGAS evaluation scaffold. Run after setting OPENAI_API_KEY.

Uses the ten golden questions. The answer/context generation step is intentionally separate
so that evaluation can be run against the actual deployed pipeline.
"""
import json
from pathlib import Path
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_precision
from app.rag.retriever import HybridPolicyRetriever
from app.agent.graph import graph

rows=[]; retriever=HybridPolicyRetriever()
for line in Path("data/golden/goldens.jsonl").read_text().splitlines():
    item=json.loads(line)
    docs=retriever.retrieve(item["question"])
    # Use pipeline invocation for the response; synthetic customer identity is only for evaluation.
    out=graph.invoke({"customer_id":"EVAL-CUSTOMER","message":item["question"]},{"configurable":{"thread_id":"ragas-eval"}})
    rows.append({"question":item["question"],"ground_truth":item["ground_truth"],"answer":out.get("answer",""),"contexts":[d.page_content for d in docs]})
dataset=Dataset.from_list(rows)
result=evaluate(dataset, metrics=[faithfulness, answer_relevancy, context_precision])
print(result)
Path("reports").mkdir(exist_ok=True)
Path("reports/ragas-result.json").write_text(result.to_pandas().to_json(orient="records",indent=2))
