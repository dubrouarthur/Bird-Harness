import pytest
from birds.canvas import work_evidence as rules


def test_prompts_follow_real_evidence():
    p = {"head":"a","made":[]}
    m = {}
    assert not rules.repository_step(p,m,7)
    assert "No file change" in rules.repository_step(p,m,8)
    assert not rules.repository_step(p,m,9)
    p.update(head="b",made=["b"])
    assert "verification" in rules.repository_step(p,m,16)
    p.update(check_evidence={"one":{"head":"b","status":"failed","regression":True}})
    assert "passed initially" in rules.repository_step(p,m,32)


def test_output_dedup():
    mem={}
    p = {"head":"a","last_run":{"head":"a","exit":0,"ok":True,"complete":True}}
    text = "exit 0\nlong and useful investigation of source\nadditional check with 10 results"
    assert rules.new_repo_output(p,mem,"a",text)
    assert not rules.new_repo_output(p,mem,"a",text.replace("10","124"))
    assert not rules.new_repo_output(p,mem,"a","exit 0\nskip")
    assert "source" not in str(mem)


@pytest.mark.parametrize("mut",[{"timed_out":True},{"complete":False},{"exit":1},{"ok":False},
                                {"background":True},{"head":"other"},{"unverified":True}])
def test_unconfirmed(mut):
    p = {"head":"a","last_run":{"head":"a","exit":0,"ok":True,"complete":True,**mut}}
    assert not rules.new_repo_output(p,{},"a","test of new orders\n"*10)


@pytest.mark.parametrize('notice', ['', 'No committed change.', 'Cannot verify the requested Git commit.'])
def test_git_state_cannot_erase_regression(notice):
    p = {'head': 'new', 'made': ['new'],
         'check_evidence': {'first': {'head': 'new','status': 'failed','regression': True}}}
    note = rules.repository_step(p, {}, 8)
    text = rules.git_progress(notice, note)
    assert 'Fix the cause and rerun that check' in text
    assert (notice or 'commit is present') in text
    assert 'conclude' not in text
