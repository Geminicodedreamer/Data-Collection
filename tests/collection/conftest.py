import numpy as np
import pytest
from collectbench.contracts import TaskSpec, QualityContract, QualityGroup

@pytest.fixture
def task():
    return TaskSpec("tiny","synthetic","test-v1",(4,1),np.arange(4),np.arange(4),np.array([1.,2.,3.,4.]),
                    np.zeros(4,int),np.zeros(4),np.ones(4),np.column_stack([np.full(4,.5),np.linspace(0,1,4)]),
                    QualityContract((QualityGroup("global",np.arange(4),.2),QualityGroup("overlap",np.array([1,2]),.3))),
                    7.,bounds=(0.,1.),public_metadata={"normalization_hash":"unit"})

@pytest.fixture
def truth(): return np.array([.1,.3,.6,.9])
