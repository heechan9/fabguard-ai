"""Synthetic grid noise/missingness stress benchmark. No optical or field claims."""
import argparse
import csv
import json
import math
from pathlib import Path
import platform
import time
import hashlib
import numpy as np

SHAPES = ("convex", "concave", "saddle", "local_bump")
NOISE = (0., .25, 1.)
MISSING = (0., .1, .3)
PATTERNS = ("random", "block")
METHODS = ("observed_only", "nearest_fill", "quadratic_fill")
FIELDS = ("seed","shape","noise_um","missing_fraction","mask_pattern","method","cells",
          "observed_cells","missing_cells","true_range_um","estimated_range_um","range_error_um",
          "abs_range_error_um","missing_rmse_um","full_rmse_um","status")

def geometry(side):
    y,x=np.meshgrid(np.linspace(-1,1,side),np.linspace(-1,1,side),indexing="ij")
    xf,yf=x.ravel(),y.ravel()
    xy=np.column_stack((xf,yf))
    design=np.column_stack((np.ones(xf.size),xf,yf,xf*xf,xf*yf,yf*yf))
    return xf,yf,xy,design

def surface(shape,x,y,rng):
    amp=rng.uniform(5.,20.)
    if shape=="convex": z=amp*(x*x+y*y)/2
    elif shape=="concave": z=-amp*(x*x+y*y)/2
    elif shape=="saddle": z=amp*x*y
    elif shape=="local_bump":
        cx,cy=rng.uniform(-.55,.55,2); width=rng.uniform(.12,.35)
        z=amp*np.exp(-((x-cx)**2+(y-cy)**2)/(2*width*width))
    else: raise ValueError("unknown_shape")
    return z

def mask_order(xy,pattern,rng):
    if pattern=="random": return rng.permutation(len(xy))
    if pattern=="block":
        center=rng.uniform(-1,1,2)
        return np.argsort(np.sum((xy-center)**2,axis=1),kind="stable")
    raise ValueError("unknown_pattern")

def reconstruct(measured,observed,xy,design,method):
    # Never receive true values or the noise-free field.
    if method not in METHODS: raise ValueError("unknown_method")
    if method=="observed_only": return None
    result=measured.copy()
    missing=~observed
    if not np.any(missing): return result
    if method=="nearest_fill":
        seen=np.flatnonzero(observed); holes=np.flatnonzero(missing)
        distances=np.sum((xy[holes,None,:]-xy[None,seen,:])**2,axis=2)
        result[holes]=measured[seen[np.argmin(distances,axis=1)]]
    elif method=="quadratic_fill":
        fit,_,rank,_=np.linalg.lstsq(design[observed],measured[observed],rcond=None)
        if rank!=design.shape[1]: raise ValueError("rank_deficient")
        result[missing]=design[missing]@fit
    else: raise ValueError("unknown_method")
    if not np.all(np.isfinite(result)): raise ValueError("nonfinite_reconstruction")
    return result

def evaluate_case(truth,measured,observed,xy,design,method):
    if measured.shape!=truth.shape or observed.shape!=truth.shape: raise ValueError("shape_mismatch")
    if not observed.any() or not np.isfinite(measured[observed]).all(): raise ValueError("no_valid_observation")
    true_range=float(np.ptp(truth))
    result={"true_range_um":true_range,"estimated_range_um":None,"range_error_um":None,
            "abs_range_error_um":None,"missing_rmse_um":None,"full_rmse_um":None,"status":"ok"}
    try: pred=reconstruct(measured,observed,xy,design,method)
    except (ValueError,np.linalg.LinAlgError):
        result["status"]="hold";return result
    est=float(np.ptp(measured[observed] if pred is None else pred))
    result.update(estimated_range_um=est,range_error_um=est-true_range,abs_range_error_um=abs(est-true_range))
    if pred is not None:
        result["full_rmse_um"]=float(np.sqrt(np.mean((pred-truth)**2)))
        if (~observed).any():
            result["missing_rmse_um"]=float(np.sqrt(np.mean((pred[~observed]-truth[~observed])**2)))
    return result

def iter_rows(seeds=100,seed_start=12000,side=25):
    x,y,xy,design=geometry(side)
    count=len(x)
    for seed in range(seed_start,seed_start+seeds):
        for si,shape in enumerate(SHAPES):
            rng=np.random.default_rng(np.random.SeedSequence([seed,si]))
            truth=surface(shape,x,y,rng)
            noise_draw=rng.standard_normal(count)
            orders={p:mask_order(xy,p,rng) for p in PATTERNS}
            for level in NOISE:
                noisy=truth+level*noise_draw
                for frac in MISSING:
                    for pattern in (("none",) if frac==0 else PATTERNS):
                        observed=np.ones(count,dtype=bool)
                        if frac:
                            observed[orders[pattern][:math.floor(count*frac)]]=False
                        measured=np.where(observed,noisy,np.nan)
                        for method in METHODS:
                            row=dict(seed=seed,shape=shape,noise_um=level,missing_fraction=frac,
                                     mask_pattern=pattern,method=method,cells=count,
                                     observed_cells=int(observed.sum()),missing_cells=int((~observed).sum()))
                            row.update(evaluate_case(truth,measured,observed,xy,design,method))
                            yield row

def summarize(rows):
    groups={}
    for row in rows:
        key=tuple(row[k] for k in ("shape","noise_um","missing_fraction","mask_pattern","method"))
        groups.setdefault(key,[]).append(row)
    output=[]
    for key,group in sorted(groups.items()):
        good=[r for r in group if r["status"]=="ok"]
        s=dict(zip(("shape","noise_um","missing_fraction","mask_pattern","method"),key))
        s.update(cases=len(group),ok=len(good),hold=len(group)-len(good))
        for field in ("range_error_um","abs_range_error_um","missing_rmse_um","full_rmse_um"):
            values=[r[field] for r in good if r[field] is not None]
            s["n_"+field]=len(values)
            s["mean_"+field]=float(np.mean(values)) if values else None
        output.append(s)
    return output

def write_csv(path,rows,fields):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def run(out,seeds=100,seed_start=12000,side=25):
    if type(seeds) is not int or not 1<=seeds<=1000 or type(side) is not int or not 5<=side<=41:
        raise ValueError("unsupported_experiment_size")
    if type(seed_start) is not int or seed_start<0:raise ValueError("invalid_seed_start")
    out=Path(out)
    if out.exists() or out.is_symlink(): raise FileExistsError(out)
    start=time.perf_counter()
    rows=list(iter_rows(seeds,seed_start,side))
    expected=seeds*len(SHAPES)*len(NOISE)*5*len(METHODS)
    keys=[tuple(r[k] for k in ("seed","shape","noise_um","missing_fraction","mask_pattern","method")) for r in rows]
    if len(rows)!=expected or len(set(keys))!=expected:raise RuntimeError("incomplete_or_duplicate_grid")
    summary=summarize(rows)
    out.mkdir(parents=True,exist_ok=False)
    write_csv(out/"warpage_results.csv",rows,FIELDS)
    write_csv(out/"warpage_summary.csv",summary,list(summary[0]))
    meta={"scope":"synthetic gridded height observations only; no deflectometry reconstruction or physical warpage claim",
          "seeds":seeds,"seed_start":seed_start,"grid_side":side,"rows":len(rows),"groups":len(summary),
          "replay_args":["--out","NEW_OUTPUT_DIRECTORY","--seeds",str(seeds),
                         "--seed-start",str(seed_start),"--side",str(side)],
          "python":platform.python_version(),"numpy":np.__version__,"platform":platform.platform(),
          "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          "elapsed_seconds":time.perf_counter()-start,
          "csv_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.csv"))}}
    (out/"meta.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(meta,indent=2))
    return meta

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seeds",type=int,default=100)
    p.add_argument("--seed-start",type=int,default=12000)
    p.add_argument("--side",type=int,default=25)
    args=p.parse_args()
    run(args.out,args.seeds,args.seed_start,args.side)
