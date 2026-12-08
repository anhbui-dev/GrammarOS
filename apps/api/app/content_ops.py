"""Content as code (19.5): import content/ into Postgres and check Definition of Done (19.1).

grammar/*.md: grammar points. topics/*.yaml: Knowledge Base (MVP 2). writing/*.yaml: prompts and criteria (MVP 3).

    uv run python -m app.content_ops check     # DoD report, exit 1 if a published file fails
    uv run python -m app.content_ops import    # upsert into the database
"""

import re
import sys
from datetime import date
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .models import (
    AcceptedAnswerCandidate,
    ContentChangeLog,
    Exercise,
    GrammarPoint,
    IdeaCluster,
    RubricCriterion,
    Source,
    Topic,
    WritingGuide,
    WritingPrompt,
)
from .taxonomy import ERROR_TAGS

SECTIONS = ["core_meaning", "form", "when_to_use", "when_not_to_use", "contrast"]
STATUSES = ["draft", "source_checked", "reviewed", "published", "needs_update"]
EX_TYPES = {"mcq", "gap_fill", "error_correction", "transformation", "production", "concept"}
SOURCE_FIELDS = ["id", "publisher", "title", "url", "variety", "retrieved_at"]
ESSAY_TYPES = {"opinion", "discussion", "adv_disadv", "problem_solution", "two_part"}
TASK1_KINDS = {"line", "bar", "pie", "table", "mixed", "process", "map", "letter"}
# "chức năng diễn đạt" for sentence-pattern search (MVP 2)
FUNCTIONS = {
    "cause_effect",
    "contrast",
    "concession",
    "example",
    "condition",
    "purpose",
    "opinion",
    "solution",
    "comparison",
    "trend",
}
CLUSTER_FIELDS = ["claim", "explanation", "mechanism", "consequence", "example", "limitation", "counterargument"]


def parse_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: missing YAML front-matter")
    meta = yaml.safe_load(m.group(1))
    sections, current = {}, None
    for line in m.group(2).splitlines():
        if h := re.match(r"^## (\w+)\s*$", line):
            current = h.group(1)
            sections[current] = []
        elif current:
            sections[current].append(line)
    meta["sections"] = {k: "\n".join(v).strip() for k, v in sections.items()}
    return meta


def dod_problems(d: dict) -> list[str]:
    """Definition of Done 19.1 + minimum volume 19.4."""
    p = []
    for s in SECTIONS:
        if not d["sections"].get(s):
            p.append(f"thiếu section '{s}'")
    srcs = d.get("sources") or []
    if len(srcs) < 2:
        p.append(f"cần >= 2 nguồn, đang có {len(srcs)}")
    for s in srcs:
        if miss := [f for f in SOURCE_FIELDS if not s.get(f)]:
            p.append(f"nguồn {s.get('id', '?')} thiếu {miss}")
    ex = d.get("examples") or []
    if len(ex) < 6 or any(not e.get("why_it_works") for e in ex):
        p.append(f"cần >= 6 ví dụ có why_it_works, đang có {len(ex)}")
    mi = d.get("mistakes") or []
    if len(mi) < 5 or any(not m.get("cause") for m in mi):
        p.append(f"cần >= 5 lỗi thường gặp có cause, đang có {len(mi)}")
    if not d.get("contrast_pair"):
        p.append("thiếu contrast_pair")
    tags = d.get("error_tags") or []
    if not tags or any(t not in ERROR_TAGS for t in tags):
        p.append(f"error_tags rỗng hoặc không thuộc enum: {tags}")
    if d.get("cefr_level") not in {"A2", "B1", "B2", "C1"}:
        p.append("cefr_level phải là A2/B1/B2/C1")
    exs = d.get("exercises") or []
    count = lambda pred: sum(1 for e in exs if pred(e))  # noqa: E731
    need = [
        ("diagnostic", 3, lambda e: e.get("phase") == "diagnostic"),
        ("recognition/contrast (mcq)", 6, lambda e: e["type"] == "mcq" and e.get("phase") != "diagnostic"),
        ("error_correction", 6, lambda e: e["type"] == "error_correction"),
        ("gap_fill/transformation", 4, lambda e: e["type"] in ("gap_fill", "transformation")),
        ("production", 4, lambda e: e["type"] == "production"),
    ]
    for name, n, pred in need:
        if (c := count(pred)) < n:
            p.append(f"cần >= {n} bài {name}, đang có {c}")
    if not d.get("last_verified_at"):
        p.append("thiếu last_verified_at")
    return p


def lint_exercises(d: dict) -> list[str]:
    """Errors that block import whatever the status (structure, answers, label leaks 23.8)."""
    p, seen = [], set()
    title_words = d["title"].lower()
    for e in d.get("exercises") or []:
        eid = e.get("id", "?")
        if eid in seen:
            p.append(f"{eid}: trùng id")
        seen.add(eid)
        if e.get("type") not in EX_TYPES:
            p.append(f"{eid}: type không hợp lệ")
            continue
        if e["type"] in ("mcq",):
            if str(e.get("answer")) not in [str(o) for o in e.get("options", [])]:
                p.append(f"{eid}: answer không nằm trong options")
            if len(set(map(str, e.get("options", [])))) != len(e.get("options", [])):
                p.append(f"{eid}: options trùng nhau")
        elif e["type"] in ("gap_fill", "error_correction", "transformation") and not e.get("answer"):
            p.append(f"{eid}: thiếu answer")
        if title_words in str(e.get("prompt", "")).lower():
            p.append(f"{eid}: prompt lộ tên cấu trúc")
        if e.get("error_tag") and e["error_tag"] not in ERROR_TAGS:
            p.append(f"{eid}: error_tag không thuộc enum")
    return p


def load_all(content_dir: Path | None = None) -> list[tuple[Path, dict]]:
    d = (content_dir or settings.content_dir) / "grammar"
    return [(f, parse_file(f)) for f in sorted(d.glob("*.md"))]


def load_roadmap(content_dir: Path | None = None) -> list[dict]:
    f = (content_dir or settings.content_dir) / "roadmap.yaml"
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("stages", []) if f.exists() else []


def roadmap_order(stages: list[dict]) -> dict[str, int]:
    """Learning order: position in the roadmap, so 'next lesson' follows it."""
    ids = [it["id"] for st in stages for it in st.get("items", [])]
    return {gid: i + 1 for i, gid in enumerate(ids)}


def roadmap_lint(stages: list[dict], grammar_ids: set[str]) -> list[str]:
    p: list[str] = []
    seen: set[str] = set()
    for st in stages:
        if not st.get("id") or not st.get("title_vi") or not st.get("items"):
            p.append(f"chặng {st.get('id')}: cần id, title_vi và items")
        for it in st.get("items", []):
            if not it.get("id") or not it.get("title"):
                p.append(f"chặng {st.get('id')}: mục thiếu id hoặc title")
            if it.get("id") in seen:
                p.append(f"{it['id']}: trùng trong lộ trình")
            seen.add(it.get("id"))
    p += [f"{g}: có bài nhưng chưa nằm trong lộ trình" for g in sorted(grammar_ids - seen)]
    return p


def check(content_dir: Path | None = None) -> bool:
    ok = True
    for f, d in load_all(content_dir):
        lint = lint_exercises(d)
        dod = dod_problems(d)
        status = d.get("review_status")
        print(f"\n{f.name}  [{status}]")
        for x in lint:
            print(f"  LỖI  {x}")
        for x in dod:
            print(f"  DoD  {x}")
        if not lint and not dod:
            print("  Đạt Definition of Done")
        if lint or (status == "published" and dod):
            ok = False
    grammar_ids = {d["id"] for _, d in load_all(content_dir)}
    stages = load_roadmap(content_dir)
    planned = roadmap_order(stages)
    print(f"\nroadmap.yaml  [{len(grammar_ids & planned.keys())}/{len(planned)} bài đã có nội dung]")
    for x in roadmap_lint(stages, grammar_ids):
        print(f"  LỖI  {x}")
        ok = False
    for f, d in load_topics(content_dir):
        lint, dod, status = topic_lint(d), topic_dod(d, grammar_ids), d.get("review_status")
        print(f"\n{f.name}  [{status}]")
        for x in lint:
            print(f"  LỖI  {x}")
        for x in dod:
            print(f"  DoD  {x}")
        if not lint and not dod:
            print("  Đạt Definition of Done")
        if lint or (status == "published" and dod):
            ok = False
    return ok


# ---------- Knowledge Base topics ----------


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:60]


def load_topics(content_dir: Path | None = None) -> list[tuple[Path, dict]]:
    d = (content_dir or settings.content_dir) / "topics"
    return [(f, yaml.safe_load(f.read_text(encoding="utf-8"))) for f in sorted(d.glob("*.yaml"))]


def topic_lint(d: dict) -> list[str]:
    """Structural errors: block import whatever the status."""
    p = []
    if not d.get("id") or not d.get("title"):
        p.append("thiếu id/title")
    if d.get("review_status", "draft") not in STATUSES:
        p.append("review_status không hợp lệ")
    seen = set()
    for c in d.get("clusters") or []:
        cid = c.get("id")
        if not cid or cid in seen:
            p.append(f"cụm ý thiếu id hoặc trùng id: {cid}")
        seen.add(cid)
        if not c.get("claim"):
            p.append(f"{cid}: thiếu claim")
        if bad := [t for t in c.get("essay_types") or [] if t not in ESSAY_TYPES]:
            p.append(f"{cid}: essay_types không hợp lệ {bad}")
        if bad := [x.get("function") for x in c.get("sentence_patterns") or [] if x.get("function") not in FUNCTIONS]:
            p.append(f"{cid}: function không hợp lệ {bad}")
        for x in c.get("collocations") or []:
            if not x.get("phrase") or not x.get("meaning_vi"):
                p.append(f"{cid}: collocation thiếu phrase/meaning_vi")
    return p


def topic_dod(d: dict, grammar_ids: set[str] | None = None) -> list[str]:
    """Completeness before publish (PRD 6: 5-8 clusters; every cluster has the full reasoning chain)."""
    p = []
    clusters = d.get("clusters") or []
    if len(clusters) < 5:
        p.append(f"cần >= 5 cụm ý, đang có {len(clusters)}")
    if not d.get("sources"):
        p.append("cần >= 1 nguồn")
    if not d.get("last_verified_at"):
        p.append("thiếu last_verified_at")
    for c in clusters:
        cid = c.get("id")
        if miss := [f for f in CLUSTER_FIELDS if not c.get(f)]:
            p.append(f"{cid}: thiếu {miss}")
        if not c.get("essay_types"):
            p.append(f"{cid}: thiếu essay_types")
        if len(c.get("planning_frame") or []) < 3:
            p.append(f"{cid}: planning_frame cần >= 3 bước")
        cols = c.get("collocations") or []
        if len(cols) < 3 or any(not x.get("example") for x in cols):
            p.append(f"{cid}: cần >= 3 collocation có ví dụ")
        for x in cols:
            if x.get("example") and x["phrase"].lower() not in x["example"].lower():
                p.append(f"{cid}: ví dụ của '{x['phrase']}' không chứa đúng cụm đó")
        if not c.get("sentence_patterns"):
            p.append(f"{cid}: cần >= 1 sentence pattern")
        if not c.get("questions"):
            p.append(f"{cid}: cần >= 1 câu hỏi Writing/Speaking")
        if grammar_ids is not None and (bad := [g for g in c.get("grammar_ids") or [] if g not in grammar_ids]):
            p.append(f"{cid}: grammar_ids không tồn tại {bad}")
    return p


def cluster_data(c: dict) -> dict:
    data = {k: c.get(k, "") for k in CLUSTER_FIELDS}
    data["planning_frame"] = c.get("planning_frame") or []
    data["questions"] = c.get("questions") or []
    data["confidence"] = c.get("confidence", "medium")
    data["collocations"] = [{**x, "id": f"{c['id']}:{slug(x['phrase'])}"} for x in c.get("collocations") or []]
    data["sentence_patterns"] = [{**x, "id": f"{c['id']}:{slug(x['pattern'])}"} for x in c.get("sentence_patterns") or []]
    return data


def _search_text(topic: dict, c: dict, data: dict) -> str:
    parts = [topic["title"], topic.get("title_vi", ""), *(data[k] for k in CLUSTER_FIELDS), *data["questions"]]
    for x in data["collocations"]:
        parts += [x["phrase"], x.get("meaning_vi", ""), x.get("example", "")]
    for x in data["sentence_patterns"]:
        parts += [x["pattern"], x.get("example", "")]
    return " ".join(parts).lower()


def import_topics(db: Session, content_dir: Path | None = None) -> int:
    n = 0
    for f, d in load_topics(content_dir):
        if lint := topic_lint(d):
            raise ValueError(f"{f.name}: {lint}")
        status = d.get("review_status", "draft")
        if status == "published" and (dod := topic_dod(d)):
            raise ValueError(f"{f.name}: published nhưng chưa đạt DoD: {dod}")
        for s in d.get("sources") or []:
            db.merge(
                Source(
                    id=s["id"],
                    publisher=s["publisher"],
                    title=s["title"],
                    url=s["url"],
                    variety=s.get("variety", "neutral"),
                    retrieved_at=_date(s.get("retrieved_at")),
                )
            )
        db.merge(
            Topic(
                id=d["id"],
                title=d["title"],
                title_vi=d.get("title_vi", ""),
                order=d.get("order", 0),
                review_status=status,
                content_version=int(d.get("content_version", 1)),
                last_verified_at=_date(d.get("last_verified_at")),
                reviewer_note=d.get("reviewer_note", ""),
                core_concepts=d.get("core_concepts") or [],
                source_ids=[s["id"] for s in d.get("sources") or []],
            )
        )
        db.flush()
        file_ids = set()
        for i, c in enumerate(d.get("clusters") or []):
            file_ids.add(c["id"])
            data = cluster_data(c)
            db.merge(
                IdeaCluster(
                    id=c["id"],
                    topic_id=d["id"],
                    order=i,
                    data=data,
                    essay_types=c.get("essay_types") or [],
                    grammar_ids=c.get("grammar_ids") or [],
                    search_text=_search_text(d, c, data),
                )
            )
        # clusters removed from the file stay (drafts point at them) but are hidden
        for old in db.scalars(select(IdeaCluster).where(IdeaCluster.topic_id == d["id"])):
            if old.id not in file_ids:
                old.data = {**old.data, "retired": True}
        n += 1
    db.flush()
    return n


def visual_lint(v: dict) -> list[str]:
    """A Task 1 visual must be drawable: shapes and lengths line up."""
    kind, p = v.get("type"), []
    if kind in ("line", "bar"):
        n = len(v.get("categories") or [])
        if not n or not v.get("series"):
            p.append("cần categories và series")
        p += [
            f"series '{s.get('name')}' cần {n} giá trị số"
            for s in v.get("series") or []
            if len(s.get("values") or []) != n or not all(isinstance(x, (int, float)) for x in s["values"])
        ]
    elif kind == "pie":
        for pie in v.get("pies") or [None]:
            if not pie or not pie.get("slices") or not all(isinstance(s.get("value"), (int, float)) for s in pie["slices"]):
                p.append("mỗi pie cần slices có value số")
    elif kind == "table":
        n = len(v.get("columns") or [])
        if not n or any(len(r) != n for r in v.get("rows") or [[]]):
            p.append(f"mỗi hàng của bảng cần {n} ô")
    elif kind == "map":
        panels = v.get("panels") or []
        if len(panels) < 2 or any(not x.get("label") or len(x.get("features") or []) < 3 for x in panels):
            p.append("bản đồ cần >= 2 panel, mỗi panel có label và >= 3 features")
    elif kind == "process":
        if len(v.get("steps") or []) < 3:
            p.append("quy trình cần >= 3 bước")
    else:
        p.append(f"type không hợp lệ: {kind}")
    return p


def visual_text(v: dict | None) -> str:
    """The visual as plain text, so AI feedback can check the learner's figures against the data."""
    if not v:
        return ""
    unit = f" ({v['unit']})" if v.get("unit") else ""
    lines = [f"Data shown in the {v['type']}: {v.get('title', '')}{unit}"]
    if v["type"] in ("line", "bar"):
        lines += [
            f"{s['name']}: " + ", ".join(f"{c}: {x}" for c, x in zip(v["categories"], s["values"], strict=True))
            for s in v["series"]
        ]
    elif v["type"] == "pie":
        lines += [
            f"{pie.get('label', '')}: " + ", ".join(f"{s['name']} {s['value']}%" for s in pie["slices"]) for pie in v["pies"]
        ]
    elif v["type"] == "table":
        lines += [" | ".join(map(str, v["columns"]))] + [" | ".join(map(str, r)) for r in v["rows"]]
    elif v["type"] == "map":
        lines += [f"{x['label']}: " + "; ".join(x["features"]) for x in v["panels"]]
    else:
        lines += [f"{i}. {s}" for i, s in enumerate(v["steps"], 1)]
    return "\n".join(lines)


def import_writing(db: Session, content_dir: Path | None = None) -> int:
    d = (content_dir or settings.content_dir) / "writing"
    if not d.exists():
        return 0
    crit = yaml.safe_load((d / "criteria.yaml").read_text(encoding="utf-8"))["criteria"]
    for c in crit:
        db.merge(
            RubricCriterion(
                id=c["id"], tasks=c["tasks"], name=c["name"], name_vi=c.get("name_vi", ""), description=c["description"]
            )
        )
    prompts = yaml.safe_load((d / "prompts.yaml").read_text(encoding="utf-8"))["prompts"]
    for i, p in enumerate(prompts):
        kinds = ESSAY_TYPES if p["task"] == "task2" else TASK1_KINDS
        if p["task"] not in ("task1", "task2") or p["kind"] not in kinds:
            raise ValueError(f"prompts.yaml: {p['id']} có task/kind không hợp lệ")
        if p.get("topic_id") and db.get(Topic, p["topic_id"]) is None:
            raise ValueError(f"prompts.yaml: {p['id']} trỏ tới topic không tồn tại {p['topic_id']}")
        if p.get("visual") and (bad := visual_lint(p["visual"])):
            raise ValueError(f"prompts.yaml: {p['id']} visual lỗi: {bad}")
        db.merge(
            WritingPrompt(
                id=p["id"],
                task=p["task"],
                exam=p.get("exam", "both"),
                kind=p["kind"],
                topic_id=p.get("topic_id"),
                text=p["text"].strip(),
                visual=p.get("visual"),
                min_words=p.get("min_words", 250 if p["task"] == "task2" else 150),
                order=i,
            )
        )
    gfile = d / "guides.yaml"
    guides = yaml.safe_load(gfile.read_text(encoding="utf-8"))["guides"] if gfile.exists() else []
    for i, g in enumerate(guides):
        if bad := guide_lint(g):
            raise ValueError(f"guides.yaml: {g.get('id')}: {bad}")
        db.merge(WritingGuide(id=g["id"], data=g, order=i))
    db.flush()
    return len(prompts)


def guide_lint(g: dict) -> list[str]:
    p = [f"thiếu {k}" for k in ("id", "title_vi", "summary_vi") if not g.get(k)]
    if g.get("id") not in {"task1", "task2", "letter"} | ESSAY_TYPES | TASK1_KINDS:
        p.append("id phải là task1/task2/letter hoặc một dạng bài")
    p += [f"structure thiếu part/how_vi: {s}" for s in g.get("structure") or [] if not s.get("part") or not s.get("how_vi")]
    p += [
        f"language thiếu use_vi/phrases: {x}" for x in g.get("language") or [] if not x.get("use_vi") or not x.get("phrases")
    ]
    return p


def merge_guide(base: dict | None, kind: dict | None) -> dict | None:
    """The task's general method plus what is specific to its kind; the kind's paragraph plan wins."""
    if not base or not kind or base is kind:
        return base or kind
    return {
        "id": kind["id"],
        "title_vi": kind["title_vi"],
        "summary_vi": f"{kind['summary_vi']} {base['summary_vi']}",
        "steps_vi": kind.get("steps_vi") or base.get("steps_vi") or [],
        "structure": kind.get("structure") or base.get("structure") or [],
        "language": (kind.get("language") or []) + (base.get("language") or []),
        "mistakes_vi": (kind.get("mistakes_vi") or []) + (base.get("mistakes_vi") or []),
        "tips_vi": (kind.get("tips_vi") or []) + (base.get("tips_vi") or []),
    }


def _hints(e: dict, d: dict) -> list[str]:
    """20.5 ladder: 1 context, 2 core rule, 3 model sentence. A file may override any level."""
    given = list(e.get("hints") or []) + [None, None, None]
    model = e.get("model_answer") or (e.get("answer") if e["type"] != "mcq" else None)
    if e["type"] == "mcq":
        model = e["prompt"].replace("___", str(e["answer"]))
    elif e["type"] == "gap_fill":
        model = e["prompt"].split("(")[0].strip().replace("___", str(e["answer"]))
    defaults = [
        "Đọc lại ngữ cảnh: câu đang nói về điều gì, ai làm, khi nào?",
        d.get("quick_rule", ""),
        f"Câu mẫu: {model}" if model else None,
    ]
    return [g or dflt for g, dflt in zip(given[:3], defaults, strict=True) if (g or dflt)]


def _date(v):
    return v if isinstance(v, date) or v is None else date.fromisoformat(str(v))


def import_content(db: Session, content_dir: Path | None = None) -> int:
    n = 0
    planned = roadmap_order(load_roadmap(content_dir))
    for f, d in load_all(content_dir):
        if lint := lint_exercises(d):
            raise ValueError(f"{f.name}: {lint}")
        status = d.get("review_status", "draft")
        if status not in STATUSES:
            raise ValueError(f"{f.name}: review_status không hợp lệ")
        if status == "published" and (dod := dod_problems(d)):
            raise ValueError(f"{f.name}: published nhưng chưa đạt DoD: {dod}")
        for s in d.get("sources") or []:
            db.merge(
                Source(
                    id=s["id"],
                    publisher=s["publisher"],
                    title=s["title"],
                    url=s["url"],
                    variety=s.get("variety", "neutral"),
                    retrieved_at=_date(s.get("retrieved_at")),
                    last_verified_at=_date(s.get("last_verified_at")),
                    license_or_usage_note=s.get("license_or_usage_note", ""),
                )
            )
        old = db.get(GrammarPoint, d["id"])
        version = int(d.get("content_version", 1))
        if old is None or old.content_version != version:
            db.add(
                ContentChangeLog(
                    content_id=d["id"],
                    from_version=old.content_version if old else None,
                    to_version=version,
                    note=d.get("change_note", ""),
                )
            )
        db.merge(
            GrammarPoint(
                id=d["id"],
                title=d["title"],
                category=d["category"],
                cefr_level=d["cefr_level"],
                variety=d.get("variety", "en-GB"),
                order=planned.get(d["id"], 1000 + int(d.get("order", 0))),
                review_status=status,
                content_version=version,
                last_verified_at=_date(d.get("last_verified_at")),
                reviewer_note=d.get("reviewer_note", ""),
                quick_rule=d.get("quick_rule", ""),
                sections=d["sections"],
                examples=d.get("examples", []),
                mistakes=d.get("mistakes", []),
                contrast_pair=d.get("contrast_pair") or {},
                source_ids=[s["id"] for s in d.get("sources") or []],
                error_tags=d.get("error_tags", []),
            )
        )
        db.flush()
        file_ids = set()
        for e in d.get("exercises") or []:
            eid = f"{d['id']}:{e['id']}"
            file_ids.add(eid)
            facet = {"mcq": "recognition", "production": "production", "concept": "concept"}.get(e["type"], "retrieval")
            accepted = list(e.get("accepted_answers", [])) + [
                c
                for c in db.scalars(
                    select(AcceptedAnswerCandidate.text).where(
                        AcceptedAnswerCandidate.exercise_id == eid, AcceptedAnswerCandidate.status == "accepted"
                    )
                )
                if c not in e.get("accepted_answers", [])
            ]  # answers approved in the app (20.6)
            if accepted:
                e = {**e, "accepted_answers": accepted}
            db.merge(
                Exercise(
                    id=eid,
                    grammar_point_id=d["id"],
                    type=e["type"],
                    phase=e.get("phase", "practice"),
                    facet=facet,
                    prompt=e["prompt"],
                    sentence=e.get("sentence"),
                    options=e.get("options", []),
                    key={
                        k: e[k]
                        for k in (
                            "answer",
                            "accepted_answers",
                            "required_pattern",
                            "explanation",
                            "error_tag",
                            "model_answer",
                        )
                        if k in e
                    },
                    hints=_hints(e, d),
                    difficulty=e.get("difficulty", 1),
                )
            )
        # exercises removed from the file are kept (attempts point at them) but no longer served
        for ex in db.scalars(select(Exercise).where(Exercise.grammar_point_id == d["id"])):
            if ex.id not in file_ids and ex.phase != "generated":
                ex.phase = "retired"
        n += 1
    db.flush()
    import_topics(db, content_dir)
    import_writing(db, content_dir)
    db.commit()
    return n


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        sys.exit(0 if check() else 1)
    elif cmd == "import":
        from .db import SessionLocal

        with SessionLocal() as db:
            print(f"Đã import {import_content(db)} grammar point, cùng topic, đề viết và tiêu chí")
    else:
        sys.exit(__doc__)
