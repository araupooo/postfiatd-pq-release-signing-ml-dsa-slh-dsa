/* release_sign.c - minimal sign/verify file tool over liboqs, used by
 * scripts/drill.py for the hybrid-manifest drill. Keys and signatures
 * are raw binary files in a caller-provided scratch directory; the
 * drill deletes them and never commits secret keys.
 * Usage:
 *   release_sign keygen <alg> <pk-file> <sk-file>
 *   release_sign sign   <alg> <sk-file> <msg-file> <sig-file>
 *   release_sign verify <alg> <pk-file> <msg-file> <sig-file>
 * Exit 0 on success / valid signature, 1 otherwise.
 * SPDX-License-Identifier: MIT
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <oqs/oqs.h>
static uint8_t *readfile(const char *p,size_t *n){
    FILE *f=fopen(p,"rb");uint8_t *b;long sz;
    if(!f)return NULL;
    fseek(f,0,SEEK_END);sz=ftell(f);fseek(f,0,SEEK_SET);
    b=malloc(sz>0?sz:1);
    if(sz>0&&fread(b,1,sz,f)!=(size_t)sz){fclose(f);free(b);return NULL;}
    fclose(f);*n=(size_t)sz;return b;}
static int writefile(const char *p,const uint8_t *b,size_t n){
    FILE *f=fopen(p,"wb");if(!f)return 1;
    if(fwrite(b,1,n,f)!=n){fclose(f);return 1;}
    fclose(f);return 0;}
int main(int argc,char **argv){
    OQS_SIG *sig;uint8_t *pk,*sk,*msg,*signature;size_t n=0,siglen=0;
    if(argc<4){fprintf(stderr,"usage\n");return 2;}
    sig=OQS_SIG_new(argv[2]);
    if(!sig){fprintf(stderr,"unknown/unavailable alg\n");return 2;}
    if(strcmp(argv[1],"keygen")==0&&argc==5){
        pk=malloc(sig->length_public_key);sk=malloc(sig->length_secret_key);
        if(OQS_SIG_keypair(sig,pk,sk)!=OQS_SUCCESS)return 1;
        if(writefile(argv[3],pk,sig->length_public_key))return 1;
        if(writefile(argv[4],sk,sig->length_secret_key))return 1;
        printf("keygen_ok alg=%s public_key=%zu secret_key=%zu\n",argv[2],
               sig->length_public_key,sig->length_secret_key);
        return 0;}
    if(strcmp(argv[1],"sign")==0&&argc==6){
        sk=readfile(argv[3],&n);msg=readfile(argv[4],&n);
        /* re-read msg length correctly */
        {size_t mn=0;uint8_t *m2=readfile(argv[4],&mn);free(msg);msg=m2;n=mn;}
        signature=malloc(sig->length_signature);
        if(!sk||!msg||!signature)return 1;
        if(OQS_SIG_sign(sig,signature,&siglen,msg,n,sk)!=OQS_SUCCESS)return 1;
        if(writefile(argv[5],signature,siglen))return 1;
        printf("sign_ok alg=%s signature=%zu\n",argv[2],siglen);
        return 0;}
    if(strcmp(argv[1],"verify")==0&&argc==6){
        size_t pn=0,mn=0,sn=0;
        pk=readfile(argv[3],&pn);msg=readfile(argv[4],&mn);
        signature=readfile(argv[5],&sn);
        if(!pk||!msg||!signature)return 1;
        if(OQS_SIG_verify(sig,msg,mn,signature,sn,pk)!=OQS_SUCCESS){
            printf("verify_reject alg=%s\n",argv[2]);return 1;}
        printf("verify_ok alg=%s\n",argv[2]);return 0;}
    fprintf(stderr,"usage\n");return 2;
}
