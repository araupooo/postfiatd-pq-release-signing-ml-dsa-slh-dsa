/* bench_release_sig.c - ML-DSA (FIPS 204) and SLH-DSA (FIPS 205)
 * release-signing benchmark against liboqs, the candidate library.
 * The pinned postfiatd tree contains no ML-DSA/SLH-DSA code and no
 * release-artifact signing (see docs/source-inventory.md), so these
 * measurements characterise the candidate library, not daemon code.
 * liboqs upstream does not recommend itself for production use.
 * Usage: bench_release_sig [scale]  scale>1 divides iteration counts
 * (smoke mode). Message is a fixed 256-byte manifest-shaped input;
 * keys are freshly generated. Sizes and verdicts are deterministic;
 * timings are machine-specific. Each set checks round-trip, tampered
 * signature rejection, and tampered message rejection.
 * SPDX-License-Identifier: MIT
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <oqs/oqs.h>
#include "bench_common.h"
static size_t scale=1;
static void die(const char *w){fprintf(stderr,"FATAL: %s\n",w);exit(1);}
static size_t iters(size_t full){size_t n=full/scale;return n?n:1;}
struct setdef{const char *name;size_t nk,ns,nv;};
static const struct setdef SETS[]={
 {"ML-DSA-44",200,500,1000},{"ML-DSA-65",200,500,1000},
 {"ML-DSA-87",200,500,1000},
 {"SLH_DSA_PURE_SHA2_128S",20,20,50},
 {"SLH_DSA_PURE_SHA2_128F",50,50,100},
 {"SLH_DSA_PURE_SHA2_192S",20,20,50},
 {"SLH_DSA_PURE_SHA2_192F",50,50,100},
 {"SLH_DSA_PURE_SHA2_256S",20,20,50},
 {"SLH_DSA_PURE_SHA2_256F",50,50,100},
 {"SLH_DSA_PURE_SHAKE_128S",20,20,50},
 {"SLH_DSA_PURE_SHAKE_128F",50,50,100},
 {"SLH_DSA_PURE_SHAKE_192S",20,20,50},
 {"SLH_DSA_PURE_SHAKE_192F",50,50,100},
 {"SLH_DSA_PURE_SHAKE_256S",20,20,50},
 {"SLH_DSA_PURE_SHAKE_256F",50,50,100},
};
static void bench_sig(const struct setdef *d){
    OQS_SIG *sig=OQS_SIG_new(d->name);
    uint8_t *pk,*sk,*signature,msg[256],bad[256];
    size_t siglen=0,i,nk=iters(d->nk),ns=iters(d->ns),nv=iters(d->nv);
    size_t cap=nv>ns?nv:ns; if(nk>cap)cap=nk;
    uint64_t *t=malloc(sizeof(uint64_t)*cap);
    if(!sig||!t)die("OQS_SIG_new/malloc failed (set unavailable?)");
    pk=malloc(sig->length_public_key);sk=malloc(sig->length_secret_key);
    signature=malloc(sig->length_signature);
    if(!pk||!sk||!signature)die("malloc failed");
    for(i=0;i<sizeof(msg);i++)msg[i]=(uint8_t)(i*7+3);
    memcpy(bad,msg,sizeof(msg));bad[0]^=1;
    printf("parameter_set: %s\n",d->name);
    printf("sizes_bytes: public_key=%zu secret_key=%zu signature=%zu\n",
           sig->length_public_key,sig->length_secret_key,
           sig->length_signature);
    if(OQS_SIG_keypair(sig,pk,sk)!=OQS_SUCCESS)die("keypair");
    if(OQS_SIG_sign(sig,signature,&siglen,msg,sizeof(msg),sk)!=OQS_SUCCESS)
        die("sign");
    if(siglen!=sig->length_signature)die("unexpected signature length");
    if(OQS_SIG_verify(sig,msg,sizeof(msg),signature,siglen,pk)!=OQS_SUCCESS)
        die("verify of valid signature failed");
    signature[0]^=1;
    if(OQS_SIG_verify(sig,msg,sizeof(msg),signature,siglen,pk)==OQS_SUCCESS)
        die("tampered signature verified");
    signature[0]^=1;
    if(OQS_SIG_verify(sig,bad,sizeof(bad),signature,siglen,pk)==OQS_SUCCESS)
        die("tampered message verified");
    printf("round_trip: OK\ntamper_signature_rejected: OK\n"
           "tamper_message_rejected: OK\n");
    bench_print_header();
    for(i=0;i<nk;i++){uint64_t t0=bench_now_ns();
        if(OQS_SIG_keypair(sig,pk,sk)!=OQS_SUCCESS)die("keypair loop");
        t[i]=bench_now_ns()-t0;}
    bench_print_row("keypair",t,nk);
    if(OQS_SIG_sign(sig,signature,&siglen,msg,sizeof(msg),sk)!=OQS_SUCCESS)
        die("sign pre-loop");
    for(i=0;i<ns;i++){uint64_t t0=bench_now_ns();
        if(OQS_SIG_sign(sig,signature,&siglen,msg,sizeof(msg),sk)!=OQS_SUCCESS)
            die("sign loop");
        t[i]=bench_now_ns()-t0;}
    bench_print_row("sign",t,ns);
    for(i=0;i<nv;i++){uint64_t t0=bench_now_ns();
        if(OQS_SIG_verify(sig,msg,sizeof(msg),signature,siglen,pk)!=OQS_SUCCESS)
            die("verify loop");
        t[i]=bench_now_ns()-t0;}
    bench_print_row("verify",t,nv);
    free(pk);free(sk);free(signature);free(t);OQS_SIG_free(sig);
}
int main(int argc,char **argv){
    size_t i;
    if(argc>1)scale=(size_t)atol(argv[1]);
    if(scale==0)scale=1;
    printf("harness: bench_release_sig scale=%zu message_bytes=256\n",scale);
    printf("parameter_sets: %zu (ML-DSA 3 + SLH-DSA pure 12)\n",
           sizeof(SETS)/sizeof(SETS[0]));
    for(i=0;i<sizeof(SETS)/sizeof(SETS[0]);i++)bench_sig(&SETS[i]);
    printf("ALL_CHECKS: OK\n");
    return 0;
}
