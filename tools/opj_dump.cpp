// Prints the worksheets of an Origin 7 project (.opj). Build: g++ -O1 -fpermissive -w opj_dump.cpp -lorigin2 (Ubuntu package liborigin2-dev)
#include <liborigin2/OriginFile.h>
#include <iostream>
#include <cstdio>
using namespace std;
int main(int c,char**v){ios::sync_with_stdio(true);OriginFile o(v[1]); if(!o.parse()){cerr<<"fail\n";}
 for(size_t s=0;s<o.spreadCount();s++){auto&S=o.spread(s);
  for(auto&C:S.columns){ string L; for(char ch:S.label)L+=(ch<32?'|':ch); cout<<"#\t"<<S.name<<"\t"<<L<<"\t"<<C.name<<"\t"<<C.type<<"\t"; for(char ch:C.comment)cout<<(ch=='\n'||ch=='\r'||ch=='\t'?'|':ch); cout<<"\t"<<C.data.size()<<"\n";
   for(auto&d:C.data){ if(const double*p=boost::get<double>(&d)) printf("%.7g ",*p); else cout<<"nan "; } cout<<"\n"; } } }
