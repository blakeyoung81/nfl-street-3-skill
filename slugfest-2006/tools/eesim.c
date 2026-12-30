// Runs the game's own code, one picture at a time, from a saved match, and counts what the PS2's processor would do: instructions, cache misses, time per routine.
// Only the main processor (with its float unit and VU0) is run. Pictures are not drawn: starting a transfer to the graphics side counts bytes and returns at once.
// The time model is simple and is a MODEL: two instructions a cycle where the pipes allow, real cache sizes (16 KB code, 8 KB data, 2 ways, 64-byte lines), MISS cycles for a line.
// Adapted from the NFL Street 3 one for MLB SlugFest 2006: a frame is one call of 114870 to the next; the graphics side answers at once.
// frame.py prepares the files and reads the result.    cc -O2 -o work/eesim eesim.c -lm
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <fenv.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int8_t s8; typedef int16_t s16; typedef int32_t s32; typedef int64_t s64;
typedef union { u64 d[2]; u32 w[4]; u16 h[8]; u8 b[16]; float f[4]; } Q;
static u8 *M, *SP, *V0C, *V0D, V1[0x8000]; static Q R[32], HI, LO; static u32 F[32], ACC, SA, PC, NPC, FC; static u64 now, ninst; static int MISS = 40;
static Q VF[32], VA; static u16 VI[16]; static u32 VC[32]; static u64 vubusy, vuinst, vucyc;      // VC: status 16, mac 17, clip 18, R 20, I 21, Q 22, cmsar0 27
typedef struct { u32 addr; u64 n, cyc, im, dm, calls, inc, vu; int depth; } Fn; static Fn fn[60000]; static int nf; static int *idx; static int cur;
static u32 hw[0x4000]; static u64 dmab[16], dmac[16]; static u32 field, eie = 1; static u64 sysc[256]; static int trace_calls; static u64 pcmiss_n; static u32 *pcm;
static u64 waitcyc, regionm[64];
static int rt, vleft, inv; static u32 watch; static u64 nextv, drawend, DRAW, simt[16], spikecyc; static u32 stepset, spikestep, spikeevery; static void answer(void);
static void where(void);
static void die(const char *s, u32 a) { fprintf(stderr, "stop: %s %08x at pc %08x ra %08x (in %08x) after %llu\n", s, a, PC, R[31].w[0], fn[cur].addr, ninst); where(); exit(3); }
// --- caches
typedef struct { u32 tag[2]; u8 lru; } Set; static Set IC[128], DC[64];
static void wipe(Set *s, int n) { for (int k = 0; k < n; k++) s[k].tag[0] = s[k].tag[1] = ~0u, s[k].lru = 0; }
static inline int probe(Set *s, u32 line) { if (s->tag[0] == line) { s->lru = 1; return 0; } if (s->tag[1] == line) { s->lru = 0; return 0; } s->tag[s->lru] = line; s->lru ^= 1; return 1; }
static inline void dtouch(u32 a) { u32 l = a >> 6; if (probe(&DC[l & 63], l)) { fn[cur].dm++; pcm[(PC & 0x1ffffff) >> 2]++; regionm[(a & 0x1ffffff) >> 19]++; now += MISS; } }
// --- memory
static u32 hwread(u32 a); static void hwwrite(u32 a, u32 v);
static inline u8 *at(u32 a, int wr) {
  u32 s = a >> 28;
  if (s == 7) return SP + (a & 0x3fff);
  if (s == 0 || s == 8) { a &= 0x1ffffff; dtouch(a); return M + a; }
  if (s == 2 || s == 3 || s == 10) { now += wr ? 4 : (s == 3 ? 6 : MISS); return M + (a & 0x1ffffff); }
  if ((a >> 24) == 0x11) { now += 8; a &= 0xffff; return a < 0x4000 ? V0C + (a & 0xfff) : a < 0x8000 ? V0D + (a & 0xfff) : V1 + (a & 0x7fff); }
  return 0; }
static inline u32 rd32(u32 a) { u8 *p = at(a, 0); return p ? *(u32 *)p : hwread(a); }
static u8 zero16[16];
#define RD(T, a) ({ u32 _a = (a); u8 *_p = at(_a, 0); T _v; if (_p) _v = *(T *)_p; else _v = (T)(hwread(_a & ~3) >> ((_a & 3) * 8)); _v; })
#define WR(T, a, v) ({ u32 _a = (a); u8 *_p = at(_a, 1); if (_p) *(T *)_p = (v); else hwwrite(_a, (u32)(v)); })
static u8 *phys(u32 a) { return a >> 28 == 7 || a >> 31 ? SP + (a & 0x3fff) : M + (a & 0x1ffffff); }
// --- transfers
static u32 v0row[4], v0mask, v0mode, v0cl = 1, v0wl = 1;
static void vif0(u8 *p, int n) {      // n words; only what loads VU0
  u32 *w = (u32 *)p;
  for (int i = 0; i < n;) { u32 c = w[i++], cmd = c >> 24 & 0x7f, num = c >> 16 & 255, imm = c & 0xffff;
    if (cmd == 0x4a) { if (!num) num = 256; if (imm * 8 + num * 8 > 4096) die("VU0 program size", c); memcpy(V0C + imm * 8, w + i, num * 8); i += num * 2; }
    else if (cmd >= 0x60) { if (!num) num = 256; int vn = cmd >> 2 & 3, vl = cmd & 3; u32 ad = imm & 0x3ff; if (cmd & 0x10) die("VIF0 mask", c); int sz = (32 >> vl) * (vn + 1) / 8; u8 *s = (u8 *)(w + i);
      for (int k = 0; k < num; k++, s += sz) { Q q = {{0, 0}}; for (int j = 0; j <= vn; j++) q.w[j] = vl == 0 ? ((u32 *)s)[j] : vl == 1 ? (imm >> 14 & 1 ? ((u16 *)s)[j] : (u32)((s16 *)s)[j]) : (imm >> 14 & 1 ? s[j] : (u32)(s8)s[j]); if (vn == 0) q.w[1] = q.w[2] = q.w[3] = q.w[0]; memcpy(V0D + ((ad + (v0cl > v0wl ? k / v0wl * v0cl + k % v0wl : k)) & 255) * 16, &q, 16); }
      i += (sz * num + 3) / 4; }
    else if (cmd == 1) { v0cl = c & 255; v0wl = c >> 8 & 255; } else if (cmd == 5) v0mode = imm & 3; else if (cmd == 0x20) v0mask = w[i++]; else if (cmd == 0x30 || cmd == 0x31) i += 4;
    else if (cmd == 0 || cmd == 7 || cmd == 4 || cmd == 0x10 || cmd == 0x11) ; else if (cmd == 0x14 || cmd == 0x17 || cmd == 0x15) die("VIF0 starts a program", c); else { fprintf(stderr, "words %d of %d at %08x:", i, n, (u32)(p - M)); for (int k = i - 9; k < i + 6; k++) fprintf(stderr, " %08x", k < 0 ? 0 : w[k]); fprintf(stderr, "\n"); die("VIF0 code", c); } } }
static u32 vb[1 << 18]; static int vn_; static void feed(u8 *p, int n) { if (vn_ + n > 1 << 18) die("VIF0 list size", n); memcpy(vb + vn_, p, n * 4); vn_ += n; }
static int follow(int ch, u32 tadr) {      // walk a chain; count bytes, feed VIF0
  u64 b = 0; u32 st[2]; int d = 0; int tte = hw[(0x8000 + ch * 0x1000) & 0x3fff] >> 6 & 1;
  for (int k = 0; k < 100000; k++) { u32 *t = (u32 *)phys(tadr); u32 q = t[0] & 0xffff, id = t[0] >> 28 & 7, ad = t[1], data = tadr + 16; if (ch == 0 && tte) feed((u8 *)(t + 2), 2);
    if (id == 0 || id == 3 || id == 4) data = ad; if (ch == 0) feed(phys(data), q * 4); b += q * 16 + 16;
    if (id == 0 || id == 7) break; if (id == 1) tadr = data + q * 16; else if (id == 2) tadr = ad; else if (id == 3 || id == 4) tadr += 16; else if (id == 5) { if (d > 1) die("chain depth", tadr); st[d++] = data + q * 16; tadr = ad; } else if (id == 6) { if (!d) break; tadr = st[--d]; } }
  if (ch == 0) { vif0((u8 *)vb, vn_); vn_ = 0; } dmab[ch] += b; return 0; }
static u32 dreg[16][8];      // chcr madr qwc tadr asr0 asr1 - sadr
static const u32 CH[10] = {0x8000, 0x9000, 0xa000, 0xb000, 0xb400, 0xc000, 0xc400, 0xc800, 0xd000, 0xd400};
static int chan(u32 a, int *r) { a &= 0xffff; for (int c = 9; c >= 0; c--) if (a >= CH[c] && a < CH[c] + 0x100) { *r = a >> 4 & 15; return c; } return -1; }
static u32 dma[10][16];
static void start(int c) { u32 *d = dma[c]; dmac[c]++; int mode = d[0] >> 2 & 3; u32 q = d[2] & 0xffff;
  if (c == 8 || c == 9) { u32 s = d[8] & 0x3fff; u8 *m;
    if (mode == 0) { m = phys(d[1]); for (u32 k = 0; k < q * 16; k += 16) { u8 *x = SP + ((s + k) & 0x3fff); if (c == 8) memcpy(m + k, x, 16); else memcpy(x, m + k, 16); } dmab[c] += q * 16; d[1] += q * 16; s += q * 16; now += 0; }
    else if (mode == 1 && c == 9) { u32 ta = d[3]; for (int k = 0; k < 10000; k++) { u32 *t = (u32 *)phys(ta); u32 n = t[0] & 0xffff, id = t[0] >> 28 & 7, da = ta + 16; if (d[0] >> 6 & 1) { memcpy(SP + (s & 0x3fff), t, 16); s += 16; } if (id == 0 || id == 3 || id == 4) da = t[1]; for (u32 j = 0; j < n * 16; j += 16) memcpy(SP + ((s + j) & 0x3fff), phys(da) + j, 16); s += n * 16; dmab[c] += n * 16; if (id == 0 || id == 7) break; if (id == 1) ta = da + n * 16; else if (id == 2) ta = t[1]; else if (id == 3 || id == 4) ta += 16; else die("SPR chain", t[0]); } }
    else die("SPR transfer mode", d[0]); d[8] = s; }
  else if (mode == 0) { if (c == 0) vif0(phys(d[1]), q * 4); dmab[c] += q * 16; }
  else { u64 b = 0; if (q) { if (c == 0) vif0(phys(d[1]), q * 4); b = q * 16; } hw[(0x8000 + c * 0x1000) & 0x3fff] = d[0]; follow(c, d[3]); dmab[c] += b; if (c == 1 && rt) { drawend = now + DRAW; } }
  d[2] = 0; d[0] &= ~0x100u; }
static u32 hwread(u32 a) { now += MISS; int r, c = a >> 24 == 0x10 && (a & 0xffff) >= 0x8000 && (a & 0xffff) < 0xe000 ? chan(a, &r) : -1; if (c >= 0) return dma[c][r] | ((c == 1 || c == 2) && r == 0 && drawend > now ? 0x100 : 0);
  if (a == 0x12001000) return field << 13 | 0x8 | 2; if (a == 0x10000000 || a == 0x10000800 || a == 0x10001000 || a == 0x10001800) return (u32)(now >> 8); if (a == 0x1000f000) return 0; if (a == 0x1000e010) return 0x3ff; if (a == 0x10002010) return 0; if (a == 0x10003020) return 0x1f000002; if (a == 0x10003800 || a == 0x10003c00) return 0;
  if (a >> 24 == 0x12 || a >> 24 == 0x10 || a >> 20 == 0x1f8) return 0; die("read", a); return 0; }
static void hwwrite(u32 a, u32 v) { now += 4; int r, c = a >> 24 == 0x10 && (a & 0xffff) >= 0x8000 && (a & 0xffff) < 0xe000 ? chan(a, &r) : -1; if (c >= 0) { dma[c][r] = v; if (r == 0 && v & 0x100) start(c); return; }
  if (a >> 24 == 0x12 || a >> 24 == 0x10 || a >> 20 == 0x1f8) return; die("write", a); }
// --- floats the PS2's way: no infinities, tiny numbers are zero, cut off instead of rounded
static inline float fi(u32 w) { u32 e = w >> 23 & 255; if (!e) w &= 0x80000000; else if (e == 255) w = (w & 0x80000000) | 0x7f7fffff; float f; memcpy(&f, &w, 4); return f; }
static inline u32 fo(double d) { float f = (float)d; u32 w; memcpy(&w, &f, 4); u32 e = w >> 23 & 255; if (!e) w &= 0x80000000; else if (e == 255) w = (w & 0x80000000) | 0x7f7fffff; return w; }
// --- VU0
static u64 vfr[33], vir[16], vq; static u32 pmac[8], pclip[8], pst[8]; static int micro; static double vQ_next; static u64 vnow; static u32 Qnew; static int Qpend;
static inline float vf(int r, int c) { return fi(VF[r].w[c]); }
static u32 mac;
static inline void setc(Q *d, int c, double v, int flags) { u32 w = fo(v); d->w[c] = w; if (flags) { int k = 3 - c; mac &= ~(0x1111u << k); if (!(w & 0x7fffffff)) mac |= 1u << k; if (w >> 31) mac |= 0x10u << k; } }
static void vupper(u32 w) {      // also COP2 macro
  int op = w & 63, dst = w >> 21 & 15, ft = w >> 16 & 31, fs = w >> 11 & 31, fd = w >> 6 & 31; Q o, S = VF[fs], T = VF[ft]; Q *D; int sp = 0;
  if (op >= 0x3c) { op = (w >> 4 & 0x7c) | (w & 3); sp = 1; }
  #define EACH for (int c = 0; c < 4; c++) if (dst >> (3 - c) & 1)
  if (sp && op >= 0x10 && op <= 0x17) { static const float sc[4] = {1, 16, 4096, 32768}; if (!ft) return; EACH { if (op < 0x14) { float f = (float)(s32)S.w[c] / sc[op & 3]; memcpy(&VF[ft].w[c], &f, 4); } else { double v = (double)fi(S.w[c]) * sc[op & 3]; VF[ft].w[c] = v >= 2147483647. ? 0x7fffffff : v <= -2147483648. ? 0x80000000 : (u32)(s32)v; } } return; }
  if (sp && op == 0x1d) { if (ft) EACH VF[ft].w[c] = S.w[c] & 0x7fffffff; return; }
  if (sp && op == 0x1f) { float a = fabsf(fi(T.w[3])); u32 f = 0; for (int c = 0; c < 3; c++) { float v = fi(S.w[c]); if (v > a) f |= 1 << 2 * c; if (v < -a) f |= 2 << 2 * c; } VC[18] = (VC[18] << 6 | f) & 0xffffff; return; }
  if (sp && op == 0x2f) return;
  if (op == 0x2e) { double v[3]; for (int c = 0; c < 3; c++) { int a = (c + 1) % 3, b = (c + 2) % 3; v[c] = (double)fi(S.w[a]) * fi(T.w[b]); } mac = 0; if (sp) for (int c = 0; c < 3; c++) setc(&VA, c, v[c], 1); else { Q t = VF[fd]; for (int c = 0; c < 3; c++) setc(&t, c, (double)fi(VA.w[c]) - fi(fo(v[c])), 1); if (fd) VF[fd] = t; } goto flags; }
  { int kind, src; double t;      // kind 0 add 1 sub 2 madd 3 msub 4 max 5 min 6 mul
    if (op < 0x1c) { static const u8 K[7] = {0, 1, 2, 3, 4, 5, 6}; kind = K[op >> 2]; src = op & 3; }
    else switch (op) { case 0x1c: kind = 6; src = 5; break; case 0x1d: kind = 4; src = 6; break; case 0x1e: kind = 6; src = 6; break; case 0x1f: kind = 5; src = 6; break; case 0x20: kind = 0; src = 5; break; case 0x21: kind = 2; src = 5; break; case 0x22: kind = 0; src = 6; break; case 0x23: kind = 2; src = 6; break; case 0x24: kind = 1; src = 5; break; case 0x25: kind = 3; src = 5; break; case 0x26: kind = 1; src = 6; break; case 0x27: kind = 3; src = 6; break; case 0x28: kind = 0; src = 4; break; case 0x29: kind = 2; src = 4; break; case 0x2a: kind = 6; src = 4; break; case 0x2b: kind = 4; src = 4; break; case 0x2c: kind = 1; src = 4; break; case 0x2d: kind = 3; src = 4; break; case 0x2f: kind = 5; src = 4; break; default: die("VU upper", w); return; }
    D = sp ? &VA : &VF[fd]; o = *D; if (kind != 4 && kind != 5) mac = 0;
    EACH { u32 tw = src < 4 ? T.w[src] : src == 4 ? T.w[c] : src == 5 ? VC[22] : VC[21]; double a = fi(S.w[c]); t = fi(tw);
      switch (kind) { case 0: setc(&o, c, a + t, 1); break; case 1: setc(&o, c, a - t, 1); break; case 2: setc(&o, c, (double)fi(VA.w[c]) + fi(fo(a * t)), 1); break; case 3: setc(&o, c, (double)fi(VA.w[c]) - fi(fo(a * t)), 1); break;
        case 4: o.w[c] = a > t ? S.w[c] : tw; break; case 5: o.w[c] = a < t ? S.w[c] : tw; break; case 6: setc(&o, c, a * t, 1); break; } }
    if (sp || fd) *D = o; if (kind == 4 || kind == 5) return; }
  flags: VC[17] = mac; { u32 s = (mac & 15 ? 1 : 0) | (mac & 0xf0 ? 2 : 0); VC[16] = (VC[16] & 0xff0) | s | s << 6; } }
static u32 rnd(void) { u32 r = VC[20]; int x = r >> 4 & 1, y = r >> 22 & 1; r = (r << 1 ^ (x ^ y)) & 0x7fffff; return VC[20] = r | 0x3f800000; }
static void vlow2(u32 w, u32 idx) { int dst = w >> 21 & 15, ft = w >> 16 & 31, fs = w >> 11 & 31; int it = ft & 15, is = fs & 15; 
  switch (idx) { case 0x30: { Q s = VF[fs]; if (ft) EACH VF[ft].w[c] = s.w[c]; break; } case 0x31: { Q s = VF[fs]; if (ft) EACH VF[ft].w[c] = s.w[(c + 1) & 3]; break; }
    case 0x34: { u32 *m = (u32 *)(V0D + (VI[is] & 255) * 16); if (ft) EACH VF[ft].w[c] = m[c]; if (is) VI[is]++; break; } case 0x36: { if (is) VI[is]--; u32 *m = (u32 *)(V0D + (VI[is] & 255) * 16); if (ft) EACH VF[ft].w[c] = m[c]; break; }
    case 0x35: { u32 *m = (u32 *)(V0D + (VI[it] & 255) * 16); EACH m[c] = VF[fs].w[c]; if (it) VI[it]++; break; } case 0x37: { if (it) VI[it]--; u32 *m = (u32 *)(V0D + (VI[it] & 255) * 16); EACH m[c] = VF[fs].w[c]; break; }
    case 0x38: case 0x39: case 0x3a: { int a = w >> 21 & 3, b = w >> 23 & 3; double n = vf(fs, a), d = vf(ft, b), r; if (idx == 0x38) r = d == 0 ? (signbit(n) != signbit(d) ? -3.4028234e38 : 3.4028234e38) : n / d; else if (idx == 0x39) r = sqrt(fabs(d)); else r = d == 0 ? 3.4028234e38 : n / sqrt(fabs(d)); Qnew = fo(r); if (micro) { Qpend = 1; vq = vnow + (idx == 0x3a ? 13 : 7); } else { VC[22] = Qnew; now += idx == 0x3a ? 13 : 7; } break; }
    case 0x3b: if (Qpend) { if (vq > vnow) vnow = vq; VC[22] = Qnew; Qpend = 0; } break;
    case 0x3c: if (it) VI[it] = VF[fs].w[w >> 21 & 3]; break; case 0x3d: if (ft) EACH VF[ft].w[c] = (u32)(s32)(s16)VI[is]; break;
    case 0x3e: { u32 *m = (u32 *)(V0D + (VI[is] & 255) * 16); EACH if (it) VI[it] = m[c]; break; } case 0x3f: { u32 *m = (u32 *)(V0D + (VI[is] & 255) * 16); EACH m[c] = VI[it]; break; }
    case 0x40: { u32 r = rnd(); if (ft) EACH VF[ft].w[c] = r; break; } case 0x41: if (ft) EACH VF[ft].w[c] = VC[20]; break; case 0x42: VC[20] = 0x3f800000 | (VF[fs].w[w >> 21 & 3] & 0x7fffff); break; case 0x43: VC[20] = 0x3f800000 | ((VC[20] ^ VF[fs].w[w >> 21 & 3]) & 0x7fffff); break;
    default: die("VU lower", w); } }
static void vint(u32 w) { int op = w & 63, it = w >> 16 & 15, is = w >> 11 & 15, id = w >> 6 & 15; s32 i5 = (s32)(w << 21) >> 27; u16 v; int d = id;
  switch (op) { case 0x30: v = VI[is] + VI[it]; break; case 0x31: v = VI[is] - VI[it]; break; case 0x32: v = VI[is] + i5; d = it; break; case 0x34: v = VI[is] & VI[it]; break; case 0x35: v = VI[is] | VI[it]; break; default: die("VU int", w); return; } if (d) VI[d] = v; }
static void vrun(u32 pc) {      // one VU0 program, with the waits its own pipe has
  int left = -1; u32 br = 0; int brd = 0; micro = 1; vnow = 0; Qpend = 0; memset(vfr, 0, sizeof vfr); u32 hm[4] = {VC[17], VC[17], VC[17], VC[17]}, hc[4] = {VC[18], VC[18], VC[18], VC[18]}, hs[4] = {VC[16], VC[16], VC[16], VC[16]};
  for (int k = 0; k < 200000; k++) { pc &= 0xff8; u32 lo = *(u32 *)(V0C + pc), up = *(u32 *)(V0C + pc + 4); int sp = (up & 63) >= 0x3c; u64 need = vnow;
    int uf = up >> 11 & 31, ut = up >> 16 & 31, nop = sp && ((up >> 4 & 0x7c) | (up & 3)) == 0x2f; if (!nop) { if (uf && vfr[uf] > need) need = vfr[uf]; if (ut && vfr[ut] > need) need = vfr[ut]; }
    u32 lop = lo >> 25; int isI = up >> 31; int lfs = -1, lft = -1; if (!isI) { if (lop == 1) lfs = lo >> 11 & 31; else if (lop == 0x40 && (lo & 63) >= 0x3c) { u32 id = (lo >> 4 & 0x7c) | (lo & 3); if (id == 0x30 || id == 0x31 || id == 0x35 || id == 0x37 || id == 0x3c || id == 0x38 || id == 0x3a) lfs = lo >> 11 & 31; if (id == 0x38 || id == 0x39 || id == 0x3a) lft = lo >> 16 & 31; } }
    if (lfs > 0 && vfr[lfs] > need) need = vfr[lfs]; if (lft > 0 && vfr[lft] > need) need = vfr[lft]; vnow = need; if (Qpend && vq <= vnow) { VC[22] = Qnew; Qpend = 0; }
    u32 oldmac = hm[k & 3], oldclip = hc[k & 3], oldst = hs[k & 3]; u32 npc = pc + 8; int taken = 0; u32 target = 0;
    Q keep[2]; int lf = -1; if (!isI && (lop == 1 || lop == 0x40)) { lf = lo >> 11 & 31; keep[0] = VF[lf]; }      // both halves read the registers before either writes
    Q kt; int lt2 = lo >> 16 & 31; kt = VF[lt2]; if (isI) VC[21] = lo; vupper(up); Q after; int ud = sp ? -1 : (int)(up >> 6 & 31); if (sp) { u32 id = (up >> 4 & 0x7c) | (up & 3); if ((id >= 0x10 && id <= 0x17) || id == 0x1d) ud = ut; } if (ud > 0) vfr[ud] = vnow + 4;
    if (!isI) { Q sf, st2; if (lf >= 0) { sf = VF[lf]; VF[lf] = keep[0]; } int swapt = lop == 0x40 && (lo & 63) >= 0x3c && ((((lo >> 4 & 0x7c) | (lo & 3)) >= 0x38 && ((lo >> 4 & 0x7c) | (lo & 3)) <= 0x3a)); if (swapt && lt2 != lf) { st2 = VF[lt2]; VF[lt2] = kt; }
      int it = lo >> 16 & 15, is = lo >> 11 & 15, dst = lo >> 21 & 15, ft = lo >> 16 & 31; s32 i11 = (s32)(lo << 21) >> 21; u16 i15 = (lo & 0x7ff) | (lo >> 10 & 0x7800); u32 i24 = lo & 0xffffff, i12 = (lo >> 10 & 0x800) | (lo & 0x7ff); u32 *m; int wf = -1; Q res;
      switch (lop) { case 0: m = (u32 *)(V0D + ((VI[is] + i11) & 255) * 16); if (ft) { EACH VF[ft].w[c] = m[c]; vfr[ft] = vnow + 4; } break; case 1: m = (u32 *)(V0D + ((VI[it] + i11) & 255) * 16); EACH m[c] = VF[lo >> 11 & 31].w[c]; break;
        case 4: m = (u32 *)(V0D + ((VI[is] + i11) & 255) * 16); EACH if (it) VI[it] = m[c]; break; case 5: m = (u32 *)(V0D + ((VI[is] + i11) & 255) * 16); EACH m[c] = VI[it]; break;
        case 8: if (it) VI[it] = VI[is] + i15; break; case 9: if (it) VI[it] = VI[is] - i15; break; case 0x10: VI[1] = (oldclip & 0xffffff) == i24; break; case 0x11: VC[18] = i24; break; case 0x12: VI[1] = (oldclip & i24) != 0; break; case 0x13: VI[1] = ((oldclip | i24) & 0xffffff) == 0xffffff; break;
        case 0x14: if (it) VI[it] = (oldst & 0xfff) == i12; break; case 0x15: break; case 0x16: if (it) VI[it] = oldst & i12; break; case 0x17: if (it) VI[it] = (oldst & 0xfff) | i12; break; case 0x18: if (it) VI[it] = (oldmac & 0xffff) == VI[is]; break; case 0x1a: if (it) VI[it] = oldmac & VI[is]; break; case 0x1b: if (it) VI[it] = oldmac | VI[is]; break; case 0x1c: if (it) VI[it] = oldclip & 0xfff; break;
        case 0x21: if (it) VI[it] = (pc + 16) / 8; case 0x20: taken = 1; target = pc + 8 + i11 * 8; break; case 0x25: { u32 t = VI[is] * 8; if (it) VI[it] = (pc + 16) / 8; taken = 1; target = t; break; } case 0x24: taken = 1; target = VI[is] * 8; break;
        case 0x28: taken = VI[it] == VI[is]; target = pc + 8 + i11 * 8; break; case 0x29: taken = VI[it] != VI[is]; target = pc + 8 + i11 * 8; break; case 0x2c: taken = (s16)VI[is] < 0; target = pc + 8 + i11 * 8; break; case 0x2d: taken = (s16)VI[is] > 0; target = pc + 8 + i11 * 8; break; case 0x2e: taken = (s16)VI[is] <= 0; target = pc + 8 + i11 * 8; break; case 0x2f: taken = (s16)VI[is] >= 0; target = pc + 8 + i11 * 8; break;
        case 0x40: if ((lo & 63) < 0x3c) vint(lo); else vlow2(lo, (lo >> 4 & 0x7c) | (lo & 3)); break; default: die("VU0 program, lower", lo); }
      if (lf >= 0) { u32 id = (lo >> 4 & 0x7c) | (lo & 3); int wrote = lop == 0x40 && (lo & 63) >= 0x3c && lt2 == lf && (id == 0x30 || id == 0x31 || id == 0x34 || id == 0x36 || id == 0x3d || id == 0x40 || id == 0x41); if (!wrote) VF[lf] = sf; } if (swapt && lt2 != lf) VF[lt2] = st2; }
    hm[k & 3] = VC[17]; hc[k & 3] = VC[18]; hs[k & 3] = VC[16]; vnow++; vuinst++;
    if (brd) { npc = br; brd = 0; } if (taken) { br = target; brd = 1; } if (left == 0) break; if (up >> 30 & 1) left = 1; if (left > 0) left--; else if (left == 0) break;
    if (up >> 30 & 1) { left = 0; } pc = npc; }
  if (Qpend) VC[22] = Qnew; micro = 0; vucyc += vnow; fn[cur].vu += vnow; vubusy = now + vnow; }
// --- the main processor
static u64 rdy[32], frdy[33], hlr, vwait; static int slot; static u64 slotcyc; static int slotkind;
static struct { int f; u32 ra, sp; u64 t; } stk[512]; static int nst;
static void where(void) { for (int k = nst - 1; k >= 0 && k > nst - 14; k--) fprintf(stderr, " %x<", fn[stk[k].f].addr); }
static void push(u32 to, u32 ra) { int g = to < 0x2000000 ? idx[to >> 2] : 0; fn[g].calls++; if (nst < 511) { stk[nst].f = g; stk[nst].ra = ra; stk[nst].sp = R[29].w[0]; stk[nst].t = now; nst++; fn[g].depth++; } if (trace_calls) printf("%*s%08x\n", nst, "", to); }
static void popto(u32 to) { for (int k = nst - 1; k >= 0 && k > nst - 6; k--) if (stk[k].ra == to && stk[k].sp <= R[29].w[0] + 0) { while (nst > k) { nst--; Fn *g = &fn[stk[nst].f]; if (--g->depth == 0) g->inc += now - stk[nst].t; } return; } }
static u64 reads; static int pend;      // a call (1) or return (2) whose delay slot is still to run
static void syscall_(void) { s32 n = (s32)R[3].w[0]; int k = n < 0 ? -n : n; sysc[k & 255]++; now += 200; u64 r = 0; if (k == 0x44 || k == 0x45 || k == 0x42 || k == 0x43) r = R[4].d[0]; if (k == 0x2f) r = 1; if (k == 0x70) { r = 0; } R[2].d[0] = r; if (k == 0x64 || k == 0x68) { now += 1500; if (R[4].w[0] == 0) wipe(DC, 64); else if (R[4].w[0] == 2) wipe(IC, 128); } }
#define SX(x) ((u64)(s64)(s32)(x))
#define W(r) R[r].w[0]
#define D(r) R[r].d[0]
static void run(u32 stop1, u32 stop2, u32 flag, u64 limit) {      // to the wait at the end of the frame, or (stop2) to a return address
  u32 br = 0; int delay = 0; u64 n0 = ninst;
  for (;;) {
    if (stop2 && PC == stop2) return;
    if (stop1 && PC == stop1 && ninst - n0 > 2 && !delay && !pend) return;
    if (!inv && eie && !delay && !pend && now >= nextv && (M[0x518210] | M[0x51820c])) { answer(); nextv = now + 2000; }
    if (ninst - n0 > limit) die("no end", 0);
    if (PC & 3 || PC >= 0x2000000) die("bad pc", PC);
    u32 w = *(u32 *)(M + PC); cur = idx[PC >> 2]; ninst++; Fn *g = &fn[cur]; g->n++; u64 t0 = now; { u32 l = PC >> 6; if (probe(&IC[l & 127], l)) { g->im++; now += MISS; } }
    int op = w >> 26, rs = w >> 21 & 31, rt = w >> 16 & 31, rd = w >> 11 & 31, sa = w >> 6 & 31, fu = w & 63; s32 im = (s16)w; u32 ui = w & 0xffff; u32 next = PC + 4; int isbr = 0; u32 tgt = 0; int kill = 0; int link = 0, ret = 0;
    // when can it start, and does it share the cycle with the one before
    int kind = op >= 0x1a && op != 0x1c && op != 0x1d && op != 0x18 && op != 0x19 ? 1 : op == 0x1c ? 4 : op == 0x11 ? 2 : op == 0x12 ? 3 : (op == 0 && (fu == 0x18 || fu == 0x19 || fu == 0x1a || fu == 0x1b)) ? 4 : (op == 0 && (fu == 8 || fu == 9)) || op == 1 || (op >= 2 && op <= 7) || (op >= 0x14 && op <= 0x17) ? 5 : 0;
    { u64 need = now; int a1 = op == 0x31 || op == 0x39 || op == 0x36 || op == 0x3e || kind == 1 || op == 0 || kind == 5 || (op >= 8 && op < 15) || op == 0x18 || op == 0x19 || op == 0x1c; if (a1 && op != 2 && op != 3 && rdy[rs] > need) need = rdy[rs]; int st = op >= 0x28 && op <= 0x2e || op == 0x1f || op == 0x3f || op == 0 || op == 4 || op == 5 || op == 0x14 || op == 0x15 || op == 0x1c; if (st && rdy[rt] > need) need = rdy[rt]; if (op == 0x39 && frdy[rt] > need) need = frdy[rt]; if (op == 0x11 && rs >= 16) { if (frdy[rd] > need) need = frdy[rd]; if (frdy[rt] > need && fu != 7 && fu != 6 && fu != 5) need = frdy[rt]; } if (op == 0 && (fu == 0x10 || fu == 0x12) && hlr > need) need = hlr;
      if ((op == 0x12 || op == 0x36 || op == 0x3e) && vubusy > need) { vwait += vubusy - need; need = vubusy; }
      if (need == now && slotcyc == now && slot == 1 && (kind != slotkind || kind == 0) && !(kind == 4 && slotkind == 4) && !(kind == 1 && slotkind == 1)) { slot = 2; } else { if (need == slotcyc) need++; now = need; slot = 1; slotcyc = now; slotkind = kind; } }
    switch (op) {
    case 0: switch (fu) {
      case 0: D(rd) = SX(W(rt) << sa); break; case 2: D(rd) = SX(W(rt) >> sa); break; case 3: D(rd) = SX((s32)W(rt) >> sa); break; case 4: D(rd) = SX(W(rt) << (W(rs) & 31)); break; case 6: D(rd) = SX(W(rt) >> (W(rs) & 31)); break; case 7: D(rd) = SX((s32)W(rt) >> (W(rs) & 31)); break;
      case 8: isbr = 1; tgt = W(rs); ret = rs == 31; break; case 9: { u32 t = W(rs); isbr = 1; tgt = t; link = 1; D(rd) = PC + 8; break; } case 0xa: if (!D(rt)) D(rd) = D(rs); break; case 0xb: if (D(rt)) D(rd) = D(rs); break; case 0xc: syscall_(); break; case 0xd: die("break", w); case 0xf: break;
      case 0x10: D(rd) = HI.d[0]; break; case 0x11: HI.d[0] = D(rs); break; case 0x12: D(rd) = LO.d[0]; break; case 0x13: LO.d[0] = D(rs); break; case 0x14: D(rd) = D(rt) << (D(rs) & 63); break; case 0x16: D(rd) = D(rt) >> (D(rs) & 63); break; case 0x17: D(rd) = (s64)D(rt) >> (D(rs) & 63); break;
      case 0x18: { s64 p = (s64)(s32)W(rs) * (s32)W(rt); LO.d[0] = SX(p); HI.d[0] = SX(p >> 32); if (rd) { D(rd) = LO.d[0]; rdy[rd] = now + 4; } hlr = now + 4; break; } case 0x19: { u64 p = (u64)W(rs) * W(rt); LO.d[0] = SX(p); HI.d[0] = SX(p >> 32); if (rd) { D(rd) = LO.d[0]; rdy[rd] = now + 4; } hlr = now + 4; break; }
      case 0x1a: { s32 a = W(rs), b = W(rt); hlr = now + 37; if (b == 0) { LO.d[0] = SX(a < 0 ? 1 : -1); HI.d[0] = SX(a); } else if (a == INT32_MIN && b == -1) { LO.d[0] = SX(a); HI.d[0] = 0; } else { LO.d[0] = SX(a / b); HI.d[0] = SX(a % b); } break; } case 0x1b: { u32 a = W(rs), b = W(rt); hlr = now + 37; if (!b) { LO.d[0] = ~0ull; HI.d[0] = SX(a); } else { LO.d[0] = SX(a / b); HI.d[0] = SX(a % b); } break; }
      case 0x20: case 0x21: D(rd) = SX(W(rs) + W(rt)); break; case 0x22: case 0x23: D(rd) = SX(W(rs) - W(rt)); break; case 0x24: D(rd) = D(rs) & D(rt); break; case 0x25: D(rd) = D(rs) | D(rt); break; case 0x26: D(rd) = D(rs) ^ D(rt); break; case 0x27: D(rd) = ~(D(rs) | D(rt)); break; case 0x28: D(rd) = SA; break; case 0x29: SA = W(rs); break;
      case 0x2a: D(rd) = (s64)D(rs) < (s64)D(rt); break; case 0x2b: D(rd) = D(rs) < D(rt); break; case 0x2c: case 0x2d: D(rd) = D(rs) + D(rt); break; case 0x2e: case 0x2f: D(rd) = D(rs) - D(rt); break;
      case 0x38: D(rd) = D(rt) << sa; break; case 0x3a: D(rd) = D(rt) >> sa; break; case 0x3b: D(rd) = (s64)D(rt) >> sa; break; case 0x3c: D(rd) = D(rt) << (sa + 32); break; case 0x3e: D(rd) = D(rt) >> (sa + 32); break; case 0x3f: D(rd) = (s64)D(rt) >> (sa + 32); break; default: die("special", w); } break;
    case 1: { int c; s64 v = D(rs); switch (rt) { case 0: case 2: case 0x10: case 0x12: c = v < 0; break; case 1: case 3: case 0x11: case 0x13: c = v >= 0; break; case 0x18: SA = ((W(rs) & 15) ^ (ui & 15)) * 8; goto done; case 0x19: SA = ((W(rs) & 7) ^ (ui & 7)) * 16; goto done; default: die("regimm", w); return; } if (rt & 0x10) { D(31) = PC + 8; link = 1; } if (c) { isbr = 1; tgt = PC + 4 + im * 4; } else { link = 0; if (rt & 2) kill = 1; } break; }
    case 2: isbr = 1; tgt = (PC & 0xf0000000) | (w & 0x3ffffff) << 2; break; case 3: isbr = 1; link = 1; tgt = (w & 0x3ffffff) << 2; D(31) = PC + 8; break;
    case 4: case 0x14: if (D(rs) == D(rt)) { isbr = 1; tgt = PC + 4 + im * 4; } else kill = op > 7; break; case 5: case 0x15: if (D(rs) != D(rt)) { isbr = 1; tgt = PC + 4 + im * 4; } else kill = op > 7; break; case 6: case 0x16: if ((s64)D(rs) <= 0) { isbr = 1; tgt = PC + 4 + im * 4; } else kill = op > 7; break; case 7: case 0x17: if ((s64)D(rs) > 0) { isbr = 1; tgt = PC + 4 + im * 4; } else kill = op > 7; break;
    case 8: case 9: D(rt) = SX(W(rs) + im); break; case 10: D(rt) = (s64)D(rs) < im; break; case 11: D(rt) = D(rs) < (u64)(s64)im; break; case 12: D(rt) = D(rs) & ui; break; case 13: D(rt) = D(rs) | ui; break; case 14: D(rt) = D(rs) ^ ui; break; case 15: D(rt) = SX(ui << 16); break; case 0x18: case 0x19: D(rt) = D(rs) + (s64)im; break;
    case 0x10: if (rs == 0) { D(rt) = rd == 9 ? SX((u32)now) : rd == 12 ? 0x70020c01 | eie << 16 : 0; } else if (rs == 4 || rs == 8) ; else if (rs == 0x10 && (fu == 0x38 || fu == 0x39)) eie = fu == 0x38; else die("cop0", w); break;
    case 0x11: if (rs == 0) { D(rt) = SX(F[rd]); rdy[rt] = now + 2; } else if (rs == 4) { F[rd] = W(rt); frdy[rd] = now + 2; } else if (rs == 2) D(rt) = rd == 31 ? SX(FC) : 0x2e30; else if (rs == 6) { if (rd == 31) FC = W(rt); } else if (rs == 8) { int c = (FC >> 23 & 1) == (rt & 1); if (c) { isbr = 1; tgt = PC + 4 + im * 4; } else kill = rt >> 1 & 1; }
      else if (rs == 0x14) { if (fu != 0x20) die("cop1 w", w); float f = (float)(s32)F[rd]; memcpy(&F[sa], &f, 4); frdy[sa] = now + 4; }
      else { double a = fi(F[rd]), c = fi(F[rt]); u32 o; int lat = 4; switch (fu) { case 0: o = fo(a + c); break; case 1: o = fo(a - c); break; case 2: o = fo(a * c); break; case 3: o = c == 0 ? ((F[rd] ^ F[rt]) & 0x80000000) | 0x7f7fffff : fo(a / c); lat = 8; break; case 4: o = fo(sqrt(fabs(c))); lat = 8; break; case 5: o = F[rd] & 0x7fffffff; lat = 1; break; case 6: o = F[rd]; lat = 1; break; case 7: o = F[rd] ^ 0x80000000; lat = 1; break; case 0x16: o = c == 0 ? 0x7f7fffff : fo(a / sqrt(fabs(c))); lat = 14; break;
          case 0x18: ACC = fo(a + c); goto done; case 0x19: ACC = fo(a - c); goto done; case 0x1a: ACC = fo(a * c); goto done; case 0x1c: o = fo((double)fi(ACC) + fi(fo(a * c))); break; case 0x1d: o = fo((double)fi(ACC) - fi(fo(a * c))); break; case 0x1e: ACC = fo((double)fi(ACC) + fi(fo(a * c))); goto done; case 0x1f: ACC = fo((double)fi(ACC) - fi(fo(a * c))); goto done;
          case 0x24: o = a >= 2147483647. ? 0x7fffffff : a <= -2147483648. ? 0x80000000 : (u32)(s32)a; break; case 0x28: o = a > c ? F[rd] : F[rt]; break; case 0x29: o = a < c ? F[rd] : F[rt]; break; case 0x30: FC &= ~(1u << 23); goto done; case 0x32: FC = (FC & ~(1u << 23)) | (a == c) << 23; goto done; case 0x34: FC = (FC & ~(1u << 23)) | (a < c) << 23; goto done; case 0x36: FC = (FC & ~(1u << 23)) | (a <= c) << 23; goto done; default: die("cop1", w); return; }
        F[sa] = o; frdy[sa] = now + lat; if (lat >= 8) now += 0; } break;
    case 0x12: if (rs & 16) { int f2 = w & 63; if (f2 < 0x30) vupper(w); else if (f2 == 0x38) vrun((w >> 6 & 0x7fff) * 8); else if (f2 == 0x39) vrun(VC[27] * 8); else if (f2 < 0x3c) vint(w); else { u32 id = (w >> 4 & 0x7c) | (w & 3); if (id < 0x30) vupper(w); else vlow2(w, id); } }
      else if (rs == 1) R[rt] = VF[rd]; else if (rs == 5) { if (rd) VF[rd] = R[rt]; } else if (rs == 2) D(rt) = rd < 16 ? VI[rd] : rd == 29 ? 0 : SX(VC[rd]); else if (rs == 6) { if (rd < 16) { if (rd) VI[rd] = W(rt); } else if (rd == 20) VC[20] = 0x3f800000 | (W(rt) & 0x7fffff); else if (rd != 17 && rd != 26 && rd != 29) VC[rd] = W(rt); } else if (rs == 8) { if (!(rt & 1)) { isbr = 1; tgt = PC + 4 + im * 4; } else kill = rt >> 1 & 1; } else die("cop2", w); break;
    case 0x1a: { u32 a = W(rs) + im; static const u64 mk[8] = {0x00ffffffffffffff, 0x0000ffffffffffff, 0x000000ffffffffff, 0x00000000ffffffff, 0xffffff, 0xffff, 0xff, 0}; u64 m = RD(u64, a & ~7); int s = a & 7; D(rt) = (D(rt) & mk[s]) | m << (56 - 8 * s); break; }
    case 0x1b: { u32 a = W(rs) + im; u64 m = RD(u64, a & ~7); int s = a & 7; D(rt) = (s ? D(rt) & ~0ull << (64 - 8 * s) : 0) | m >> 8 * s; break; }
    case 0x2c: { u32 a = W(rs) + im; int s = a & 7; u64 m = RD(u64, a & ~7); m = (s == 7 ? 0 : m & ~0ull << (8 * s + 8)) | D(rt) >> (56 - 8 * s); WR(u64, a & ~7, m); break; } case 0x2d: { u32 a = W(rs) + im; int s = a & 7; u64 m = RD(u64, a & ~7); m = (m & ((1ull << 8 * s) - 1)) | D(rt) << 8 * s; WR(u64, a & ~7, m); break; }
    case 0x22: { u32 a = W(rs) + im; int s = a & 3; u32 m = RD(u32, a & ~3); D(rt) = SX((s == 3 ? 0 : W(rt) & (0xffffffu >> 8 * s)) | m << (24 - 8 * s)); break; } case 0x26: { u32 a = W(rs) + im; int s = a & 3; u32 m = RD(u32, a & ~3); if (!s) D(rt) = SX(m); else W(rt) = (W(rt) & 0xffffff00u << (24 - 8 * s)) | m >> 8 * s; break; }
    case 0x2a: { u32 a = W(rs) + im; int s = a & 3; u32 m = RD(u32, a & ~3); m = (s == 3 ? 0 : m & 0xffffff00u << 8 * s) | W(rt) >> (24 - 8 * s); WR(u32, a & ~3, m); break; } case 0x2e: { u32 a = W(rs) + im; int s = a & 3; u32 m = RD(u32, a & ~3); m = (m & ((1u << 8 * s) - 1)) | W(rt) << 8 * s; WR(u32, a & ~3, m); break; }
    case 0x1e: case 0x36: { u32 a = (W(rs) + im) & ~15; u8 *p = at(a, 0); Q q; if (p) memcpy(&q, p, 16); else { q.d[0] = hwread(a); q.d[1] = 0; } if (op == 0x1e) { R[rt] = q; rdy[rt] = now + 2; } else if (rt) VF[rt] = q; break; }
    case 0x1f: case 0x3e: { u32 a = (W(rs) + im) & ~15; u8 *p = at(a, 1); if (p) memcpy(p, op == 0x1f ? &R[rt] : &VF[rt], 16); else hwwrite(a, W(rt)); break; }
    case 0x20: D(rt) = (s64)RD(s8, W(rs) + im); rdy[rt] = now + 2; break; case 0x21: D(rt) = (s64)RD(s16, W(rs) + im); rdy[rt] = now + 2; break; case 0x23: D(rt) = (s64)RD(s32, W(rs) + im); rdy[rt] = now + 2; break; case 0x24: D(rt) = RD(u8, W(rs) + im); rdy[rt] = now + 2; break; case 0x25: D(rt) = RD(u16, W(rs) + im); rdy[rt] = now + 2; break; case 0x27: D(rt) = RD(u32, W(rs) + im); rdy[rt] = now + 2; break; case 0x37: { u32 a = W(rs) + im; u8 *p = at(a, 0); D(rt) = p ? *(u64 *)p : hwread(a); rdy[rt] = now + 2; break; }
    case 0x28: WR(u8, W(rs) + im, W(rt)); break; case 0x29: WR(u16, W(rs) + im, W(rt)); break; case 0x2b: WR(u32, W(rs) + im, W(rt)); break; case 0x3f: { u32 a = W(rs) + im; u8 *p = at(a, 1); if (p) *(u64 *)p = D(rt); else hwwrite(a, W(rt)); break; } case 0x33: break; case 0x2f: { u32 a = W(rs) + im; now += 6; if (rt == 0x14 || rt == 0x16) DC[a >> 6 & 63].tag[a & 1] = ~0u; else if (rt == 0x18 || rt == 0x1a || rt == 0x1c) { u32 l = (a & 0x1ffffff) >> 6; for (int y = 0; y < 2; y++) if (DC[l & 63].tag[y] == l && rt != 0x1c) DC[l & 63].tag[y] = ~0u; } break; }
    case 0x31: { u32 a = W(rs) + im; F[rt] = RD(u32, a); frdy[rt] = now + 2; break; } case 0x39: WR(u32, W(rs) + im, F[rt]); break;
    case 0x1c: { Q a = R[rs], b = R[rt], o = {{0, 0}}; int wr = 1;
      switch (fu) { case 0: { s64 p = (s64)((u64)HI.w[0] << 32 | LO.w[0]) + (s64)(s32)a.w[0] * (s32)b.w[0]; LO.d[0] = SX(p); HI.d[0] = SX(p >> 32); if (rd) D(rd) = LO.d[0]; wr = 0; hlr = now + 4; break; } case 1: { u64 p = ((u64)HI.w[0] << 32 | LO.w[0]) + (u64)a.w[0] * b.w[0]; LO.d[0] = SX(p); HI.d[0] = SX(p >> 32); if (rd) D(rd) = LO.d[0]; wr = 0; break; }
        case 0x10: D(rd) = HI.d[1]; wr = 0; break; case 0x11: HI.d[1] = D(rs); wr = 0; break; case 0x12: D(rd) = LO.d[1]; wr = 0; break; case 0x13: LO.d[1] = D(rs); wr = 0; break; case 0x18: { s64 p = (s64)(s32)a.w[0] * (s32)b.w[0]; LO.d[1] = SX(p); HI.d[1] = SX(p >> 32); if (rd) D(rd) = LO.d[1]; wr = 0; break; } case 0x19: { u64 p = (u64)a.w[0] * b.w[0]; LO.d[1] = SX(p); HI.d[1] = SX(p >> 32); if (rd) D(rd) = LO.d[1]; wr = 0; break; }
        case 0x1a: { s32 x = a.w[0], y = b.w[0]; if (y) { LO.d[1] = SX(x / y); HI.d[1] = SX(x % y); } wr = 0; break; } case 0x1b: { u32 x = a.w[0], y = b.w[0]; if (y) { LO.d[1] = SX(x / y); HI.d[1] = SX(x % y); } wr = 0; break; } case 4: for (int c = 0; c < 2; c++) { u32 x = a.w[c]; o.w[c] = (x >> 31 ? __builtin_clz(~x | 1) - (x == ~0u ? 0 : 0) : __builtin_clz(x | 1)) - 1; } D(rd) = o.d[0]; wr = 0; break;
        case 0x30: switch (sa) { case 0: o.w[0] = LO.w[0]; o.w[1] = HI.w[0]; o.w[2] = LO.w[2]; o.w[3] = HI.w[2]; break; case 1: o.w[0] = LO.w[1]; o.w[1] = HI.w[1]; o.w[2] = LO.w[3]; o.w[3] = HI.w[3]; break; case 3: o.h[0] = LO.h[0]; o.h[1] = LO.h[2]; o.h[2] = HI.h[0]; o.h[3] = HI.h[2]; o.h[4] = LO.h[4]; o.h[5] = LO.h[6]; o.h[6] = HI.h[4]; o.h[7] = HI.h[6]; break; default: die("pmfhl", w); } break;
        case 0x34: for (int c = 0; c < 8; c++) o.h[c] = b.h[c] << (sa & 15); break; case 0x36: for (int c = 0; c < 8; c++) o.h[c] = b.h[c] >> (sa & 15); break; case 0x37: for (int c = 0; c < 8; c++) o.h[c] = (s16)b.h[c] >> (sa & 15); break; case 0x3c: for (int c = 0; c < 4; c++) o.w[c] = b.w[c] << sa; break; case 0x3e: for (int c = 0; c < 4; c++) o.w[c] = b.w[c] >> sa; break; case 0x3f: for (int c = 0; c < 4; c++) o.w[c] = (s32)b.w[c] >> sa; break;
        case 8: switch (sa) { case 6: for (int c = 0; c < 8; c++) o.h[c] = (s16)a.h[c] > (s16)b.h[c] ? 0xffff : 0; break; case 7: for (int c = 0; c < 8; c++) o.h[c] = (s16)a.h[c] > (s16)b.h[c] ? a.h[c] : b.h[c]; break; case 0: for (int c = 0; c < 4; c++) o.w[c] = a.w[c] + b.w[c]; break; case 1: for (int c = 0; c < 4; c++) o.w[c] = a.w[c] - b.w[c]; break; case 2: for (int c = 0; c < 4; c++) o.w[c] = (s32)a.w[c] > (s32)b.w[c] ? ~0u : 0; break; case 3: for (int c = 0; c < 4; c++) o.w[c] = (s32)a.w[c] > (s32)b.w[c] ? a.w[c] : b.w[c]; break; case 4: for (int c = 0; c < 8; c++) o.h[c] = a.h[c] + b.h[c]; break; case 5: for (int c = 0; c < 8; c++) o.h[c] = a.h[c] - b.h[c]; break; case 8: for (int c = 0; c < 16; c++) o.b[c] = a.b[c] + b.b[c]; break;
            case 18: o.w[0] = b.w[0]; o.w[1] = a.w[0]; o.w[2] = b.w[1]; o.w[3] = a.w[1]; break; case 19: o.w[0] = b.w[0]; o.w[1] = b.w[2]; o.w[2] = a.w[0]; o.w[3] = a.w[2]; break; case 22: for (int c = 0; c < 4; c++) { o.h[2 * c] = b.h[c]; o.h[2 * c + 1] = a.h[c]; } break; case 23: for (int c = 0; c < 4; c++) { o.h[c] = b.h[2 * c]; o.h[c + 4] = a.h[2 * c]; } break; case 26: for (int c = 0; c < 8; c++) { o.b[2 * c] = b.b[c]; o.b[2 * c + 1] = a.b[c]; } break; case 27: for (int c = 0; c < 8; c++) { o.b[c] = b.b[2 * c]; o.b[c + 8] = a.b[2 * c]; } break; case 9: for (int c = 0; c < 16; c++) o.b[c] = a.b[c] - b.b[c]; break; case 10: for (int c = 0; c < 16; c++) o.b[c] = (s8)a.b[c] > (s8)b.b[c] ? 0xff : 0; break; case 20: case 21: for (int c = 0; c < 8; c++) { int v = sa == 20 ? (s16)a.h[c] + (s16)b.h[c] : (s16)a.h[c] - (s16)b.h[c]; o.h[c] = v > 32767 ? 32767 : v < -32768 ? -32768 : v; } break; case 24: case 25: for (int c = 0; c < 16; c++) { int v = sa == 24 ? (s8)a.b[c] + (s8)b.b[c] : (s8)a.b[c] - (s8)b.b[c]; o.b[c] = v > 127 ? 127 : v < -128 ? -128 : v; } break; case 16: case 17: for (int c = 0; c < 4; c++) { s64 v = sa == 16 ? (s64)(s32)a.w[c] + (s32)b.w[c] : (s64)(s32)a.w[c] - (s32)b.w[c]; o.w[c] = v > INT32_MAX ? INT32_MAX : v < INT32_MIN ? INT32_MIN : (s32)v; } break; default: die("mmi0", w); } break;
        case 0x28: switch (sa) { case 5: for (int c = 0; c < 8; c++) { int v = (s16)b.h[c]; o.h[c] = v == -32768 ? 32767 : v < 0 ? -v : v; } break; case 1: for (int c = 0; c < 4; c++) o.w[c] = (s32)b.w[c] < 0 ? -b.w[c] : b.w[c]; break; case 2: for (int c = 0; c < 4; c++) o.w[c] = a.w[c] == b.w[c] ? ~0u : 0; break; case 3: for (int c = 0; c < 4; c++) o.w[c] = (s32)a.w[c] < (s32)b.w[c] ? a.w[c] : b.w[c]; break; case 16: for (int c = 0; c < 4; c++) { u64 s = (u64)a.w[c] + b.w[c]; o.w[c] = s >> 32 ? ~0u : (u32)s; } break; case 18: o.w[0] = b.w[2]; o.w[1] = a.w[2]; o.w[2] = b.w[3]; o.w[3] = a.w[3]; break; case 22: for (int c = 0; c < 4; c++) { o.h[2 * c] = b.h[c + 4]; o.h[2 * c + 1] = a.h[c + 4]; } break; case 26: for (int c = 0; c < 8; c++) { o.b[2 * c] = b.b[c + 8]; o.b[2 * c + 1] = a.b[c + 8]; } break; case 27: { u8 t[32]; memcpy(t, &b, 16); memcpy(t + 16, &a, 16); memcpy(&o, t + (SA / 8 & 15), 16); break; } case 24: for (int c = 0; c < 16; c++) { int v = a.b[c] + b.b[c]; o.b[c] = v > 255 ? 255 : v; } break; case 25: for (int c = 0; c < 16; c++) { int v = a.b[c] - b.b[c]; o.b[c] = v < 0 ? 0 : v; } break; case 20: for (int c = 0; c < 8; c++) { int v = a.h[c] + b.h[c]; o.h[c] = v > 65535 ? 65535 : v; } break; case 21: for (int c = 0; c < 8; c++) { int v = a.h[c] - b.h[c]; o.h[c] = v < 0 ? 0 : v; } break; case 17: for (int c = 0; c < 4; c++) o.w[c] = a.w[c] < b.w[c] ? 0 : a.w[c] - b.w[c]; break; case 6: for (int c = 0; c < 8; c++) o.h[c] = a.h[c] == b.h[c] ? 0xffff : 0; break; case 7: for (int c = 0; c < 8; c++) o.h[c] = (s16)a.h[c] < (s16)b.h[c] ? a.h[c] : b.h[c]; break; case 10: for (int c = 0; c < 16; c++) o.b[c] = a.b[c] == b.b[c] ? 0xff : 0; break; default: die("mmi1", w); } break;
        case 9: switch (sa) { case 17: for (int c = 0; c < 4; c++) o.w[c] = (s32)(s16)a.h[2 * c] * (s16)b.h[2 * c] + (s32)(s16)a.h[2 * c + 1] * (s16)b.h[2 * c + 1]; LO.w[0] = o.w[0]; HI.w[0] = o.w[1]; LO.w[2] = o.w[2]; HI.w[2] = o.w[3]; rdy[rd] = now + 4; break; case 8: o = HI; break; case 9: o = LO; break; case 12: for (int c = 0; c < 2; c++) { s64 p = (s64)(s32)a.w[2 * c] * (s32)b.w[2 * c]; LO.d[c] = SX(p); HI.d[c] = SX(p >> 32); o.d[c] = p; } break; case 14: o.d[0] = b.d[0]; o.d[1] = a.d[0]; break; case 18: o.d[0] = a.d[0] & b.d[0]; o.d[1] = a.d[1] & b.d[1]; break; case 19: o.d[0] = a.d[0] ^ b.d[0]; o.d[1] = a.d[1] ^ b.d[1]; break;
            case 16: { s32 p[8]; for (int c = 0; c < 8; c++) p[c] = (s32)(s16)a.h[c] * (s16)b.h[c]; LO.w[0] += p[0]; LO.w[1] += p[1]; HI.w[0] += p[2]; HI.w[1] += p[3]; LO.w[2] += p[4]; LO.w[3] += p[5]; HI.w[2] += p[6]; HI.w[3] += p[7]; o.w[0] = LO.w[0]; o.w[1] = HI.w[0]; o.w[2] = LO.w[2]; o.w[3] = HI.w[2]; break; }
            case 28: { s32 p[8]; for (int c = 0; c < 8; c++) p[c] = (s32)(s16)a.h[c] * (s16)b.h[c]; LO.w[0] = p[0]; LO.w[1] = p[1]; HI.w[0] = p[2]; HI.w[1] = p[3]; LO.w[2] = p[4]; LO.w[3] = p[5]; HI.w[2] = p[6]; HI.w[3] = p[7]; o.w[0] = LO.w[0]; o.w[1] = HI.w[0]; o.w[2] = LO.w[2]; o.w[3] = HI.w[2]; break; }
            case 30: o = b; o.w[0] = b.w[2]; o.w[2] = b.w[0]; break; case 31: o.w[0] = b.w[1]; o.w[1] = b.w[2]; o.w[2] = b.w[0]; o.w[3] = b.w[3]; break; case 10: for (int c = 0; c < 4; c++) { o.h[2 * c] = b.h[c]; o.h[2 * c + 1] = a.h[c + 4]; } break; case 27: for (int c = 0; c < 4; c++) { o.h[c] = b.h[3 - c]; o.h[c + 4] = b.h[7 - c]; } break; case 26: o = b; o.h[0] = b.h[2]; o.h[2] = b.h[0]; o.h[4] = b.h[6]; o.h[6] = b.h[4]; break; default: die("mmi2", w); } break;
        case 0x29: switch (sa) { case 8: HI = a; wr = 0; break; case 9: LO = a; wr = 0; break; case 10: for (int c = 0; c < 4; c++) { o.h[2 * c] = b.h[2 * c]; o.h[2 * c + 1] = a.h[2 * c]; } break; case 14: o.d[0] = a.d[1]; o.d[1] = b.d[1]; break; case 18: o.d[0] = a.d[0] | b.d[0]; o.d[1] = a.d[1] | b.d[1]; break; case 19: o.d[0] = ~(a.d[0] | b.d[0]); o.d[1] = ~(a.d[1] | b.d[1]); break; case 26: o = b; o.h[1] = b.h[2]; o.h[2] = b.h[1]; o.h[5] = b.h[6]; o.h[6] = b.h[5]; break; case 27: for (int c = 0; c < 4; c++) { o.h[c] = b.h[0]; o.h[c + 4] = b.h[4]; } break; case 30: o = b; o.w[1] = b.w[2]; o.w[2] = b.w[1]; break; default: die("mmi3", w); } break;
        default: die("mmi", w); }
      if (wr) R[rd] = o; break; }
    default: die("op", w); }
    done: R[0].d[0] = R[0].d[1] = 0; rdy[0] = 0; g->cyc += now - t0;
    if (delay) { delay = 0; if (isbr) die("branch in delay slot", w); PC = br; }
    else PC = next;
    if (kill) PC += 4;
    if (isbr) { delay = 1; br = tgt; if (link) pend = 1; else if (ret) pend = 2; else pend = 0; continue; }
    if (pend) { if (pend == 1) push(PC, R[31].w[0]); else popto(PC); pend = 0; } } }
static void nest(u32 fn_, u32 a0) {      // run one of the game's interrupt routines on a stack of its own
    Q K[32]; memcpy(K, R, 512); Q h = HI, l = LO; u32 kf[32], pc = PC, ka = ACC, kc = FC, sa = SA; memcpy(kf, F, 128); int kn = nst, kc2 = cur; inv = 1; R[29].d[0] = 0x81000; R[31].d[0] = 0x80ff0; R[4].d[0] = a0; R[28].d[0] = 0x51b7f0; PC = fn_; push(fn_, 0x80ff0); run(0, 0x80ff0, 0, 3000000); while (nst > kn) popto(0x80ff0), nst = kn; memcpy(R, K, 512); HI = h; LO = l; memcpy(F, kf, 128); ACC = ka; FC = kc; SA = sa; PC = pc; cur = kc2; pend = 0; eie = 1; inv = 0; slotcyc = 0; }
static void answer(void) { if (M[0x518210]) nest(0x160620, 1); if (M[0x51820c]) { M[0x5181e8] = 0xff; M[0x5181e8] = 1; nest(0x160c60, 2); } }
static void *load(const char *d, const char *n, size_t z, void *to) { char p[600]; snprintf(p, 600, "%s/%s", d, n); FILE *f = fopen(p, "rb"); if (!f) { fprintf(stderr, "no %s\n", p); exit(2); } if (!to) to = calloc(1, z); size_t k = fread(to, 1, z, f); (void)k; fclose(f); return to; }
int main(int ac, char **av) {      // eesim FOLDER FRAMES WARM MISS [dump]    the folder: ee.bin sp.bin vu0c.bin vu0d.bin regs.bin (frame.py) fns.bin (u32 count, u32 addresses)
  fesetround(FE_TOWARDZERO); const char *d = av[1]; int frames = atoi(av[2]), warm = atoi(av[3]); if (ac > 4) MISS = atoi(av[4]);
  M = load(d, "ee.bin", 0x2000000 + 64, 0); SP = load(d, "sp.bin", 0x4000 + 64, 0); V0C = load(d, "vu0c.bin", 0x1000 + 64, 0); V0D = load(d, "vu0d.bin", 0x1000 + 64, 0); u32 *g = load(d, "regs.bin", 4096, 0); pcm = calloc(0x800000, 4);
  memcpy(R, g, 512); memcpy(&HI, g + 128, 16); memcpy(&LO, g + 132, 16); PC = g[136]; SA = g[137]; memcpy(F, g + 144, 128); FC = g[176]; ACC = g[177]; memcpy(VF, g + 192, 512); memcpy(&VA, g + 320, 16); for (int k = 0; k < 16; k++) VI[k] = g[324 + k]; for (int k = 16; k < 32; k++) VC[k] = g[324 + k];
  VF[0].w[0] = VF[0].w[1] = VF[0].w[2] = 0; VF[0].w[3] = 0x3f800000; u32 *a = load(d, "fns.bin", 60000 * 4, 0); nf = a[0]; idx = calloc(0x800000, 4); fn[0].addr = 0; for (int k = 1; k <= nf; k++) { fn[k].addr = a[k]; u32 e = k < nf ? a[k + 1] : a[k] + 4; for (u32 x = a[k]; x < e && x < 0x2000000; x += 4) idx[x >> 2] = k; }
  run(0x114870, 0, 0, 100000000); u64 tot = 0, worst = 0;
  for (int f = 0; f < warm + frames; f++) {
    if (f == warm) { for (int k = 0; k <= nf; k++) { u32 ad = fn[k].addr; memset(&fn[k], 0, sizeof(Fn)); fn[k].addr = ad; } memset(dmab, 0, sizeof dmab); memset(dmac, 0, sizeof dmac); memset(sysc, 0, sizeof sysc); memset(pcm, 0, 0x800000 * 4); memset(regionm, 0, sizeof regionm); vuinst = vucyc = vwait = 0; nst = 0; ninst = 0; }
    u64 t = now, n = ninst; run(0x114870, 0, 0, 100000000); t = now - t; if (f >= warm) { tot += t; if (t > worst) worst = t; printf("frame %d instructions %llu cycles %llu ms %.3f loops %u\n", f, ninst - n, t, t / 294912., 0u); } }
  printf("total frames %d cycles %.0f worst %llu vu0 instructions %llu cycles %llu waited %llu\n", frames, (double)tot / frames, worst, vuinst / frames, vucyc / frames, vwait / frames);
  printf("reads %llu\n", reads); for (int c = 0; c < 10; c++) if (dmac[c]) printf("dma %d starts %.1f bytes %.0f\n", c, (double)dmac[c] / frames, (double)dmab[c] / frames); for (int c = 0; c < 256; c++) if (sysc[c]) printf("sys %d %.2f\n", c, (double)sysc[c] / frames);
  for (int k = 0; k <= nf; k++) if (fn[k].n) printf("fn %08x %.2f %.1f %.1f %.2f %.2f %.1f %.1f\n", fn[k].addr, (double)fn[k].calls / frames, (double)fn[k].n / frames, (double)fn[k].cyc / frames, (double)fn[k].im / frames, (double)fn[k].dm / frames, (double)fn[k].inc / frames, (double)fn[k].vu / frames);
  for (int k = 0; k < 64; k++) if (regionm[k]) printf("region %07x %.1f\n", k << 19, (double)regionm[k] / frames); for (u32 k = 0; k < 0x800000; k++) if (pcm[k] > 3u * frames) printf("pc %08x %.1f\n", k * 4, (double)pcm[k] / frames);
  if (ac > 5) { FILE *f = fopen(av[5], "wb"); fwrite(M, 1, 0x2000000, f); fclose(f); } return 0; }
