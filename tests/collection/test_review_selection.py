from dataclasses import replace
from types import SimpleNamespace
import numpy as np
import pytest

from test_acquisition_diagnostics import edge_task, fake_asts
from collectbench.contracts import ObservedState
from collectbench.review_selection import quota_order, matched_plan, evaluate_order, replay, verify_order
from collectbench.asts_jar import ranked_completion
from collectbench.utils import read_json, atomic_json


class PaidMean:
    def infer(self,task,state):
        values=state.values[state.mask]
        mean=float(values.mean()) if len(values) else 0.
        return SimpleNamespace(prediction=np.full(task.n_entries,mean))


def empty(task):
    return ObservedState(np.full(task.n_entries,np.nan),np.zeros(task.n_units,bool),0.,0)


def test_quota_random_preserves_grouped_edge_tile_allocations():
    task=replace(edge_task(),budget_cap=2.4)
    layout=fake_asts(features=2)
    order,total,quotas=ranked_completion(task,empty(task),layout,task.budget_cap)
    draws=[]
    for seed in range(20):
        other,q=quota_order(task,empty(task),layout,seed)
        assert list(q)==list(quotas)
        assert len(set(other))==total
        assert sum(task.unit_costs[other])<=task.budget_cap
        draws.append(tuple(other))
    assert len(set(draws))>1


def test_matched_actions_paid_only_equal_count_cost_and_quota():
    task=replace(edge_task(),budget_cap=3.4)
    layout=fake_asts(features=2)
    state=empty(task)
    plan=matched_plan(task,state,layout,2,8,7)
    assert len(plan['actions'])==17
    quotas=plan['actions'][0]['policy_metadata']['tile_counts']
    for row in plan['actions']:
        assert len(row['units'])==2 and row['cost']==2.
        if row['selector'].startswith('quota_'):
            assert row['policy_metadata']['tile_counts']==quotas
    assert plan==matched_plan(task,state,layout,2,8,7)


def test_real_return_error_accounting_and_tamper_detection(tmp_path):
    task=replace(edge_task(),budget_cap=2.4)
    truth=np.arange(task.n_entries,dtype=float)
    result=evaluate_order(task,truth,PaidMean(),[1,3],1,tmp_path/'trajectory',{})
    assert len(result['rows'])==3
    assert result['rows'][-1]['count']==2
    assert np.isclose(result['rows'][0]['fixed_nmae']-result['rows'][-1]['fixed_nmae'],
        result['cumulative_direct_removal']+result['cumulative_remaining_change'])
    with (tmp_path/'trajectory/evidence.npz').open('ab') as f:f.write(b'x')
    with pytest.raises(ValueError,match='Changed'):verify_order(tmp_path/'trajectory')


def test_replay_exact_report_count_and_full_payloads(tmp_path):
    task=replace(edge_task(),budget_cap=3.4)
    truth=np.arange(task.n_entries,dtype=float)
    result=replay(task,truth,PaidMean(),fake_asts(features=2),[1,3,0],.25,1,3,3,tmp_path,{})
    assert result['actual_report_count']==1 and result['cost_before']==1.
    with np.load(tmp_path/'evidence.npz') as a:
        assert np.isfinite(a['state_values']).sum()==2
        assert np.all(a['purchased'].sum(axis=1)==2)
    assert result['status']=='completed'


def test_invalid_or_overspending_order_rejected(tmp_path):
    task=edge_task()
    with pytest.raises(ValueError,match='Invalid'):
        evaluate_order(task,np.zeros(task.n_entries),PaidMean(),[0,0],1,tmp_path,{})


def test_cumulative_summary_must_match_raw_predictions(tmp_path):
    task=replace(edge_task(),budget_cap=2.4)
    result=evaluate_order(task,np.arange(task.n_entries,dtype=float),PaidMean(),[1,3],1,tmp_path,{})
    result["cumulative_direct_removal"]+=1.
    atomic_json(tmp_path/"result.json",result)
    with pytest.raises(ValueError,match="Cumulative summary"):
        verify_order(tmp_path)
