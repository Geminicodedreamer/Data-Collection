import numpy as np
import pytest
torch=pytest.importorskip('torch')
from test_review_decoders import example
from collectbench.contracts import ObservedState
from collectbench.review_decoders import TrainingRecord
from collectbench.review_deep_decoders import DeepDecoder,record_mask


@pytest.mark.parametrize('method',['gain','brits'])
def test_deep_training_inference_boundary_and_reproducibility(method,tmp_path):
    torch.set_num_threads(1)
    task,training,truth,bought=example()
    settings=dict(updates=3,hidden=8,sequence_length=6,batch_size=2)
    decoder=DeepDecoder(method,settings=settings).fit(training,forbidden_ids=['heldout'])
    changed=truth.copy();changed[~bought]+=1000
    a=decoder.predict(task,ObservedState(np.where(bought,truth,np.nan),bought,float(bought.sum()),1))
    b=decoder.predict(task,ObservedState(np.where(bought,changed,np.nan),bought,float(bought.sum()),1))
    assert np.isfinite(a).all()
    np.testing.assert_array_equal(a,b)
    np.testing.assert_array_equal(a[bought],truth[bought])
    assert len(decoder.audit['training_history'])==3
    other=DeepDecoder(method,settings=settings).fit(training,forbidden_ids=['heldout'])
    assert decoder.audit['weights']==other.audit['weights']
    decoder.save(tmp_path/'weights.npz')
    with np.load(tmp_path/'weights.npz') as f:assert len(f.files)>2
    with pytest.raises(ValueError,match='overlaps'):
        DeepDecoder(method,settings=settings).fit(training,forbidden_ids=[training[0].sample_id])


def test_training_mask_keeps_complete_report_payloads():
    record=TrainingRecord('train',np.ones((10,3)),unit_of_entry=np.repeat(np.arange(10),3).reshape(10,3))
    m=record_mask(record,np.random.default_rng(9),.4)
    assert m.sum()==12
    assert np.all(m==m[:,0,None])
