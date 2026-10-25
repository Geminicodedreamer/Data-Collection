"""Explicit GAIN and BRITS adaptations for the registered paid-mask study.

Local reimplementations of the core objectives, not original-author releases.
Both use synthetic report masks on training records only. No supervised hidden
evaluation value enters prediction. See docs/REVIEW_DEEP_ADAPTATIONS.md.
"""
from __future__ import annotations
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .review_decoders import assemble_training, paid_matrix, lag_embed
from .quality import deliver
from .utils import array_hash,digest

DEEP_METHODS=("gain","brits")
DEEP_DEFAULTS=dict(updates=256,hidden=64,sequence_length=64,batch_size=8,learning_rate=.001,
    observed_fraction=.4,hint_rate=.9,gain_alpha=100.,consistency=.1,gradient_clip=5.,lag_radius=2)


class RITS(nn.Module):
    def __init__(self,channels,hidden):
        super().__init__();self.hidden=hidden
        self.decay_h=nn.Linear(channels,hidden)
        self.decay_x_weight=nn.Parameter(torch.ones(channels))
        self.decay_x_bias=nn.Parameter(torch.zeros(channels))
        self.history=nn.Linear(hidden,channels)
        self.features=nn.Linear(channels,channels)
        self.register_buffer("off_diagonal",1-torch.eye(channels))
        self.combine=nn.Linear(channels*2,channels)
        self.cell=nn.LSTMCell(channels*2,hidden)

    def forward(self,x,mask):
        h=x.new_zeros(x.shape[0],self.hidden);c=h.clone();delta=x.new_zeros(x.shape[0],x.shape[2])
        outputs=[];loss=x.new_zeros(())
        for t in range(x.shape[1]):
            if t:delta=1+(1-mask[:,t-1])*delta
            gamma_h=torch.exp(-F.relu(self.decay_h(delta)))
            gamma_x=torch.exp(-F.relu(delta*self.decay_x_weight+self.decay_x_bias))
            h=h*gamma_h
            history=self.history(h)
            current=mask[:,t]*x[:,t]+(1-mask[:,t])*history
            feature=F.linear(current,self.features.weight*self.off_diagonal,self.features.bias)
            beta=torch.sigmoid(self.combine(torch.cat([gamma_x,mask[:,t]],dim=-1)))
            estimate=beta*feature+(1-beta)*history
            denom=mask[:,t].sum().clamp(min=1)
            loss=loss+sum(((candidate-x[:,t]).abs()*mask[:,t]).sum()/denom for candidate in (history,feature,estimate))
            completed=mask[:,t]*x[:,t]+(1-mask[:,t])*estimate
            h,c=self.cell(torch.cat([completed,mask[:,t]],dim=-1),(h,c))
            outputs.append(completed)
        return torch.stack(outputs,dim=1),loss/max(1,x.shape[1])


class BRITS(nn.Module):
    def __init__(self,channels,hidden):
        super().__init__();self.forward_model=RITS(channels,hidden);self.backward_model=RITS(channels,hidden)
    def forward(self,x,mask):
        a,la=self.forward_model(x,mask)
        b,lb=self.backward_model(x.flip(1),mask.flip(1));b=b.flip(1)
        return (a+b)/2,la+lb,torch.mean(torch.abs(a-b))


def _mlp(inputs,outputs,hidden,sigmoid=False):
    layers=[nn.Linear(inputs,hidden),nn.ReLU(),nn.Linear(hidden,hidden),nn.ReLU(),nn.Linear(hidden,outputs)]
    if sigmoid:layers.append(nn.Sigmoid())
    return nn.Sequential(*layers)


def record_mask(record,rng,rate):
    values=np.asarray(record.normalized)
    ids=record.unit_of_entry
    if ids is None:ids=np.arange(values.size).reshape(values.shape)
    ids=np.asarray(ids);eligible=np.unique(ids[(ids>=0)&np.isfinite(values)])
    selected=rng.choice(eligible,int(np.floor(len(eligible)*rate)),replace=False) if len(eligible) else []
    return np.isin(ids,selected)&np.isfinite(values)


class DeepDecoder:
    def __init__(self,method,*,seed=0,device="cpu",settings=None):
        if method not in DEEP_METHODS:raise ValueError(method)
        self.method,self.seed,self.device=method,int(seed),str(device)
        self.settings=dict(DEEP_DEFAULTS,**(settings or {}));self.last_inference={}

    def fit(self,records,*,forbidden_ids=()):
        records=list(records)
        self.training,audit=assemble_training(records,forbidden_ids=forbidden_ids,seed=self.seed,max_rows=4096,lag_radius=0)
        if self.device.startswith("cuda") and not torch.cuda.is_available():raise RuntimeError("Requested CUDA is unavailable")
        channels=self.training.shape[1];self.channels=channels
        rng=np.random.default_rng(self.seed);torch.manual_seed(self.seed)
        if torch.cuda.is_available():torch.cuda.manual_seed_all(self.seed)
        hidden=self.settings["hidden"];lr=self.settings["learning_rate"];history=[]
        if self.method=="gain":
            lo=np.nanmin(self.training,axis=0);hi=np.nanmax(self.training,axis=0)
            self.low=np.nan_to_num(lo);self.span=np.where(np.isfinite(hi-lo)&(hi-lo>1e-6),hi-lo,1.)
            width=(2*self.settings["lag_radius"]+1)*channels
            self.network=_mlp(2*width,width,hidden,True).to(self.device)
            discriminator=_mlp(2*width,width,hidden).to(self.device)
            optimizer=torch.optim.Adam(self.network.parameters(),lr=lr)
            dopt=torch.optim.Adam(discriminator.parameters(),lr=lr)
        else:
            self.network=BRITS(channels,hidden).to(self.device)
            optimizer=torch.optim.Adam(self.network.parameters(),lr=lr)
        for step in range(self.settings["updates"]):
            if self.method=="gain":
                r=records[int(rng.integers(len(records)))];radius=self.settings["lag_radius"]
                values=np.asarray(r.normalized).reshape(-1,channels)
                mask=record_mask(r,rng,self.settings["observed_fraction"]).reshape(values.shape)
                unit=np.clip((values-self.low)/self.span,0,1)
                emb=lag_embed(unit,radius);m=lag_embed(mask.astype(float),radius)
                ids=rng.integers(len(values),size=min(128,len(values)))
                valid=np.isfinite(emb[ids]);known=np.nan_to_num(m[ids])*valid
                x=torch.as_tensor(np.nan_to_num(emb[ids]),dtype=torch.float32,device=self.device)
                m=torch.as_tensor(known,dtype=torch.float32,device=self.device)
                valid=torch.as_tensor(valid,dtype=torch.float32,device=self.device)
                noise=torch.rand_like(x)*.01;input_x=m*x+(1-m)*noise
                hint_known=(torch.rand_like(x)<self.settings["hint_rate"]).float()*valid
                hint=hint_known*m+.5*(1-hint_known)
                generated=self.network(torch.cat([input_x,m],dim=-1))
                complete=m*x+(1-m)*generated
                dopt.zero_grad();logits=discriminator(torch.cat([complete.detach(),hint],dim=-1))
                # Entries whose mask is disclosed in the hint are excluded.
                undisclosed=(1-hint_known)*valid
                dl=(F.binary_cross_entropy_with_logits(logits,m,reduction="none")*undisclosed).sum()/undisclosed.sum().clamp(min=1)
                dl.backward();dopt.step()
                optimizer.zero_grad()
                logits=discriminator(torch.cat([complete,hint],dim=-1))
                missing=(1-m)*valid
                adversarial=(F.softplus(-logits)*missing).sum()/missing.sum().clamp(min=1)
                reconstruction=((generated-x).square()*m).sum()/m.sum().clamp(min=1)
                loss=adversarial+self.settings["gain_alpha"]*reconstruction
            else:
                xs=[];ms=[];length=self.settings["sequence_length"]
                for _ in range(self.settings["batch_size"]):
                    r=records[int(rng.integers(len(records)))];v=np.asarray(r.normalized).reshape(-1,channels)
                    m=record_mask(r,rng,self.settings["observed_fraction"]).reshape(v.shape)
                    start=int(rng.integers(max(1,len(v)-length+1)))
                    v=v[start:start+length];m=m[start:start+length]
                    # Short records remain within their boundary; padded positions
                    # are missing and excluded from observed reconstruction loss.
                    xs.append(np.pad(np.nan_to_num(v),((0,length-len(v)),(0,0))))
                    ms.append(np.pad(m,((0,length-len(m)),(0,0))))
                x=torch.as_tensor(np.array(xs),dtype=torch.float32,device=self.device)
                m=torch.as_tensor(np.array(ms),dtype=torch.float32,device=self.device)
                optimizer.zero_grad();_,observed,consistency=self.network(x*m,m)
                loss=observed+self.settings["consistency"]*consistency
            if not torch.isfinite(loss):raise ValueError("Nonfinite deep baseline training loss")
            loss.backward();nn.utils.clip_grad_norm_(self.network.parameters(),self.settings["gradient_clip"]);optimizer.step()
            history.append(float(loss.detach().cpu()))
        self.network.eval()
        weights={k:array_hash(v.detach().cpu().numpy()) for k,v in self.network.state_dict().items()}
        self.audit=dict(audit,method=self.method,settings=self.settings,seed=self.seed,compute_device=self.device,
            implementation="local core-objective reimplementation with report-mask and window adaptations",
            training_history=history,weights=weights)
        self.audit["fit_identity"]=digest(self.audit)
        return self

    def save(self,path):
        arrays={k:v.detach().cpu().numpy() for k,v in self.network.state_dict().items()}
        if self.method=="gain":arrays.update(normalization_low=self.low,normalization_span=self.span)
        np.savez_compressed(path,**arrays)

    def predict(self,task,state):
        if task.public_metadata.get("sample_id") in self.audit["training_ids"]:raise ValueError("Evaluation record used for training")
        native=paid_matrix(task,state)
        with torch.no_grad():
            if self.method=="gain":
                unit=np.clip((native-self.low)/self.span,0,1)
                embedded=lag_embed(unit,self.settings["lag_radius"])
                mask=np.isfinite(embedded);rng=np.random.default_rng(self.seed)
                x=np.where(mask,embedded,rng.uniform(0,.01,embedded.shape))
                chunks=[]
                for start in range(0,len(x),1024):
                    xx=torch.as_tensor(x[start:start+1024],dtype=torch.float32,device=self.device)
                    mm=torch.as_tensor(mask[start:start+1024],dtype=torch.float32,device=self.device)
                    chunks.append(self.network(torch.cat([xx,mm],dim=-1)).cpu().numpy())
                result=np.concatenate(chunks)
                start=self.settings["lag_radius"]*self.channels
                result=result[:,start:start+self.channels]*self.span+self.low
            else:
                length=self.settings["sequence_length"];parts=[]
                # Native record order; recurrent state resets at fixed windows.
                for start in range(0,len(native),length):
                    v=native[start:start+length];m=np.isfinite(v)
                    x=torch.as_tensor(np.nan_to_num(v)[None],dtype=torch.float32,device=self.device)
                    mm=torch.as_tensor(m[None],dtype=torch.float32,device=self.device)
                    prediction,_,_=self.network(x,mm);parts.append(prediction[0].cpu().numpy())
                result=np.concatenate(parts)
        self.last_inference=dict(device=self.device,paid_mask_hash=array_hash(state.mask),
            sequence_length=self.settings["sequence_length"],window_boundary_reset=self.method=="brits")
        prediction=result.reshape(-1)[task.target_ids]*task.scales+task.means
        return deliver(prediction,state,task)
