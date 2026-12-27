/* A small PlayStation 2 main processor, for running parts of the game on a saved moment: to count work and to compare old and new code.
   Not a PS2: one instruction at a time, no interrupts, no second processor, no graphics chip. What it can't do, it reports.
   clang -O2 -shared -fPIC -o runcode.dylib runcode.c      used through runcode.py */
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#include <fenv.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int16_t s16; typedef int32_t s32; typedef int64_t s64;
typedef union { u64 d[2]; u32 w[4]; u16 h[8]; u8 b[16]; float f[4]; } Q;
u8 *ram, spr[16384], hw[65536], vu0[4096]; Q R[32], HI, LO, VF[32]; u32 VI[32]; float VACC[4]; u32 F[32], FA; u32 SA, PC; int CC;
float VQ, VI_;                         /* Q and I of the vector unit */
u64 count; char why[200]; u32 where;
/* cost */
u32 ic[2][128], dc[2][64]; u8 il[128], dl[64]; u64 imiss, dmiss, slow;
#define MAXF (1<<21)
u64 self_[MAXF], calls[MAXF], incl[MAXF], selfmiss[MAXF], selfslow[MAXF]; u32 onstack[MAXF];
static struct { u32 fn, ret; u64 at, sp; } st[4096]; int sd; u32 cur;
u32 stubs[256]; int nst; u32 trace_lo, trace_hi; u64 traced; u32 tr_from[1<<16]; int ntr;
u32 rwatch_lo, rwatch_hi, rlog[1<<16][3]; int nr; u32 watch_lo, watch_hi, wlog[1<<16][3]; int nw;
static inline void im(u32 a){ u32 t=(a&0x1ffffff)>>6, s=t&127; if(ic[il[s]][s]==t+1) return; if(ic[!il[s]][s]==t+1){ il[s]=!il[s]; return; } il[s]=!il[s]; ic[il[s]][s]=t+1; imiss++; selfmiss[cur>>2]++; }
static inline void dm(u32 a){ if((a>>28)==7) return; u32 t=(a&0x1ffffff)>>6, s=t&63; if(dc[dl[s]][s]==t+1) return; if(dc[!dl[s]][s]==t+1){ dl[s]=!dl[s]; return; } dl[s]=!dl[s]; dc[dl[s]][s]=t+1; dmiss++; selfmiss[cur>>2]++; }
static u8 dummy[16];
static inline u8 *P(u32 a, int wr, int n){
  if((a>>28)==7) return spr+(a&0x3fff);
  u32 q=a&0x1fffffff; if(q<0x2000000){ dm(a); if(wr && q+n>watch_lo && q<watch_hi && nw<65536){ wlog[nw][0]=PC; wlog[nw][1]=q; wlog[nw++][2]=n; } if(!wr && q+n>rwatch_lo && q<rwatch_hi && nr<65536){ rlog[nr][0]=PC; rlog[nr][1]=q; rlog[nr++][2]=cur; } return ram+q; }
  if(q>=0x10000000&&q<0x10010000){ if(wr){ memset(dummy,0,16); return dummy; } return hw+(q&0xffff); }
  if(q>=0x11000000&&q<0x11001000) return vu0+(q&0xfff);
  memset(dummy,0,16); if(!why[0]&&q<0x12000000){ snprintf(why,200,"address %08x at %08x",a,PC); } return dummy; }
#define RD(T,a) ({ T v; memcpy(&v,P(a,0,sizeof(T)),sizeof(T)); v; })
#define WR(T,a,x) do{ T v_=(x); memcpy(P(a,1,sizeof(T)),&v_,sizeof(T)); }while(0)
static inline float fl(u32 x){ if(!(x&0x7f800000)) x&=0x80000000; else if((x&0x7f800000)==0x7f800000) x=(x&0x80000000)|0x7f7fffff; float f; memcpy(&f,&x,4); return f; }
static inline u32 uf(float f){ u32 x; memcpy(&x,&f,4); if(!(x&0x7f800000)) x&=0x80000000; else if((x&0x7f800000)==0x7f800000) x=(x&0x80000000)|0x7f7fffff; return x; }
#define SX(x) ((u64)(s64)(s32)(x))
#define SLOW(n) do{ slow+=(n); selfslow[cur>>2]+=(n); }while(0)
static int vu(u32 w){            /* vector unit, macro mode. 0 = not known */
  int de=w>>21&15, ft=w>>16&31, fs=w>>11&31, fd=w>>6&31, fn=w&63; float r[4], a[4], b[4]; 
  for(int i=0;i<4;i++){ a[i]=fl(VF[fs].w[i]); b[i]=fl(VF[ft].w[i]); }
#define PUT(reg) for(int i=0;i<4;i++) if(de>>(3-i)&1 && (reg)) VF[reg].w[i]=uf(r[i])
#define PUTA for(int i=0;i<4;i++) if(de>>(3-i)&1) VACC[i]=r[i]
  if(fn<0x3c){ float bc=fl(VF[ft].w[fn&3]);
    if(fn<0x1c){ int k=fn>>2; for(int i=0;i<4;i++) switch(k){ case 0:r[i]=a[i]+bc;break; case 1:r[i]=a[i]-bc;break; case 2:r[i]=VACC[i]+a[i]*bc;break; case 3:r[i]=VACC[i]-a[i]*bc;break; case 4:r[i]=fmaxf(a[i],bc);break; case 5:r[i]=fminf(a[i],bc);break; case 6:r[i]=a[i]*bc;break; } PUT(fd); return 1; }
    switch(fn){
      case 0x1c: for(int i=0;i<4;i++) r[i]=a[i]*VQ; break; case 0x1d: for(int i=0;i<4;i++) r[i]=fmaxf(a[i],VI_); break; case 0x1e: for(int i=0;i<4;i++) r[i]=a[i]*VI_; break; case 0x1f: for(int i=0;i<4;i++) r[i]=fminf(a[i],VI_); break;
      case 0x20: for(int i=0;i<4;i++) r[i]=a[i]+VQ; break; case 0x21: for(int i=0;i<4;i++) r[i]=VACC[i]+a[i]*VQ; break; case 0x22: for(int i=0;i<4;i++) r[i]=a[i]+VI_; break; case 0x23: for(int i=0;i<4;i++) r[i]=VACC[i]+a[i]*VI_; break;
      case 0x24: for(int i=0;i<4;i++) r[i]=a[i]-VQ; break; case 0x25: for(int i=0;i<4;i++) r[i]=VACC[i]-a[i]*VQ; break; case 0x26: for(int i=0;i<4;i++) r[i]=a[i]-VI_; break;
      case 0x28: for(int i=0;i<4;i++) r[i]=a[i]+b[i]; break; case 0x29: for(int i=0;i<4;i++) r[i]=VACC[i]+a[i]*b[i]; break; case 0x2a: for(int i=0;i<4;i++) r[i]=a[i]*b[i]; break; case 0x2b: for(int i=0;i<4;i++) r[i]=fmaxf(a[i],b[i]); break;
      case 0x2c: for(int i=0;i<4;i++) r[i]=a[i]-b[i]; break; case 0x2d: for(int i=0;i<4;i++) r[i]=VACC[i]-a[i]*b[i]; break; case 0x2f: for(int i=0;i<4;i++) r[i]=fminf(a[i],b[i]); break;
      case 0x2e: r[0]=VACC[0]-a[1]*b[2]; r[1]=VACC[1]-a[2]*b[0]; r[2]=VACC[2]-a[0]*b[1]; r[3]=0; de=14; break;
      case 0x30: if(fd) VI[fd]=(VI[fs]+VI[ft])&0xffff; return 1; case 0x31: if(fd) VI[fd]=(VI[fs]-VI[ft])&0xffff; return 1; case 0x32: if(ft) VI[ft]=(VI[fs]+((s32)(fd<<27)>>27))&0xffff; return 1; case 0x34: if(fd) VI[fd]=VI[fs]&VI[ft]; return 1; case 0x35: if(fd) VI[fd]=VI[fs]|VI[ft]; return 1;
      default: return 0; } PUT(fd); return 1; }
  int k=(w&3)|(w>>4&0x7c); float bc=fl(VF[ft].w[w&3]); float q[4]={0,0,0,0};
  switch(k){
    case 0 ... 3: for(int i=0;i<4;i++) r[i]=a[i]+bc; PUTA; return 1; case 4 ... 7: for(int i=0;i<4;i++) r[i]=a[i]-bc; PUTA; return 1;
    case 8 ... 11: for(int i=0;i<4;i++) r[i]=VACC[i]+a[i]*bc; PUTA; return 1; case 12 ... 15: for(int i=0;i<4;i++) r[i]=VACC[i]-a[i]*bc; PUTA; return 1; case 24 ... 27: for(int i=0;i<4;i++) r[i]=a[i]*bc; PUTA; return 1;
    case 16: case 17: case 18: case 19: { float s[4]={1,16,4096,32768}; if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) VF[ft].w[i]=uf((float)(s32)VF[fs].w[i]/s[k-16]); return 1; }
    case 20: case 21: case 22: case 23: { float s[4]={1,16,4096,32768}; if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) VF[ft].w[i]=(u32)(s32)fmaxf(fminf(a[i]*s[k-20],2147483520.f),-2147483648.f); return 1; }
    case 28: for(int i=0;i<4;i++) r[i]=a[i]*VQ; PUTA; return 1; case 29: for(int i=0;i<4;i++) r[i]=fabsf(a[i]); PUT(ft); return 1; case 30: for(int i=0;i<4;i++) r[i]=a[i]*VI_; PUTA; return 1; case 31: return 1; /* clip */
    case 32: for(int i=0;i<4;i++) r[i]=a[i]+VQ; PUTA; return 1; case 33: for(int i=0;i<4;i++) r[i]=VACC[i]+a[i]*VQ; PUTA; return 1;
    case 40: for(int i=0;i<4;i++) r[i]=a[i]+b[i]; PUTA; return 1; case 41: for(int i=0;i<4;i++) r[i]=VACC[i]+a[i]*b[i]; PUTA; return 1; case 42: for(int i=0;i<4;i++) r[i]=a[i]*b[i]; PUTA; return 1; case 44: for(int i=0;i<4;i++) r[i]=a[i]-b[i]; PUTA; return 1; case 45: for(int i=0;i<4;i++) r[i]=VACC[i]-a[i]*b[i]; PUTA; return 1;
    case 46: r[0]=a[1]*b[2]; r[1]=a[2]*b[0]; r[2]=a[0]*b[1]; de=14; PUTA; return 1; case 47: return 1;
    case 48: if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) VF[ft].w[i]=VF[fs].w[i]; return 1; case 49: { Q t=VF[fs]; if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) VF[ft].w[i]=t.w[(i+1)&3]; return 1; }
    case 56: { float d=fl(VF[ft].w[w>>23&3]), n=fl(VF[fs].w[w>>21&3]); VQ=d==0?(signbit(n)!=signbit(d)?-3.4028234e38f:3.4028234e38f):n/d; SLOW(6); return 1; } case 57: VQ=sqrtf(fabsf(fl(VF[ft].w[w>>23&3]))); SLOW(6); return 1;
    case 58: { float d=sqrtf(fabsf(fl(VF[ft].w[w>>23&3]))), n=fl(VF[fs].w[w>>21&3]); VQ=d==0?3.4028234e38f:n/d; SLOW(12); return 1; } case 59: return 1;
    case 60: VI[ft]=VF[fs].w[w>>21&3]&0xffff; return 1; case 61: if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) VF[ft].w[i]=(u32)(s32)(s16)VI[fs]; return 1;
    case 52: { u32 a_=(VI[fs]&255)*16; if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) memcpy(&VF[ft].w[i],vu0+a_+4*i,4); if(fs) VI[fs]=(VI[fs]+1)&0xffff; return 1; } case 53: { u32 a_=(VI[ft]&255)*16; for(int i=0;i<4;i++) if(de>>(3-i)&1) memcpy(vu0+a_+4*i,&VF[fs].w[i],4); if(ft) VI[ft]=(VI[ft]+1)&0xffff; return 1; }
  } return 0; }
u8 micro[4096];
static int program(u32 pc){      /* a small program inside the vector unit. Results of divisions are there at once, flags are not kept. */
  int last=0; for(int n=0;n<4000;n++){ u32 l,u; memcpy(&l,micro+(pc&0xff8),4); memcpy(&u,micro+(pc&0xff8)+4,4); pc+=8; Q old[32]; memcpy(old,VF,sizeof old); slow++; selfslow[cur>>2]++;
    if((u&0x7ff)!=0x2ff&&!vu(u)) return 0;
    if(u>>31) memcpy(&VI_,&l,4); else { Q now[32]; memcpy(now,VF,sizeof now); memcpy(VF,old,sizeof old); int k=l>>25,ft=l>>16&31,fs=l>>11&31,de=l>>21&15; s32 i11=(s32)(l<<21)>>21; u32 i15=(l&0x7ff)|(l>>10&0x7800);
      if(k==0x40){ if((l&0x7ff)!=0x33c||1) if(!vu(l&0x1ffffff)) return 0; } else if(k==0){ u32 a=((VI[fs]+i11)&255)*16; if(ft) for(int i=0;i<4;i++) if(de>>(3-i)&1) memcpy(&VF[ft].w[i],vu0+a+4*i,4); } else if(k==1){ u32 a=((VI[ft]+i11)&255)*16; for(int i=0;i<4;i++) if(de>>(3-i)&1) memcpy(vu0+a+4*i,&VF[fs].w[i],4); } else if(k==8){ if(ft) VI[ft]=(VI[fs]+i15)&0xffff; } else if(k==9){ if(ft) VI[ft]=(VI[fs]-i15)&0xffff; } else return 0;
      for(int r=1;r<32;r++) for(int i=0;i<4;i++) if(VF[r].w[i]==old[r].w[i]) VF[r].w[i]=now[r].w[i]; }
    VF[0].d[0]=0; VF[0].w[2]=0; VF[0].f[3]=1; VI[0]=0; if(last) return 1; if(u>>30&1) last=1; } return 0; }
static int mmi(u32 w){ int s=w>>21&31, t=w>>16&31, d=w>>11&31, a=w>>6&31, fn=w&63; Q A=R[s], B=R[t], D={{0,0}};
#define DONE do{ if(d) R[d]=D; return 1; }while(0)
#define L4(x) do{ for(int i=0;i<4;i++) D.w[i]=(x); DONE; }while(0)
#define L8(x) do{ for(int i=0;i<8;i++) D.h[i]=(x); DONE; }while(0)
#define L16(x) do{ for(int i=0;i<16;i++) D.b[i]=(x); DONE; }while(0)
  switch(fn){
    case 0: { s64 r=(s64)(s32)A.w[0]*(s32)B.w[0]+(s64)((u64)LO.w[0]|(u64)HI.w[0]<<32); LO.d[0]=SX(r); HI.d[0]=SX(r>>32); if(d) R[d].d[0]=LO.d[0]; return 1; }
    case 4: { u32 x=A.w[0]; for(int i=0;i<2;i++){ s32 v=A.w[i]; u32 y=v<0?~v:v; if(d) R[d].w[i]=(y?__builtin_clz(y):32)-1; } return 1; }
    case 16: if(d) R[d].d[0]=HI.d[1]; return 1; case 17: HI.d[1]=A.d[0]; return 1; case 18: if(d) R[d].d[0]=LO.d[1]; return 1; case 19: LO.d[1]=A.d[0]; return 1;
    case 24: { s64 r=(s64)(s32)A.w[0]*(s32)B.w[0]; LO.d[1]=SX(r); HI.d[1]=SX(r>>32); if(d) R[d].d[0]=LO.d[1]; SLOW(1); return 1; } case 25: { u64 r=(u64)A.w[0]*B.w[0]; LO.d[1]=SX(r); HI.d[1]=SX(r>>32); if(d) R[d].d[0]=LO.d[1]; return 1; }
    case 26: if(B.w[0]){ LO.d[1]=SX((s32)A.w[0]/(s32)B.w[0]); HI.d[1]=SX((s32)A.w[0]%(s32)B.w[0]); } SLOW(36); return 1; case 27: if(B.w[0]){ LO.d[1]=SX(A.w[0]/B.w[0]); HI.d[1]=SX(A.w[0]%B.w[0]); } SLOW(36); return 1;
    case 0x34: L8(B.h[i]<<(a&15)); case 0x36: L8(B.h[i]>>(a&15)); case 0x37: L8((s16)B.h[i]>>(a&15)); case 0x3c: L4(B.w[i]<<a); case 0x3e: L4(B.w[i]>>a); case 0x3f: L4((s32)B.w[i]>>a);
    case 8: switch(a){ case 0:L4(A.w[i]+B.w[i]); case 1:L4(A.w[i]-B.w[i]); case 2:L4((s32)A.w[i]>(s32)B.w[i]?~0u:0); case 3:L4((s32)A.w[i]>(s32)B.w[i]?A.w[i]:B.w[i]); case 4:L8(A.h[i]+B.h[i]); case 5:L8(A.h[i]-B.h[i]); case 6:L8((s16)A.h[i]>(s16)B.h[i]?0xffff:0); case 7:L8((s16)A.h[i]>(s16)B.h[i]?A.h[i]:B.h[i]); case 8:L16(A.b[i]+B.b[i]); case 9:L16(A.b[i]-B.b[i]);
      case 0x12: D.w[0]=B.w[0];D.w[1]=A.w[0];D.w[2]=B.w[1];D.w[3]=A.w[1];DONE; case 0x13: D.w[0]=B.w[0];D.w[1]=B.w[2];D.w[2]=A.w[0];D.w[3]=A.w[2];DONE; case 0x16: for(int i=0;i<4;i++){D.h[2*i]=B.h[i];D.h[2*i+1]=A.h[i];} DONE; case 0x17: for(int i=0;i<4;i++){D.h[i]=B.h[2*i];D.h[i+4]=A.h[2*i];} DONE; case 0x1a: for(int i=0;i<8;i++){D.b[2*i]=B.b[i];D.b[2*i+1]=A.b[i];} DONE; case 0x1b: for(int i=0;i<8;i++){D.b[i]=B.b[2*i];D.b[i+8]=A.b[2*i];} DONE;
      case 0x14: for(int i=0;i<8;i++){ s32 v=(s16)A.h[i]+(s16)B.h[i]; D.h[i]=v>32767?32767:v<-32768?-32768:v; } DONE; case 0x15: for(int i=0;i<8;i++){ s32 v=(s16)A.h[i]-(s16)B.h[i]; D.h[i]=v>32767?32767:v<-32768?-32768:v; } DONE; } return 0;
    case 0x28: switch(a){ case 1:L4((s32)B.w[i]<0?-B.w[i]:B.w[i]); case 2:L4(A.w[i]==B.w[i]?~0u:0); case 3:L4((s32)A.w[i]<(s32)B.w[i]?A.w[i]:B.w[i]); case 5:L8((s16)B.h[i]<0?-B.h[i]:B.h[i]); case 6:L8(A.h[i]==B.h[i]?0xffff:0); case 7:L8((s16)A.h[i]<(s16)B.h[i]?A.h[i]:B.h[i]); case 10:L16(A.b[i]==B.b[i]?255:0); case 0x12: D.w[0]=B.w[2];D.w[1]=A.w[2];D.w[2]=B.w[3];D.w[3]=A.w[3];DONE; case 0x16: for(int i=0;i<4;i++){D.h[2*i]=B.h[i+4];D.h[2*i+1]=A.h[i+4];} DONE; case 0x1a: for(int i=0;i<8;i++){D.b[2*i]=B.b[i+8];D.b[2*i+1]=A.b[i+8];} DONE;
      case 0x10: for(int i=0;i<4;i++){ u64 v=(u64)A.w[i]+B.w[i]; D.w[i]=v>0xffffffff?0xffffffff:v; } DONE; case 0x1b: { Q z[2]={B,A}; for(int i=0;i<16;i++) D.b[i]=((u8*)z)[i+SA]; DONE; } } return 0;
    case 9: switch(a){ case 0: for(int i=0;i<2;i++){ s64 r=(s64)(s32)A.w[2*i]*(s32)B.w[2*i]+(s64)((u64)LO.w[2*i]|(u64)HI.w[2*i]<<32); D.d[i]=r; LO.d[i]=SX(r); HI.d[i]=SX(r>>32);} DONE; case 8: D=HI; DONE; case 9: D=LO; DONE; case 12: for(int i=0;i<2;i++){ s64 r=(s64)(s32)A.w[2*i]*(s32)B.w[2*i]; D.d[i]=r; LO.d[i]=SX(r); HI.d[i]=SX(r>>32);} DONE; case 14: D.d[0]=B.d[0];D.d[1]=A.d[0];DONE; case 0x12: D.d[0]=A.d[0]&B.d[0];D.d[1]=A.d[1]&B.d[1];DONE; case 0x13: D.d[0]=A.d[0]^B.d[0];D.d[1]=A.d[1]^B.d[1];DONE;
      case 0x1c: { s32 p[8]; for(int i=0;i<8;i++) p[i]=(s32)(s16)A.h[i]*(s16)B.h[i]; LO.w[0]=p[0];LO.w[1]=p[1];HI.w[0]=p[2];HI.w[1]=p[3];LO.w[2]=p[4];LO.w[3]=p[5];HI.w[2]=p[6];HI.w[3]=p[7]; D.w[0]=p[0];D.w[1]=p[2];D.w[2]=p[4];D.w[3]=p[6]; DONE; }
      case 0x1a: for(int i=0;i<4;i++){D.h[i]=B.h[i^0?i:0];} for(int i=0;i<2;i++){D.h[4*i]=B.h[4*i+2];D.h[4*i+1]=B.h[4*i+1];D.h[4*i+2]=B.h[4*i];D.h[4*i+3]=B.h[4*i+3];} DONE; case 0x1b: for(int i=0;i<2;i++) for(int j=0;j<4;j++) D.h[4*i+j]=B.h[4*i+3-j]; DONE; case 0x1e: D.w[0]=B.w[2];D.w[1]=B.w[1];D.w[2]=B.w[0];D.w[3]=B.w[3];DONE; case 0x1f: D.w[0]=B.w[1];D.w[1]=B.w[2];D.w[2]=B.w[0];D.w[3]=B.w[3];DONE; case 2: L4(B.w[i]<<(A.w[i]&31)); case 3: L4(B.w[i]>>(A.w[i]&31)); } return 0;
    case 0x29: switch(a){ case 14: D.d[0]=A.d[1];D.d[1]=B.d[1];DONE; case 0x12: D.d[0]=A.d[0]|B.d[0];D.d[1]=A.d[1]|B.d[1];DONE; case 0x13: D.d[0]=~(A.d[0]|B.d[0]);D.d[1]=~(A.d[1]|B.d[1]);DONE; case 0x1b: for(int i=0;i<8;i++) D.h[i]=B.h[i&4]; DONE; case 0x1a: for(int i=0;i<2;i++){D.h[4*i]=B.h[4*i];D.h[4*i+1]=B.h[4*i+2];D.h[4*i+2]=B.h[4*i+1];D.h[4*i+3]=B.h[4*i+3];} DONE; case 0x1e: D.w[0]=B.w[0];D.w[1]=B.w[2];D.w[2]=B.w[1];D.w[3]=B.w[3];DONE; case 8: HI=A; return 1; case 9: LO=A; return 1; case 10: for(int i=0;i<4;i++){D.h[2*i]=B.h[2*i];D.h[2*i+1]=A.h[2*i];} DONE; } return 0;
    case 0x30: switch(a){ case 0: D.w[0]=LO.w[0];D.w[1]=HI.w[0];D.w[2]=LO.w[2];D.w[3]=HI.w[2];DONE; case 1: D.w[0]=LO.w[1];D.w[1]=HI.w[1];D.w[2]=LO.w[3];D.w[3]=HI.w[3];DONE; case 3: D.h[0]=LO.h[0];D.h[1]=LO.h[2];D.h[2]=HI.h[0];D.h[3]=HI.h[2];D.h[4]=LO.h[4];D.h[5]=LO.h[6];D.h[6]=HI.h[4];D.h[7]=HI.h[6];DONE; } return 0;
  } return 0; }
static void enter(u32 fn, u32 ret){ if(sd<4095){ st[sd].fn=cur; st[sd].ret=ret; st[sd].at=count; sd++; } cur=fn&0x1ffffff; calls[cur>>2]++; onstack[cur>>2]++; }
static void leave(u32 to){ while(sd>0){ sd--; u32 f=cur>>2; if(--onstack[f]==0) incl[f]+=count-st[sd].at; cur=st[sd].fn; if(st[sd].ret==to) return; } }
int run(u32 pc, u32 stop, u64 most){      /* 0 finished, 1 a stub, 2 trouble, 3 too long */
  fesetround(FE_TOWARDZERO); u64 end=count+most; u32 next=pc+4; if(!sd&&!cur){ cur=pc&0x1ffffff; } 
  for(;;){
    if(pc==stop){ PC=pc; return 0; } for(int i=0;i<nst;i++) if(stubs[i]==pc){ PC=pc; return 1; }
    if(count>=end){ PC=pc; return 3; } if(pc&3||(pc&0x1fffffff)>=0x2000000){ PC=pc; snprintf(why,200,"jumped to %08x",pc); return 2; }
    PC=pc; u32 w; memcpy(&w,ram+(pc&0x1ffffff),4); if(!(pc&63)||1) im(pc); count++; self_[cur>>2]++; u32 nn=next+4; int op=w>>26,s=w>>21&31,t=w>>16&31,d=w>>11&31,a=w>>6&31; s32 i=(s16)w; u32 A=R[s].w[0]+i; int kill=0; int link=0,back=0;
#define BR(c) do{ if(c) nn=pc+4+4*i; }while(0)
#define BL(c) do{ if(c) nn=pc+4+4*i; else kill=1; }while(0)
#define SETT(x) do{ if(t) R[t].d[0]=(x); }while(0)
#define SETD(x) do{ u64 v_=(x); if(d) R[d].d[0]=v_; }while(0)
    switch(op){
    case 0: switch(w&63){
      case 0:SETD(SX(R[t].w[0]<<a));break; case 2:SETD(SX(R[t].w[0]>>a));break; case 3:SETD(SX((s32)R[t].w[0]>>a));break; case 4:SETD(SX(R[t].w[0]<<(R[s].w[0]&31)));break; case 6:SETD(SX(R[t].w[0]>>(R[s].w[0]&31)));break; case 7:SETD(SX((s32)R[t].w[0]>>(R[s].w[0]&31)));break;
      case 8: nn=R[s].w[0]; if(s==31) back=1; break; case 9: nn=R[s].w[0]; SETD(SX(pc+8)); link=1; break; case 10: if(!R[t].d[0]) SETD(R[s].d[0]); break; case 11: if(R[t].d[0]) SETD(R[s].d[0]); break;
      case 12: snprintf(why,200,"syscall %d at %08x",R[3].w[0],pc); R[2].d[0]=0; break; case 13: snprintf(why,200,"break at %08x",pc); return 2; case 15: break;
      case 16:SETD(HI.d[0]);break; case 17:HI.d[0]=R[s].d[0];break; case 18:SETD(LO.d[0]);break; case 19:LO.d[0]=R[s].d[0];break; case 20:SETD(R[t].d[0]<<(R[s].w[0]&63));break; case 22:SETD(R[t].d[0]>>(R[s].w[0]&63));break; case 23:SETD((s64)R[t].d[0]>>(R[s].w[0]&63));break;
      case 24:{ s64 r=(s64)(s32)R[s].w[0]*(s32)R[t].w[0]; LO.d[0]=SX(r); HI.d[0]=SX(r>>32); SETD(LO.d[0]); SLOW(1); break; } case 25:{ u64 r=(u64)R[s].w[0]*R[t].w[0]; LO.d[0]=SX(r); HI.d[0]=SX(r>>32); SETD(LO.d[0]); SLOW(1); break; }
      case 26: if(R[t].w[0]){ if(R[s].w[0]==0x80000000&&R[t].w[0]==~0u){ LO.d[0]=SX(0x80000000); HI.d[0]=0; } else { LO.d[0]=SX((s32)R[s].w[0]/(s32)R[t].w[0]); HI.d[0]=SX((s32)R[s].w[0]%(s32)R[t].w[0]); } } else { LO.d[0]=(s32)R[s].w[0]<0?1:~0ull; HI.d[0]=SX(R[s].w[0]); } SLOW(36); break; case 27: if(R[t].w[0]){ LO.d[0]=SX(R[s].w[0]/R[t].w[0]); HI.d[0]=SX(R[s].w[0]%R[t].w[0]); } SLOW(36); break;
      case 32: case 33:SETD(SX(R[s].w[0]+R[t].w[0]));break; case 34: case 35:SETD(SX(R[s].w[0]-R[t].w[0]));break; case 36:SETD(R[s].d[0]&R[t].d[0]);break; case 37:SETD(R[s].d[0]|R[t].d[0]);break; case 38:SETD(R[s].d[0]^R[t].d[0]);break; case 39:SETD(~(R[s].d[0]|R[t].d[0]));break;
      case 40:SETD(SA);break; case 41:SA=R[s].w[0]&15;break; case 42:SETD((s64)R[s].d[0]<(s64)R[t].d[0]);break; case 43:SETD(R[s].d[0]<R[t].d[0]);break; case 44: case 45:SETD(R[s].d[0]+R[t].d[0]);break; case 46: case 47:SETD(R[s].d[0]-R[t].d[0]);break; case 48 ... 54: break;
      case 56:SETD(R[t].d[0]<<a);break; case 58:SETD(R[t].d[0]>>a);break; case 59:SETD((s64)R[t].d[0]>>a);break; case 60:SETD(R[t].d[0]<<(a+32));break; case 62:SETD(R[t].d[0]>>(a+32));break; case 63:SETD((s64)R[t].d[0]>>(a+32));break; default: goto bad; } break;
    case 1: switch(t){ case 0:BR((s64)R[s].d[0]<0);break; case 1:BR((s64)R[s].d[0]>=0);break; case 2:BL((s64)R[s].d[0]<0);break; case 3:BL((s64)R[s].d[0]>=0);break; case 16: case 17:{ int c=(s64)R[s].d[0]<0; if(t==17) c=!c; R[31].d[0]=SX(pc+8); if(c){ nn=pc+4+4*i; link=1; } break; } case 24:SA=((R[s].w[0]^i)&15);break; case 25:SA=((R[s].w[0]^i)&7)*2;break; default: goto bad; } break;
    case 2: nn=(pc&0xf0000000)|(w&0x3ffffff)<<2; break; case 3: nn=(pc&0xf0000000)|(w&0x3ffffff)<<2; R[31].d[0]=SX(pc+8); link=1; break;
    case 4:BR(R[s].d[0]==R[t].d[0]);break; case 5:BR(R[s].d[0]!=R[t].d[0]);break; case 6:BR((s64)R[s].d[0]<=0);break; case 7:BR((s64)R[s].d[0]>0);break; case 20:BL(R[s].d[0]==R[t].d[0]);break; case 21:BL(R[s].d[0]!=R[t].d[0]);break; case 22:BL((s64)R[s].d[0]<=0);break; case 23:BL((s64)R[s].d[0]>0);break;
    case 8: case 9:SETT(SX(A));break; case 10:SETT((s64)R[s].d[0]<i);break; case 11:SETT(R[s].d[0]<(u64)(s64)i);break; case 12:SETT(R[s].d[0]&(w&0xffff));break; case 13:SETT(R[s].d[0]|(w&0xffff));break; case 14:SETT(R[s].d[0]^(w&0xffff));break; case 15:SETT(SX(w<<16));break; case 24: case 25:SETT(R[s].d[0]+(s64)i);break;
    case 16: SETT(s==0&&d==9?count:0); break;
    case 17: { float x=fl(F[d]), y=fl(F[t]); switch(s){ case 0:SETT(SX(F[d]));break; case 4:F[d]=R[t].w[0];break; case 2:SETT(SX(d==31?(u32)CC<<23:0));break; case 6:break;
        case 8: { int c=CC==(t&1); if(t&2) BL(c); else BR(c); break; } case 20:F[a]=uf((float)(s32)F[d]);break;
        case 16: { float z=fl(FA); switch(w&63){ case 0:F[a]=uf(x+y);break; case 1:F[a]=uf(x-y);break; case 2:F[a]=uf(x*y);break; case 3:F[a]=y==0?((F[d]^F[t])&0x80000000)|0x7f7fffff:uf(x/y); SLOW(7);break; case 4:F[a]=uf(sqrtf(fabsf(y))); SLOW(7);break; case 5:F[a]=F[d]&0x7fffffff;break; case 6:F[a]=F[d];break; case 7:F[a]=F[d]^0x80000000;break; case 0x16:F[a]=y==0?0x7f7fffff:uf(x/sqrtf(fabsf(y))); SLOW(12);break;
          case 0x18:FA=uf(x+y);break; case 0x19:FA=uf(x-y);break; case 0x1a:FA=uf(x*y);break; case 0x1c:F[a]=uf(z+fl(uf(x*y)));break; case 0x1d:F[a]=uf(z-fl(uf(x*y)));break; case 0x1e:FA=uf(z+fl(uf(x*y)));break; case 0x1f:FA=uf(z-fl(uf(x*y)));break;
          case 0x24:{ float v=x; F[a]=v>=2147483648.f?0x7fffffff:v<-2147483648.f?0x80000000:(u32)(s32)v; break; } case 0x28:F[a]=uf(fmaxf(x,y));break; case 0x29:F[a]=uf(fminf(x,y));break; case 0x30:CC=0;break; case 0x32:CC=x==y;break; case 0x34:CC=x<y;break; case 0x36:CC=x<=y;break; default: goto bad; } break; } default: goto bad; } break; }
    case 18: if(s>=16){ if((w&63)==0x38||(w&63)==0x39){ u32 q=(w&63)==0x38?(w>>6&0x7fff)*8:VI[27]*8; if(!program(q)){ snprintf(why,200,"vector program %x at %08x",q,pc); return 2; } } else if(!vu(w)){ snprintf(why,200,"vector %08x at %08x",w,pc); return 2; } VF[0].d[0]=0; VF[0].w[2]=0; VF[0].f[3]=1; }
        else switch(s&15){ case 1:if(t) R[t]=VF[d];break; case 5:if(d) VF[d]=R[t];break; case 2:SETT(SX(d==22?0:VI[d]));break; case 6: if(d<16){ if(d) VI[d]=R[t].w[0]&0xffff; } else if(d==21) memcpy(&VI_,&R[t].w[0],4); else if(d==22) memcpy(&VQ,&R[t].w[0],4); else VI[d]=R[t].w[0]; break; default: goto bad; } break;
    case 26:{ u32 q=A&~7,sh=(A&7); u64 v=RD(u64,q); u64 m=sh==7?0:~0ull>>(8*(sh+1)); SETT((R[t].d[0]&m)|(v<<(56-8*sh))); break; } case 27:{ u32 q=A&~7,sh=A&7; u64 v=RD(u64,q); u64 m=sh?~0ull<<(64-8*sh):0; SETT((R[t].d[0]&m)|(v>>(8*sh))); break; }
    case 28: if(!mmi(w)) goto bad; break;
    case 30: { Q v=RD(Q,A&~15); if(t) R[t]=v; break; } case 31: WR(Q,A&~15,R[t]); break;
    case 32:SETT((s64)(int8_t)RD(u8,A));break; case 33:SETT((s64)RD(s16,A));break; case 34:{ u32 q=A&~3,sh=A&3; u32 v=RD(u32,q); u32 m=sh==3?0:~0u>>(8*(sh+1)); SETT(SX((R[t].w[0]&m)|v<<(24-8*sh))); break; } case 35:SETT(SX(RD(u32,A)));break; case 36:SETT(RD(u8,A));break; case 37:SETT(RD(u16,A));break; case 38:{ u32 q=A&~3,sh=A&3; u32 v=RD(u32,q); if(sh==0) SETT(SX(v)); else { u32 m=~0u<<(32-8*sh); if(t) R[t].w[0]=(R[t].w[0]&m)|v>>(8*sh); } break; } case 39:SETT(RD(u32,A));break;
    case 40:WR(u8,A,R[t].b[0]);break; case 41:WR(u16,A,R[t].h[0]);break; case 42:{ u32 q=A&~3,sh=A&3; u32 v=RD(u32,q); u32 m=sh==3?0:~0u<<(8*(sh+1)); WR(u32,q,(v&m)|R[t].w[0]>>(24-8*sh)); break; } case 43:WR(u32,A,R[t].w[0]);break;
    case 44:{ u32 q=A&~7,sh=A&7; u64 v=RD(u64,q); u64 m=sh==7?0:~0ull<<(8*(sh+1)); WR(u64,q,(v&m)|R[t].d[0]>>(56-8*sh)); break; } case 45:{ u32 q=A&~7,sh=A&7; u64 v=RD(u64,q); u64 m=sh?~0ull>>(64-8*sh):0; WR(u64,q,(v&m)|R[t].d[0]<<(8*sh)); break; } case 46:{ u32 q=A&~3,sh=A&3; u32 v=RD(u32,q); u32 m=sh?~0u>>(32-8*sh):0; WR(u32,q,(v&m)|R[t].w[0]<<(8*sh)); break; }
    case 47: case 51: break; case 49:F[t]=RD(u32,A);break; case 57:WR(u32,A,F[t]);break; case 55:SETT(RD(u64,A));break; case 63:WR(u64,A,R[t].d[0]);break;
    case 54: { Q v=RD(Q,A&~15); if(t) VF[t]=v; break; } case 62: WR(Q,A&~15,VF[t]); break;
    default: bad: snprintf(why,200,"instruction %08x at %08x",w,pc); return 2; }
    if(pc>=trace_lo&&pc<trace_hi) traced++;
    if(kill){ next=pc+8; nn=pc+12; }
    static int plink, pback; static u32 pto, pret;
    if(plink){ enter(pto,pret); plink=0; } else if(pback){ leave(pto); pback=0; }
    if(link){ plink=1; pto=nn; pret=pc+8; } else if(back){ pback=1; pto=nn; }
    pc=next; next=nn; } }
void clearcost(void){ memset(self_,0,sizeof self_); memset(calls,0,sizeof calls); memset(incl,0,sizeof incl); memset(selfmiss,0,sizeof selfmiss); memset(selfslow,0,sizeof selfslow); memset(onstack,0,sizeof onstack); memset(ic,0,sizeof ic); memset(dc,0,sizeof dc); sd=0; cur=0; count=imiss=dmiss=slow=0; why[0]=0; }
void setram(u8*p){ ram=p; }
