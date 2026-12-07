"""Read-only verification of the original 39193074847 Actions artifacts.
This is not a replacement simulation, nor a reproduction of draft-release ZIP packaging.
"""
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib, io, json, os, zipfile, time
import numpy as np
from scipy.stats import t as student_t
ROOT=Path('/mnt/data')
OUT=ROOT/'q4_confirm160_preservation_20261202'
SOURCE_RUN=39193074847
SOURCE_COMMIT='f7792629b35b07e93ac9c98f8feb4d3894da85eb'
EPS=np.array([0,.005,.01,.02,.05])
# Frozen original Actions API identifiers, sizes and SHA-256 values, not new file digests.
META='''0 12160343838 51283855 094b99287ef494a7894372524edaa762542a916296d5c337db0bc44b5edcf40a
1 12161111603 50380803 8cb183fea2011b7dcda7a25f2597b0ad378b217befc82d13a2d1e376a1470e08
2 12160648867 48993103 fe2fabe5571e7084736a63a5acaa3d1d590dc0289e1910c3e425a04e975a1130
3 12160673762 49191541 b72b9e2933ffe16cab6f5a6cef01fbc000a290ceeab1ef164fac33c2810e4a0f
4 12161077076 49717851 6fd52667ae25a269b077d84cd812f5dad1a2442799b60fa0f100b98ca844eb14
5 12160398392 49208014 92f5af48df0465908115ec65f6b65ea162238e38aeebe4646bb983d8448a0d18
6 12161246349 49799195 b98ca8eba83a4e8f82a109218b8079f719d33f06c74b834e84adedb4b0fd0ec6
7 12160891481 48195006 d2497af545878087025b6d62c8f395f9c8b43249a4c3bf0b541a952fe3a6289a
8 12160758826 48992304 0de57b300a2711b0d2aa04cbd51f1ff14a558751ebf1e7013cb4b71c378d7cdc
9 12160818850 50304003 8c218049bc4b8345251b2ab6f05c9d0f045b95188ed4ee96f7978be5cbff3ef2
10 12161191356 50065593 62c976b23f71f6f7ca9a1f3ee675c9d8a56fea90fad6d1f92ba29a3dc6fc758a
11 12161341974 51057064 fb6a2fad696bf1b852869b074a9f2c63f35acd5117904b19ff8a7c8608e554c0
12 12161335988 51268812 ef627da1458a71acf79589b23863c43299c6543ffaefa91269073491d5752abb
13 12161038213 49730079 0b663fd92bc0a5d043515bb5df5432d4ccc06f30e6ac3c5f8aeab5961821204d
14 12160702752 51530159 6a92752a0311dcb1ce0ad83e7a8e8134dcebc532e8562f0aad1778ab6fab1a3a
15 12160684564 48692601 b160600e18907cf6154cfe77b79be67a3b979f4cbdbcd46028cdb75c81707497
16 12160324858 49032291 e7578fbea5768177175b47868fe54e0ba4e4dc747be1e6387e955ab687c3e4a0
17 12160884513 48891380 11b5e0fffe7e0545fa7ed2339642cc5332255b51e7f9d13f7819e7331a357f5a
18 12161810133 48356299 3853bf3afff3101d259f4dec3b432ff177c2b2dc655633d3137e9b84ea123239
19 12161725309 49959774 b5fe591585a0a61044f2e82ffefb2632749ea0e3460349f5ce3a0014e43db246
20 12161073850 49882758 bb2e3d8c2e8664f08199bd1670091b4b13708df4f2653f3b24ab305caee76816
21 12161421011 48479755 0a86f3de60b6023920392df4a2f7a674e65f2638108c1e180aa0741c7bab201d
22 12161357847 49771073 1d95d3f995b2c0ae48b4cbcb0d8a6620fc3436464a3f38440bda4022e920cf25
23 12161875618 50196386 0f135afafbc363970c1e44716edea07edb9041cd4e7ee4cc935716ab6e2dc59e
24 12161671631 49762663 61493c7cda3eeba39fc697273a82fdecd1934b2bd789625f41750b85ebb75347
25 12161621993 49201061 72c0598842d970fe83b5253b64693a2e0d07261dc6142295e28e9de380c0ff93
26 12160994577 48144224 25e40f5c8d5cf4c0cd699cacf7c9a7a97b62624ff53372337990b394d65877a6
27 12161816210 50442475 0e6e59015052dbe3b8759cecbe3d351dca8c154a2876737b660dd29b8dc27308
28 12161058090 49848192 f2b0d310ead90667af5fc693b6b8ea9dfa229a842fd8360dcf255f91f689a63e
29 12161657264 49704239 db9927aa6655ffdb67c5b13b06d020db5c6aad6c55525016f8ad35aef1fede06
30 12162020500 49960022 eb24ac24761203ca773cf4a21614bc0b1f41a76eae27f48ecb7ce3e1ad4a7a46
31 12161043390 49799908 8fe020591980da616e56f4910d1237b01498ccf6eca7dd2caeef4e95d298bac4
summary 12161199381 13913101 a83e5aae7c067b27f2b0c6320fcf4157764e70efd7dfc5bdd251e94209e82075'''
# Hash list bytes pinned in the historical 97-asset release receipt.
HASH_PINS='''69a0b513aa5f9ca6559d81c987e6f8ecdacab62319fb87cf93417a7f482948a6
ff00987a44224e21816f653d3f10379ca0643ceac387cb693e5c53e87c3f5ec4
0cb4af88ec4aa3163eeae812b16675685026b5273372221d54e5ff2e056a071b
1feea8a898193d786107cae1d49d6048302a94e7437de1be974f3211f6f67ab4
9534133edd4cf8eb89af397d0e890cb389d02af2c83e00c720ae5d073cc734c6
3746bc70a6b9aa7ff8e6fac28a707efabd280ab028e5af921094ec0c45351373
84a2db778cce497ee8159c0eefb116d5c08ac3f1e700248104203c55e662720b
2f9f1077fcaeff7002adafe43153cb567c70d59c2c5c7c1
664294d1c73b33bab914515c1ca76bdffa9f80f8ff7b82b12b67aa582167bf54
a6b41282988a8a6a4891e5f96fb91f0f97e6cb4afee08a2c562204af0202083d
d2a850f59f9f1c0765a3b2897f9bbfe6fb1937937299333ba5d1bae15dbf388e
cb2d1da10320173709d6240a091d19ea9aa56eea5f076cb481f51c8dbb3df3e1
6ff386bf30a3b2a87f06881044e8798c9a8e65087d95508b112025a80b620601
ba8a12e8c44bd629e83b4fe8d22327a2353706d80f94400e749ce0761698f6fa
b7bcb8a3c512212993ae4caf7bdaa8c2071c4dfd7756e7faabaf77c782231ec5
a39e361b91869f2fb9bc6f9345f6249536ba09c16e06e77c3d4336bafd50846c
2c075c2d604736a93408d5fdf3cc811b175b549e82a35165a26deb8e9501fabc
625e4dcb06e811117bac9b2a97ac78ebaf8c6653feff1cbefb78ef2264b75c47
f3ace134f3531c4b3622207e6d7742f353a88fd69274828a1ba75ffa4d9fe5d7
e4ca1cf7103c41c07a646fc6213af8ecbae0c518ef7fb2bb3b9b4a146b49b358
e5e92193b9df526c000669629dda65c3b9c65ca0f593328f13e39e3353164a
73993a4ee99c799598ebe31fb54b2285253217b891eaa3a7e59c4918c0c374a5
c54afaa756301136d268d417a9e34a9b51caef3645f4c97ac7a61aff6ef51b21
29808a6e0c856e0508d9a8c0e3eeb63e92c518a74f4a88003807e5b0b0ec1816
a0170ffc3e9ce5d7d9b9fb0415bbba719aebe0c2b395897c8bfdfce4a2d6d71c
88ca71ac458c3da64ad27b8b77c0afe93ff569f5df598e5b858a8585c2ec842f
6c27e9bd59a282a1bc6dcd09783aba0dba4b65d181189e132a323a02cdcb6b84
5c14ad9d61b91da70a5c7662a484267728f3cf5faca6fccebe972a19320cffd3
110c2ec5e04fc2f0b1359ed639d7771d3b8c55daf711ba2e8268dbcfacd28958
db234021d1fa4abca18466479dce16cb206eaacd0bfcc4534fefe4da1104ee8e
5578c2e0fe9c31037c23f284679d42fce9a8ad52b8ab0f9e3180c40755075b64
5cb51b2283068436b1c64547c7adecf1bd0430fcaf849bb5d959a99238f5f734'''.splitlines()
# Exact pins from the repository's JSON receipt (no inferred metadata).
HASH_PINS[7]='2f9f1077fcaeff7002adafe43153cb367570c8cad4e69ead8dbcf9302c2e5c36'
HASH_PINS[20]='e5e92193b9df526c00066962997dda65c3b9c65ca0f593328f13e39e3353164a'
SUMMARY_PIN='6a1ede3caa62a13f1c3be8b38c66d5d6985000f2f0a4369a6f1f89c7c8bb91c6'
# NB: fail closed if any copied digest is not a valid full SHA-256.
def sha(b): return hashlib.sha256(b).hexdigest()
def filehash(p):
    with p.open('rb') as h: return hashlib.file_digest(h,'sha256').hexdigest()
def require(x,msg):
    if not x: raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
artifacts=[]
for line in META.splitlines():
    i,id,size,digest=line.split();name='q3-confirm160-summary.zip' if i=='summary' else f'q3-confirm160-{i}-1.zip'
    artifacts.append(dict(shard=i if i=='summary' else int(i),artifact_id=int(id),filename=name,bytes=int(size),sha256=digest))

def founder(seed):
    rng=np.random.default_rng(np.random.SeedSequence([seed,1,0]));v=.5+rng.normal(0,.08,(48,3,2))
    a=1-np.abs(np.mod(v,2)-1);a[:,1,:]=rng.choice([.375,.5,.625],size=(48,2));rng.choice([.25,.5,.75],size=(48,2))
    first=np.tile([.25,.5,.75],16);np.random.default_rng((seed+39110)%(2**32)).shuffle(first);a[:,2,0]=first;a[:,2,1]=1-first
    return a
FOUNDERS={f:founder(f) for f in range(501001,501161)}

def load_summary():
    p=ROOT/artifacts[-1]['filename'];require(p.stat().st_size==artifacts[-1]['bytes'],'summary size');require(filehash(p)==artifacts[-1]['sha256'],'summary outer SHA')
    release_pins={};seals=[]
    with zipfile.ZipFile(p) as z:
        require(set(z.namelist())=={'SUMMARY160.json'}|{f'seals/{stem}-{i}.{ext}' for i in range(32) for stem,ext in [('hashes','txt'),('seal','json')]},'summary inventory')
        require(len(z.namelist())==65,'duplicate summary members')
        sraw=z.read('SUMMARY160.json');require(sha(sraw)==SUMMARY_PIN,'summary original release SHA');summary=json.loads(sraw)
        release_pins['SUMMARY160.json']=SUMMARY_PIN
        for i in range(32):
            raw=z.read(f'seals/hashes-{i}.txt');require(sha(raw)==HASH_PINS[i],f'hash list historical pin {i}')
            release_pins[f'hashes-{i}.txt']=sha(raw)
            pins={name:d for d,name in [line.split() for line in raw.decode().splitlines()]}
            require(set(pins)=={f'raw-shard-{i}.zip',f'seal-{i}.json'},'hash list contents')
            release_pins.update(pins)
            b=z.read(f'seals/seal-{i}.json');require(sha(b)==pins[f'seal-{i}.json'],f'seal pin {i}')
            seals.append((raw,b))
    require(len(release_pins)==97,'complete release identity ledger')
    return summary,seals,release_pins

def event(upper,target):
    loss=next((i for i,x in enumerate(upper) if x is not None and x < target-1e-12),None)
    death=next((i for i,x in enumerate(upper) if x is None),None)
    return (loss is not None and (death is None or loss<death),death is not None and (loss is None or death<loss),loss)

# Use only counts, diploid allele arrays and snapshot metadata to reproduce the endpoint
# traces. Full raw byte digests authenticate the other saved arrays; no fresh full
# pedigree/origin audit or biological replay is asserted.
def read_snapshot(z,key,inv,contract,initial,parent,task,target):
    raw=z.read('q3-work/states/'+key);require(sha(raw)==inv[key]['sha256'],f'raw hash {key}')
    with np.load(io.BytesIO(raw),allow_pickle=False) as a:
        require(set(a.files)=={'_meta','counts','alleles','allele_origin','mutation_flags','ids','birth_years'},'NPZ fields')
        m=json.loads(a['_meta'].tobytes());c=a['counts'];v=a['alleles']
    n=task['end']-task['start']+1
    require(m['task']==task and m['current']==task['end'] and m['target_I']==target and m['contract_sha256']==contract['contract_sha256'] and m['payload_sha256']==inv[key]['payload'],'snapshot metadata '+key)
    require(c.dtype==np.int64 and c.shape==(n,) and v.dtype==np.float64 and v.shape==(n,48,3,2),'raw dimensions '+key)
    require(np.all((c>=0)&(c<=48)) and np.isfinite(v).all(),'raw numeric domain '+key)
    live=np.arange(48)[None,:]<c[:,None];require(np.all(v[~live]==0),'nonzero padding '+key)
    require(np.all(np.isin(v[:,:,1,:][live],initial[:,1,:])) and np.all(np.isin(v[:,:,2,:][live],initial[:,2,:])),'new allele in closed I/A support '+key)
    if parent is None:
        require(m['parent_payload_sha256'] is None and c[0]==48 and np.array_equal(v[0],initial),'founder mismatch '+key)
    else:
        require(m['parent_payload_sha256']==parent[0] and c[0]==parent[1] and np.array_equal(v[0],parent[2]),'fork mismatch '+key)
    maxI=np.where(live[:,:,None],v[:,:,1,:],-np.inf).max(axis=(1,2));minA=np.where(live[:,:,None],v[:,:,2,:],np.inf).min(axis=(1,2))
    upper=[float(x) if size else None for x,size in zip(maxI,c)];lower=[float(x) if size else None for x,size in zip(minA,c)]
    return upper,lower,(m['payload_sha256'],int(c[-1]),v[-1].copy())

def worker(i):
    started=time.monotonic();item=artifacts[i];p=ROOT/item['filename'];require(p.stat().st_size==item['bytes'] and filehash(p)==item['sha256'],f'outer SHA/length {i}')
    with zipfile.ZipFile(ROOT/artifacts[-1]['filename']) as sz:
        hraw=sz.read(f'seals/hashes-{i}.txt');sraw=sz.read(f'seals/seal-{i}.json')
    seal=json.loads(sraw);contract=seal['contract'];inv=seal['inventory'];require(seal['complete'] is True and contract['shard']==i and contract['shards']==32 and contract['technical'] is False,'seal assignment')
    require(len(inv)==4800 and len(seal['records'])==800 and seal['saved_states']==204800 and seal['unique_updates']==200000,'seal counts')
    rows=[];seen=set();saved=0;arminfo=Counter();eps_counts=np.zeros((5,2),int)
    with zipfile.ZipFile(p) as z:
        expected={f'hashes-{i}.txt',f'seal-{i}.json','q3-work/RUN.json'}|{'q3-work/states/'+k for k in inv}
        require(set(z.namelist())==expected and len(z.namelist())==len(expected),f'original member roster {i}')
        require(z.read(f'hashes-{i}.txt')==hraw and z.read(f'seal-{i}.json')==sraw,'worker/collector companion byte mismatch')
        require(json.loads(z.read('q3-work/RUN.json'))==contract,'contract bytes differ semantically')
        for rec in seal['records']:
            f,v=rec['founder'],rec['visitor'];require((f,v) not in seen and 501001<=f<=501160 and 502001<=v<=502160,'cell identity')
            require(((f-501001)*160+(v-502001))%32==i,'wrong assigned shard');seen.add((f,v))
            initial=FOUNDERS[f];target=float(initial[:,1,:].mean());require(rec['target_I']==target,'target mismatch')
            recorded={(a['policy'],a['stage']):a for a in rec['arms']};require(len(recorded)==4,'arm count')
            g=[0,0];occ=[[0,0],[0,0]]
            for pi,pol in enumerate(('fixed','evolving')):
                prefix=None
                for bi,(stage,budget,start,end) in enumerate((('prefix',8.,0,35),('B8',8.,35,80),('B4p5',4.5,35,80))):
                    key=f'{f}_{v}_{pol}_{stage}.npz';task=dict(founder=f,visitor=v,policy=pol,stage=stage,budget=budget,start=start,end=end)
                    up,low,last=read_snapshot(z,key,inv,contract,initial,None if prefix is None else prefix[2],task,target)
                    saved+=len(up)
                    if stage=='prefix':prefix=(up,low,last);continue
                    up=prefix[0]+up[1:];low=prefix[1]+low[1:];alive=up[-1] is not None
                    ev=[event(up,target-e) for e in EPS];access=[bool(alive and up[-1]>=target-e-1e-12) for e in EPS]
                    arm=dict(policy=pol,stage=stage,alive=alive,genetic_first=[x[0] for x in ev],extinction_first=[x[1] for x in ev],first_loss=[x[2] for x in ev],final_access=access,max_I=up,min_A=low)
                    require(arm==recorded[pol,stage],f'raw/record mismatch {key}')
                    occ[pi][bi-1]=int(alive)
                    if stage=='B8':g[pi]=int(ev[0][0]);eps_counts[:,pi]+=[int(x[0]) for x in ev]
                    for k,val in [('alive',alive),('alive_accessible',access[0]),('genetic_first',ev[0][0]),('extinction_first',ev[0][1])]:arminfo[(pol+'_'+stage,k)]+=int(val)
            rows.append((f,v,g,occ))
    require(saved==204800,'saved census count');return dict(shard=i,raw_snapshots=4800,saved_states=saved,original_members=4803,outer_sha256=item['sha256'],all_read_members_crc_pass=True,sha256_all_snapshots_match=True,records=rows,eps=eps_counts.tolist(),arms=[(list(k),v) for k,v in arminfo.items()],seconds=time.monotonic()-started)

def main():
    require(len(artifacts)==33 and sum(x['bytes'] for x in artifacts)==1603755584,'original artifact roster')
    require(len(HASH_PINS)==32 and all(len(x)==64 for x in HASH_PINS),'malformed historical pins')
    summary,seals,pins=load_summary()
    # Original summary seals are sorted by filename, not numerical order.
    require(summary['shard_seals']==[json.loads(seals[i][1])['seal_sha256'] for i in sorted(range(32),key=lambda x:f'seal-{x}.json')],'summary seal list')
    print('Verified original summary and all 64 release companion files; all 97 release names/digests identified.',flush=True)
    (OUT/'Q4_original_release_identity_map.json').write_text(json.dumps(pins,sort_keys=True,indent=2)+'\n')
    g=np.zeros((160,160,2),np.int64);occ=np.zeros((160,160,2,2),np.int64);seen=set();arms=Counter();eps=np.zeros((5,2),int);shards=[]
    with ProcessPoolExecutor(max_workers=5) as ex:
        futures=[ex.submit(worker,i) for i in range(32)]
        for fut in as_completed(futures):
            a=fut.result()
            for f,v,gi,oi in a.pop('records'):
                require((f,v) not in seen,'duplicate crossing');seen.add((f,v));g[f-501001,v-502001]=gi;occ[f-501001,v-502001]=oi
            eps+=a.pop('eps');arms.update({tuple(k):v for k,v in a.pop('arms')});shards.append(a)
            print(f"Verified {len(shards)}/32: shard {a['shard']}, {len(seen)} crossings",flush=True)
    require(len(seen)==25600 and len(shards)==32,'crossing roster')
    require(np.array_equal(g,summary['genetic_loss_inputs']) and np.array_equal(occ,summary['occupancy_inputs']),'full endpoint input arrays differ')
    armout={a:{k:v for (arm,k),v in arms.items() if arm==a} for a in summary['arms']};require(armout==summary['arms'],'arm totals mismatch')
    epout=[dict(epsilon=float(e),fixed=int(eps[i,0]),evolving=int(eps[i,1])) for i,e in enumerate(EPS)];require(epout==summary['epsilon_descriptive'],'epsilon inputs mismatch')
    d=np.stack((g[:,:,1]-g[:,:,0],occ[:,:,1,1]-occ[:,:,1,0]-occ[:,:,0,1]+occ[:,:,0,0]),axis=-1).astype(float)
    means=d.mean(axis=(0,1));r=d.mean(axis=1)-means;c=d.mean(axis=0)-means;res=d-means-r[:,None,:]-c[None,:,:];var=(r*r).sum(axis=0)/160**2+(c*c).sum(axis=0)/160**2+(res*res).sum(axis=(0,1))/(160*160)**2;critical=student_t.ppf(.9875,159)
    primary=[]
    for name,m,v in zip(('genetic_loss','survival_interaction'),means,var):
        lo,hi=float(m-critical*np.sqrt(v)),float(m+critical*np.sqrt(v));primary.append(dict(name=name,estimate=float(m),variance=float(v),interval=[lo,hi],classification='positive' if lo>0 else 'negative' if hi<0 else 'unresolved',exceeds_positive_margin=bool(lo>.1),within_equivalence_band=bool(lo>=-.1 and hi<=.1)))
    for x,y in zip(primary,summary['primary']['endpoints']):
        for k in x:
            if isinstance(x[k],(list,float)):require(np.allclose(x[k],y[k],atol=1e-12,rtol=1e-10),'primary '+k)
            else:require(x[k]==y[k],'primary '+k)
    output=dict(schema='chapter2_confirm160_actions_original_readback_20261202_v1',status='PASS_ORIGINAL_ACTIONS_BYTES_AND_ALL_RAW_ENDPOINTS',source_run=SOURCE_RUN,source_commit=SOURCE_COMMIT,artifacts=artifacts,original_actions_bytes=sum(x['bytes'] for x in artifacts),original_actions_zips=33,original_release_identity_entries=97,release_companion_files_exact=65,release_raw_outer_zip_bytes_freshly_downloaded=0,original_raw_state_payloads_exact=153600,crossings=25600,saved_states=sum(a['saved_states'] for a in shards),unique_updates=6400000,all_original_zip_read_members_crc_pass=True,all_saved_raw_npz_hashes_match_sealed_original=True,all_founder_and_fork_allele_arrays_and_counts_match=True,all_annual_high_I_and_low_A_support_traces_match=True,all_registered_input_arrays_match=True,arms=armout,epsilon_descriptive=epout,primary=primary,joint_positive=all(x['classification']=='positive' for x in primary),shards=sorted(shards,key=lambda x:x['shard']),limits=['Fresh byte and endpoint readback of original Actions ZIPs; the separate 32 ZIP_STORED release containers were not downloaded and no identical outer bytes claimed.','The original 2026-10-19 independent audit verified full source and inheritance contracts; this fresh readback authenticates all stored NPZ bytes, reads allele/count/meta fields and recomputes the endpoints. It is not another full origin/pedigree audit or native model replay.','No new independent biological samples, no public deposit, no anonymous reviewer access.'],new_biological_updates=0,external_deposit=False,submission_ready=False)
    (OUT/'Q4_confirm160_original_verification_20261202.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n');print(json.dumps({k:output[k] for k in ['status','original_actions_zips','original_actions_bytes','original_raw_state_payloads_exact','crossings','saved_states','primary','arms']},indent=2),flush=True)
if __name__=='__main__':main()
