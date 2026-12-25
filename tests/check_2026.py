import random,json,subprocess

random.seed(7)
import os,tempfile
D=os.path.dirname(os.path.abspath(__file__)); B=os.path.join(D,'..','index.html'); R=os.path.join(D,'run.js'); os.chdir(tempfile.mkdtemp())
def slab(x,edges,rates):
    t=0;lo=0
    for e,r in zip(edges+[1e18],rates):
        t+=max(0,min(x,e)-lo)*r; lo=e
    return t
def clamp(x,a,b): return max(a,min(b,x))
def ohp(t):
    if t<=20000:return 0
    for a,b,c,r in((20000,0,300,.06),(36000,300,450,.06),(48000,450,600,.25),(72000,600,750,.25),(200000,750,900,.25)):
        if t>a: v=min(c,b+r*(t-a))
    return v
def calc(i):
    w=i['wage'];se=i['se'];ed=i['elig'];ne=i['non'];cg=i['cg'];pen=i['pen'];oas=i['oas']
    pens=min(w,85000); base=clamp(pens,3500,74600)-3500
    cpp=round(base*.0595,2);cpp2=round(max(0,pens-74600)*.04,2);ei=round(min(w,68900)*.0163,2)
    eic=0 if w<=2000 else ei
    b495=base*.0495;enh=base*.01+max(0,pens-74600)*.04
    tot=pens+se
    s1=max(0,clamp(tot,3500,74600)-max(3500,min(pens,74600))) if se else 0
    s2=max(0,min(tot,85000)-max(pens,74600)) if se else 0
    sebase=s1*.099; se_tot=sebase+s1*.02+s2*.08
    total=w+se+ed*1.38+ne*1.15+max(0,cg)/2+pen+oas
    n1=total-enh-(se_tot-sebase/2)-i['rrsp']
    claw=min(oas,.15*max(0,n1-95323)); net=max(0,n1-claw); ti=net
    # federal
    bpa=16452-1623*clamp((net-181440)/(258482-181440),0,1)
    sr=i['by']<=1961
    age=max(0,9208-.15*max(0,net-46432)) if sr else 0
    sp=max(0,bpa-i['spinc']) if i['spouse'] else 0
    cr=bpa+age+sp+b495+sebase/2+eic+min(1501,w)+min(2000,pen)+(10341 if i['dtc'] else 0)+max(0,i['med']-min(2890,.03*net))
    don=min(i['don'],.75*net); top=min(max(0,don-200),max(0,ti-258482))
    dlow=.14*min(200,don); dc=dlow+.33*top+.29*(max(0,don-200)-top)
    topup=.0714*max(0,.14*cr+dlow-8193.22)
    ft=slab(ti,[58523,117045,181440,258482],[.14,.205,.26,.29,.33])
    fed=max(0,ft-.14*cr-dc-topup-ed*1.38*.150198-ne*1.15*.090301)
    # ontario
    osp=min(11029,max(0,12132-i['spinc'])) if i['spouse'] else 0
    oage=max(0,6342-.15*max(0,net-47210)) if sr else 0
    ocr=12989+oage+osp+b495+sebase/2+eic+min(1796,pen)+(10494 if i['dtc'] else 0)+max(0,i['med']-min(2940,.03*net))
    ot=max(0,slab(ti,[53891,107785,150000,220000],[.0505,.0915,.1116,.1216,.1316])-.0505*ocr-.0505*min(200,don)-.1116*max(0,don-200))
    ot+= .2*max(0,ot-5818)+.36*max(0,ot-7446)
    ot=max(0,ot-ed*1.38*.10-ne*1.15*.029863)
    ot=max(0,ot-max(0,2*(300+554*i['kids'])-ot))
    red=max(0,net-32500, net+i['spinc']-65000 if i['spouse'] else 0)*.05
    ot=max(0,ot-max(0,min(875,.0505*w)-red)); ont=ot+ohp(ti)
    # refundable
    fam=i['spouse'];work=w+se
    a=net+(i['spinc'] if fam else 0)
    cwb=max(0,min(.27*max(0,work-3000),2869 if fam else 1665)-.15*max(0,a-(31251 if fam else 27392)))
    dis=max(0,min(860,.27*max(0,work-1150))-.15*max(0,a-(50377 if fam else 38495))) if i['dtc'] else 0
    p=i['pol']; pc=min(1698.08,.75*min(p,509.42)+.5*clamp(p-509.42,0,1188.66)+max(0,p-1698.08)/3)
    psw=min(1100,.05*i['psw'])
    care=max(0,.25*min(6000,max(0,i['med']-.03*net))-.05*max(0,a-35000)) if i['by']<=1956 else 0
    pay=fed+ont+se_tot+claw
    return dict(net=net,fed=fed,ont=ont,cwb=cwb+dis,psw=psw,out=pay-(cwb+dis)-pc-psw-care-(ei if w<=2000 and ei>1 else 0)),(cpp,cpp2,ei)
ins=[];st=[]
for k in range(6000):
    z=lambda p,a:round(random.uniform(0,a),2) if random.random()<p else 0
    i=dict(wage=z(.85,random.choice([30000,60000,120000,350000])),se=z(.2,90000),elig=z(.2,60000),non=z(.2,40000),cg=z(.2,80000),pen=z(.2,50000),oas=0,rrsp=0,by=random.choice([1950,1960,1961,1962,1990,2002]),spouse=random.random()<.35,spinc=0,dtc=random.random()<.12,med=z(.2,random.choice([9000,90000])),don=z(.3,12000),kids=random.choice([0,0,0,1,2]),pol=z(.1,5000),psw=0)
    if i['by']<=1961: i['oas']=round(random.uniform(0,9000),2)
    if i['spouse']: i['spinc']=round(random.uniform(0,40000),2)
    if random.random()<.15: i['psw']=round(i['wage']*random.random(),2)
    if random.random()<.2: i['rrsp']=round(.1*i['wage'],2)
    exp,(c,c2,ei)=calc(i)
    w=i['wage']
    s={'T4':[{'boxes':{'14':w,'16':c,'16A':c2,'18':ei,'24':min(w,68900),'26':min(w,85000),'96':i['psw']}}],'T5':[{'boxes':{'25':round(i['elig']*1.38,2),'11':round(i['non']*1.15,2),'18':i['cg']}}],'T4A':[{'boxes':{'016':i['pen']}}],'T4AOAS':[{'boxes':{'18':i['oas']}}],'DON':[{'boxes':{'amt':i['don']}}],'POL':[{'boxes':{'on':i['pol']}}],'RRSPR':[{'boxes':{'a':i['rrsp']}}]}
    v={'T2125.3O':i['se'],'T1.MED':i['med'],'S7.L11':1e6}
    ins.append(dict(meta=dict(birthYear=i['by'],dtc=i['dtc'],hasSpouse=i['spouse'],spouseClaim=i['spouse'],spouseNetIncome=i['spinc'],onChildren=i['kids'],cwbEligible=True),slips=s,values=v));st.append((i,exp))
json.dump(ins,open('c.json','w'))
o=json.loads(subprocess.check_output(['node',R,B,'c.json']))
M=dict(net='T1.23600',fed='T1.41700',ont='T1.42800',cwb='T1.45300',psw='T1.46910')
worst={};bad=0
for (i,e),r in zip(st,o):
    for k in e:
        val=r[M[k]] if k in M else r['T1.L167']+(r['T1.44800'])+(r['T1.45000'] if i['wage']>2000 else 0)
        d=abs(val-e[k])
        if d>worst.get(k,(0,))[0]: worst[k]=(d,val,e[k],i)
        bad+=d>.12
print('returns',len(o),'mismatch >$0.12:',bad)
for k,v in worst.items(): print(k,[round(x,3) for x in v[:3]], v[3] if v[0]>.12 else '')
# published marginal rates (TaxTips 2026)
tab=[(45000,19.05,9.53,-8.24,8.09),(56000,23.15,11.58,-2.58,12.80),(80000,29.65,14.83,6.39,20.28),(100000,31.48,15.74,8.92,22.38),(110000,33.89,16.95,12.24,25.16),(114500,37.91,18.95,17.79,29.78),(130000,43.41,21.70,25.38,36.10),(170000,44.97,22.48,27.53,37.90),(205000,48.26,24.13,32.07,41.68),(240000,49.82,24.91,34.22,43.47),(300000,53.53,26.76,39.34,47.74)]
cs=[]
def mkc(x,sl): return dict(meta=dict(birthYear=1990,cwbEligible=False),slips=sl,values={'T1.OEI':0,'FW.I4':x})
for x,*_ in tab:
    for sl in ({},{'T5':[{'boxes':{'13':1000}}]},{'T5':[{'boxes':{'18':1000}}]},{'T5':[{'boxes':{'25':1380}}]},{'T5':[{'boxes':{'11':1150}}]}): cs.append(mkc(x,sl))
json.dump(cs,open('m.json','w')); o=json.loads(subprocess.check_output(['node',R,B,'m.json']))
for n,(x,*r) in enumerate(tab):
    q=[o[5*n+j]['T1.43500'] for j in range(5)]; g=[round((q[j]-q[0])/10,2) for j in range(1,5)]
    print(x,r,g,'OK' if all(abs(a-b)<.02 for a,b in zip(r,g)) else 'DIFF')
