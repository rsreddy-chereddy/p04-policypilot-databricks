import sys
from pathlib import Path

from langchain_core.language_models import FakeListChatModel

sys.path.insert(0, str(Path(__file__).parents[1] / "app"))
from agent import build_agent  # noqa: E402

CHUNKS = [{"chunk_id": "1", "content": "Pre-existing diseases are covered after a 36-month waiting period.",
           "source": "health__gold.pdf", "policy_type": "health"}]


def test_filtered_retrieval_and_answer():
    calls = []

    def retrieve(q, pt):
        calls.append(pt)
        return CHUNKS
    llm = FakeListChatModel(responses=['{"in_scope": true, "policy_type": "health"}', '{"relevant": true}',
                                       "36 months [health__gold.pdf]"])
    out = build_agent(llm, retrieve).invoke({"question": "Waiting period for pre-existing diseases?"})
    assert calls == ["health"] and "36 months" in out["answer"]


def test_rewrites_query_when_nothing_relevant():
    queries = []

    def retrieve(q, pt):
        queries.append(q)
        return CHUNKS
    llm = FakeListChatModel(responses=['{"in_scope": true, "policy_type": "any"}', '{"relevant": false}',
                                       "pre-existing disease waiting period", '{"relevant": true}', "36 months"])
    out = build_agent(llm, retrieve).invoke({"question": "how long b4 old illness covered"})
    assert len(queries) == 2 and queries[1] == "pre-existing disease waiting period"
    assert out["answer"] == "36 months"


def test_out_of_scope():
    llm = FakeListChatModel(responses=['{"in_scope": false, "policy_type": "any"}'])
    out = build_agent(llm, lambda q, p: []).invoke({"question": "Who won the cricket match?"})
    assert "only answer questions" in out["answer"]
