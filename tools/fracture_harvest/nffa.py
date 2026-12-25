import fsspec,pyarrow.parquet as pq,random,os,io,collections
from concurrent.futures import ThreadPoolExecutor
import requests
class RF(io.RawIOBase):
    def __init__(s,u): s.s=requests.Session();s.u=u;s.p=0;s.n=int(s.s.head(u,allow_redirects=True).headers['content-length'])
    def seekable(s):return True
    def readable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0): s.p=o if w==0 else s.p+o if w==1 else s.n+o;return s.p
    def read(s,k=-1):
        if k<0:k=s.n-s.p
        if k==0:return b''
        r=s.s.get(s.u,headers={'Range':f'bytes={s.p}-{min(s.n,s.p+k)-1}'});assert r.status_code==206;s.p+=len(r.content);return r.content
    def readinto(s,b): d=s.read(len(b));b[:len(d)]=d;return len(d)
os.makedirs('/root/raw/nffa',exist_ok=True)
def sh(k):
    f=RF(f'https://huggingface.co/datasets/l11p/nffa-europe-sem-dataset/resolve/main/data/train-{k:05d}-of-00010.parquet');q=pq.ParquetFile(f)
    n=q.num_row_groups;r=random.Random(k);out=[]
    if k==0: print(q.schema_arrow,n,q.metadata.row_group(0).total_byte_size/1e6,flush=True)
    for g in r.sample(range(n),min(n,3)):
        t=q.read_row_group(g).to_pylist()
        for i,x in enumerate(r.sample(t,min(len(t),45))):
            im=x.get('image');lab=x.get('label');
            open(f'/root/raw/nffa/{k}_{g}_{i}__{lab}.jpg','wb').write(im['bytes']);out.append(lab)
    return out
with ThreadPoolExecutor(5) as ex: print(collections.Counter(l for o in ex.map(sh,range(10)) for l in o))
