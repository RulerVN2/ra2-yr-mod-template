from pathlib import Path
import sys,numpy as np,os
from scipy.spatial import cKDTree
os.chdir(Path(__file__).resolve().parent)
for q in [Path('../tools'),Path('../ra2-yr-mod-template-main/tools'),Path('tools')]:
 if (q/'pack_mod.py').exists():sys.path.insert(0,str(q.resolve()));break
from pack_mod import build_mix,read_mix,LMD
from make_hud_xoviet import ghi_shp,doc_shp
def tree(pal):
 return cKDTree(np.frombuffer(pal,'u1').reshape(256,3)[1:].astype(float)*255/63)
def save(data,path):
 path.parent.mkdir(exist_ok=True,parents=True)
 b=build_mix(data);back=read_mix(b);back.pop(LMD,None);assert back==data
 path.write_bytes(b)
def encode(p):
 raw={}
 for f in sorted(Path('art',p).glob('*.rgb')):
  name,k,w,h=f.stem.split('_')
  a=np.fromfile(f,'u1').reshape(int(h),int(w),3)
  raw.setdefault(name,[]).append(a)
 pixels=np.vstack([a.reshape(-1,3) for frames in raw.values() for a in frames])
 u,c=np.unique(np.rint(pixels* (63/255)).astype('u1'),axis=0,return_counts=True)
 ids=[int(c.argmax())];dist=np.ones(len(u))*1e9
 for i in range(254):
  dist=np.minimum(dist,((u.astype(float)-u[ids[-1]])**2).sum(1))
  ids.append(int(np.argmax(dist*c**.42)))
 palfile=Path('skins',p,'sidebar.pal');pal=palfile.read_bytes() if palfile.exists() else bytes(3)+u[ids].tobytes();lut=tree(pal);d={'sidebar.pal':pal}
 out=Path('skins',p);out.mkdir(exist_ok=True,parents=True)
 for nm,frames in raw.items():
  arr=(1+lut.query(np.array(frames))[1]).astype('u1')
  if nm=='radar':arr[:,:,13:155]=0
  b=ghi_shp(arr);assert np.array_equal(doc_shp(b)[2],arr)
  d[nm+'.shp']=b
 for n,v in d.items():(out/n).write_bytes(v)
 print(p,len(d)-1,sum(map(len,raw.values())))
 save(d,Path('parts',p+'_parts.mix'))
def merge(d,p):
 skin={f.name:f.read_bytes() for f in Path('skins',p).glob('*.*')}
 lut=tree(d['sidebar.pal'])
 table=(1+lut.query(np.frombuffer(skin.pop('sidebar.pal'),'u1').reshape(256,3)* (255/63))[1]).astype('u1');table[0]=0
 out=d.copy()
 for name,b in skin.items():
  if name not in d:print('Absent:',name);continue
  w,h,base=doc_shp(d[name]);W,H,custom=doc_shp(b)
  if (w,h)!=(W,H):print('Keep size:',name);continue
  for i,fr in enumerate(base):
   if i>=len(custom) and name!='radar.shp':continue
   k=table[custom[i%len(custom)]]
   fr[k!=0]=k[k!=0]
  out[name]=ghi_shp(base)
 for i in range(12):
  name=f'button{i:02d}.shp'
  if name not in d or 'bttnbkgd.shp' not in d:continue
  w,h,fs=doc_shp(d[name]);bg=doc_shp(d['bttnbkgd.shp'])[2][0];new=doc_shp(out['bttnbkgd.shp'])[2][0]
  if bg.shape!=(h,w):continue
  for f in fs:
   mask=f==bg;f[mask]=new[mask]
  out[name]=ghi_shp(fs)
 return out
if __name__=='__main__':
 if len(sys.argv)==1:
  for p in ['en','fr']:encode(p)
 else:
  root=Path(sys.argv[1]);base={x.name.lower():x.read_bytes() for x in root.iterdir() if x.is_file() and x.name.lower()!=LMD}
  assert {'sidebar.pal','side1.shp','radar.shp','repair.shp','side2.shp'}<=set(base),'Expected extracted sidec01.mix files'
  for p,num in [('en','04'),('fr','05')]:
   data=merge(base,p)
   for target in [Path('built',p,'sidec01.mix'),Path('built','auto','sidec'+num+'.mix')]:save(data,target)
