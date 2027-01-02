import copy
from datetime import date

from researchreadernerd.consider import BenchmarkUsers, Consideration, Link, Suggestion
from researchreadernerd.report import render_report
from researchreadernerd.schema import PaperAnalysis

from .conftest import SAMPLE_ANALYSIS


def render(data=SAMPLE_ANALYSIS):
    return render_report(
        PaperAnalysis.model_validate(data), source="paper.pdf", model="claude-opus-5-5", today=date(2026, 10, 22)
    )


def test_sections_present():
    report = render()
    assert report.startswith("# A Sample Paper")
    for heading in ("## Summary", "## R2: Benchmarks", "## Caveats"):
        assert heading in report
    assert "2026-10-22" in report


def test_proposed_method_bold_and_pipes_escaped():
    report = render()
    assert "| **SampleNet** | accuracy | 91.2 ± 0.3 | Table 2 |" in report
    assert "| Baseline \\| v2 |" in report


def test_backslash_before_a_pipe_stays_inside_the_cell():
    # "Baseline \| v2" as printed: escaping only the pipe would leave "\\|",
    # which Markdown reads as a literal backslash followed by a cell break.
    data = copy.deepcopy(SAMPLE_ANALYSIS)
    data["benchmarks"][0]["results"][1]["method"] = "Baseline \\| v2"
    assert "| Baseline \\\\\\| v2 |" in render(data)


def test_links_survive_parentheses_in_the_url_and_brackets_in_the_title():
    # DOI URLs can contain parentheses, and paper titles can contain brackets:
    # "[title](url)" would end the link early and point at a truncated address.
    consideration = Consideration(
        suggestions=[Suggestion(
            name="OtherBench", why="It fits.", found_by=["references"], evidence=[],
            links=[Link(title="OtherBench [revisited]", url="https://doi.org/10.1016/S0140-6736(20)30183-5")],
        )],
        used_by=[BenchmarkUsers(
            benchmark="ToyBench",
            source=Link(title="ToyBench (the paper)", url="https://doi.org/10.1000/(xyz)123"),
            papers=[Link(title="A citer [2020]", url="https://example.com/a b")],
        )],
        field="Machine learning", themes=[], catalog_queries=[], stats={}, notes=[],
    )
    report = render_report(
        PaperAnalysis.model_validate(SAMPLE_ANALYSIS), source="paper.pdf",
        model="claude-opus-5-5", today=date(2026, 10, 22), consideration=consideration,
    )
    assert "[OtherBench \\[revisited\\]](<https://doi.org/10.1016/S0140-6736(20)30183-5>)" in report
    assert "[ToyBench (the paper)](<https://doi.org/10.1000/(xyz)123>)" in report
    assert "[A citer \\[2020\\]](<https://example.com/a%20b>)" in report


def test_empty_analysis():
    data = dict(SAMPLE_ANALYSIS, benchmarks=[], caveats=[])
    report = render(data)
    assert "No benchmarks were identified." in report
    assert "## Caveats" not in report
