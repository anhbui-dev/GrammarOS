from app import ai, vocab

V = "/api/v1/vocab"


def _fake_chunks(db, text, topics):
    return [
        {
            "source_text": s,
            "chunk": "a minimalistic lifestyle" if s == "minimalistic" else s,
            "converted": len(s.split()) == 1,
            "pos": "noun phrase",
            "meaning_vi": "lối sống tối giản",
            "example": f"I like {s}.",
            "topic_id": "topic_tourism" if "pack" in s or "minimal" in s else None,
        }
        for s in ai.listed(text)
    ]


def test_add_sorts_skips_duplicates_and_practices(client, monkeypatch):
    assert client.post(V, json={"text": "pack light"}).status_code == 409  # AI off by default in tests
    monkeypatch.setattr(vocab, "ai_on", lambda u: True)
    monkeypatch.setattr(ai, "make_chunks", _fake_chunks)
    r = client.post(V, json={"text": "minimalistic, pack light,\nleave behind, Pack light, "}).json()
    assert [c["chunk"] for c in r["added"]] == ["a minimalistic lifestyle", "pack light", "leave behind"]
    assert r["skipped"] == ["Pack light"]
    assert client.post(V, json={"text": ", ".join(["a"] * 31)}).status_code == 422
    assert client.post(V, json={"text": "minimalistic"}).json() == {"added": [], "skipped": ["minimalistic"]}

    data = client.get(V).json()
    assert len(data["chunks"]) == 3 and data["due"] == 3 and any(t["id"] == "topic_tourism" for t in data["topics"])
    other = next(c for c in data["chunks"] if c["chunk"] == "leave behind")
    assert other["topic_id"] is None
    assert [c["chunk"] for c in client.get(f"{V}/practice", params={"topic_id": "other"}).json()["chunks"]] == [
        "leave behind"
    ]
    assert client.patch(f"{V}/{other['id']}", json={"topic_id": "nope"}).status_code == 422
    assert client.patch(f"{V}/{other['id']}", json={"topic_id": "topic_tourism"}).status_code == 200

    p = client.get(f"{V}/practice", params={"topic_id": "topic_tourism"}).json()
    assert len(p["chunks"]) == 3 and p["question"]
    ids = [c["id"] for c in p["chunks"]]

    def fake_check(db, chunks, question, text):
        rows = [{"id": k, "used": "pack" in v, "correct": True, "comment_vi": "Dùng đúng."} for k, v in chunks.items()]
        return {"errors": [], "chunks": rows, "better": "I always pack light.", "comment_vi": "Câu ổn."}

    monkeypatch.setattr(ai, "check_combination", fake_check)
    out = client.post(f"{V}/practice", json={"chunk_ids": ids, "text": "I always pack light.", "question": p["question"]})
    assert out.status_code == 200 and out.json()["better"]
    after = {c["chunk"]: c for c in client.get(V).json()["chunks"]}
    assert after["pack light"]["my_sentence"] == "I always pack light."
    assert after["leave behind"]["my_sentence"] is None
    assert after["pack light"]["due_at"] > after["leave behind"]["due_at"]  # Good is scheduled later than Again

    assert client.delete(f"{V}/{other['id']}").status_code == 200
    assert len(client.get(V).json()["chunks"]) == 2
    assert "vocab_chunks" in client.get("/api/v1/data/export").json()


def test_chunk_validation():
    good = {
        "source": "minimalistic",
        "chunk": "a minimalistic lifestyle",
        "pos": "noun phrase",
        "meaning_vi": "lối sống tối giản",
        "example": "She lives a minimalistic lifestyle.",
        "topic_id": "other",
    }
    def check(items, text="minimalistic"):
        return ai.validate_chunks({"items": items}, text, {"topic_tourism"})

    assert check([good]) == []
    assert check([{**good, "chunk": "simple living"}])
    assert check([{**good, "topic_id": "topic_x"}])
    assert check([{**good, "meaning_vi": "simple"}])
    assert check([])
    assert check([good], "minimalistic, commute") == ["missing an item for 'commute'"]
    # running text: the chunk is the dictionary form of words copied from the sentence
    sentence = "Last year I finally gave up smoking, and it was hard."
    gave = {**good, "source": "gave up smoking", "chunk": "give up smoking", "example": "You should give up smoking."}
    assert ai.listed(sentence) == [] and check([gave], sentence) == []
    assert check([{**gave, "source": "quit smoking"}], sentence)  # not in the text
    way = {**good, "source": "went out of their way", "chunk": "go out of one's way",
           "example": "They go out of their way to help."}
    assert check([way], "Locals went out of their way.") == []  # a placeholder need not appear in the example

    chunks = {"1": "pack light", "2": "leave behind"}
    ok = {
        "chunks": [{"id": k, "used": True, "correct": False, "comment_vi": "Sai giới từ."} for k in chunks],
        "errors": [{"wrong": "packing", "fix": "pack", "explanation_vi": "Sau I dùng động từ nguyên mẫu."}],
        "better": "I pack light and leave my worries behind.",
        "comment_vi": "Câu khá tự nhiên.",
    }
    assert ai.validate_combine(ok, chunks) == []
    assert ai.validate_combine({**ok, "chunks": ok["chunks"][:1]}, chunks)
    assert ai.validate_combine({**ok, "better": "Tôi đi nhẹ."}, chunks)
    assert ai.validate_combine({**ok, "better": "I pack light."}, chunks) == ["better must use 'leave behind'"]
    assert ai.validate_combine(ok, chunks, "I always packing light.") == []
    assert ai.validate_combine(ok, chunks, "I pack light.")  # the error must be quoted from the answer
