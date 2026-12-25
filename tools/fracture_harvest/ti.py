import sys,struct,zlib,os
# stream-inflate entry k straight from the local headers
F='/root/raw/z18666995/se.zip';import requests,zipfile,io
exec(open('/root/nffa.py').read().split("def sh(k)")[0])
z=zipfile.ZipFile(RF('https://zenodo.org/api/records/18666995/files/Large_Scale_Secondary_Electron_Images.zip/content'))
for i in z.infolist()[1:]:
    if sys.argv[1] in i.filename:
        f=open(F,'rb');f.seek(i.header_offset);h=f.read(30);a,b=struct.unpack('<HH',h[26:30]);f.seek(a+b,1)
        d=zlib.decompressobj(-15) if i.compress_type==8 else None;o=open(f'/root/raw/z18666995/{os.path.basename(i.filename)}','wb');left=i.compress_size
        while left>0:
            c=f.read(min(left,1<<24));left-=len(c);o.write(d.decompress(c) if d else c)
        print(i.filename,i.header_offset,i.compress_size,o.tell(),i.file_size)
