/* EA-XA v1 ADPCM as MUSIC.DAT stores it: 28 samples in 15 bytes, one channel at a time. clang -O3 -shared -o work/eaxa.dylib eaxa.c */
#include <stdint.h>
#include <string.h>
static const int A[4]={0,240,460,392},B[4]={0,0,-208,-220};
static inline int clip(int v){return v>32767?32767:v<-32768?-32768:v;}
void decode(const uint8_t*d,int groups,int16_t*o,int*h){int c=h[0],p=h[1];
 for(int g=0;g<groups;g++,d+=15){int f=d[0]>>4,s=d[0]&15,a=f<4?A[f]:0,b=f<4?B[f]:0;
  for(int i=0;i<28;i++){int n=d[1+i/2];n=i&1?n&15:n>>4;if(n>7)n-=16;int v=clip((n*(1<<(20-s))+a*c+b*p+128)>>8);p=c;c=v;*o++=v;}}
 h[0]=c;h[1]=p;}
/* first0: the first group of each call uses filter 0, so a block never leans on the one before it */
void encode(const int16_t*x,int groups,uint8_t*d,int*h,int first0){
 for(int g=0;g<groups;g++,d+=15,x+=28){int64_t best=INT64_MAX;uint8_t bb[15];int bc=0,bp=0;
  for(int f=0;f<(first0&&!g?1:4);f++)for(int s=0;s<13;s++){int c=h[0],p=h[1],st=1<<(20-s);int64_t e=0;uint8_t t[15]={0};t[0]=f<<4|s;int i;
   for(i=0;i<28;i++){int r=x[i]*256-(A[f]*c+B[f]*p),q=(r+(r>=0?st/2:-st/2))/st;q=q>7?7:q<-8?-8:q;
    int v=clip((q*st+A[f]*c+B[f]*p+128)>>8);int64_t k=v-x[i];e+=k*k;if(e>=best)break;t[1+i/2]|=(q&15)<<(i&1?0:4);p=c;c=v;}
   if(i==28){best=e;memcpy(bb,t,15);bc=c;bp=p;}}
  memcpy(d,bb,15);h[0]=bc;h[1]=bp;}}
