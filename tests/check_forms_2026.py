import random,json,subprocess,os,tempfile
random.seed(11); D=os.path.dirname(os.path.abspath(__file__)); B=os.path.join(D,'..','index.html'); RJ=os.path.join(D,'run.js'); os.chdir(tempfile.mkdtemp())
def run(cs):
    json.dump(cs,open('f.json','w')); return json.loads(subprocess.check_output(['node',RJ,B,'f.json']))
res={}
def chk(form,line,got,exp,ctx,tol=.06):
    n,bad=res.setdefault((form,line),[0,[]]); res[(form,line)][0]+=1
    if abs(got-exp)>tol: bad.append((round(got,2),round(exp,2),ctx))
u=lambda a,b=0:round(random.uniform(b,a),2)
P=lambda x:max(0,x)
N=1500; cs=[];X=[]
KM=dict(AB=56.5,BC=59.5,MB=56,NB=59.5,NL=61.5,NT=70,NS=59.5,NU=70.5,ON=62,PE=58.5,QC=60.5,SK=55.5,YT=70.5)
for _ in range(N):
    r=random.random
    x=dict(by=random.choice([1940,1955,1956,1957,1960,1961,1962,1963,1990]),sp=r()<.5,s64=r()<.3,s70=r()<.2,spni=u(50000),spw=u(40000),dtc=r()<.4,sdtc=r()<.3,kids=random.choice([0,0,1,3]),north=r()<.4,stu=r()<.2,fam=r()<.2,
      w=u(random.choice([4000,30000,120000])),months=random.choice([12,12,7]),over=u(400) if r()<.3 else 0,over2=u(100) if r()<.3 else 0,eiover=u(300) if r()<.3 else 0,
      biz=u(90000) if r()<.5 else 0,exp=u(30000),meals=u(3000),mv=u(9000),kb=int(u(9000)),kt=int(u(20000,9000)),share=random.choice([100,100,40]),oth=u(500),reb=u(300),home=u(8000),hp=random.choice([10,25]),hcf=u(3000),
      rent=u(25000) if r()<.6 else 0,pt=u(6000) if r()<.4 else 0,ltc=u(9000) if r()<.1 else 0,rrun=u(3000),ra=u(9000),rb=u(3000),hbp=u(1500),llp=u(500),lim=u(15000),prpp=u(500),trf=u(400),
      tui=u(9000) if r()<.6 else 0,ctc=u(1200),fort=u(2000) if r()<.2 else 0,tcf=u(20000) if r()<.5 else 0,trn=u(6000) if r()<.4 else 0,
      don=u(20000) if r()<.5 else 0,gov=u(1000),dep=u(5000) if r()<.2 else 0,capg=u(9000) if r()<.2 else 0,cult=u(4000) if r()<.2 else 0,
      cg=[u(30000,-15000) for _ in range(8)],ppu=u(2000),lg=u(3000,-1000),ll=u(1500),defer=u(1000),t5=u(2000),t3=u(2000),red=u(500),resv=u(2000,-2000),full=u(800),
      ei=u(30000) if r()<.4 else 0,oas=u(9000) if r()<.4 else 0,sup=u(3000) if r()<.2 else 0,rec=u(500),oth12=u(250000) if r()<.3 else 0,med=u(9000) if r()<.5 else 0,transit=u(4000),onp=u(4500),fdp=u(1600),uccb=u(1000) if r()<.2 else 0,
      mvk=int(u(3000)),mm=int(u(20)),lm=int(u(30)),prov=random.choice(list(KM)),d1=random.choice([100,41,45]),mi=u(60000),ms=u(9000),mcap=u(9000),mre=u(1000),mcf=u(2000),lsvcc=u(8000) if r()<.2 else 0,edu=u(1500) if r()<.2 else 0,psw=0)
    w=x['w'];f=x['months']/12;Bx=round(74600*f,2);D=round(85000*f,2);E=round(3500*f,2)
    l2=min(w,D);l7=P(min(l2,Bx)-E);l4=P(l2-Bx)
    x.update(Bx=Bx,D=D,E=E,b16=round(l7*.0595+x['over'],2),b16a=round(l4*.04+x['over2'],2),b18=round(min(w,68900)*.0163+x['eiover'],2),l2=l2,l7=l7,l4=l4)
    g=x['cg']
    v={'S8.A':x['months'],'T2125.3O':x['biz'],'T2125.8810':x['exp'],'T2125.MEALS':x['meals'],'T2125.MV1':x['mv'],'T2125.KMB':x['kb'],'T2125.KMT':x['kt'],'T2125.9943':x['oth'],'T2125.9974':x['reb'],'T2125.H1':x['home'],'T2125.H9':x['hp'],'T2125.H11':x['hcf'],
     'ONBEN.L4':x['ltc'],'S7.L1':x['rrun'],'S7.24600':x['hbp'],'S7.24620':x['llp'],'S7.L11':x['lim'],'T1.20810':x['prpp'],'S7.24640':x['trf'],
     'S11.L3':x['ctc'],'S11.32001':x['fort'],'S11.L9':x['tcf'],'S11.L24':x['trn'],'S9.32900':x['gov'],'S9.33700':x['dep'],'S9.33900':x['capg'],'S9.34200':x['cult'],
     'S3.10700':g[0],'S3.11000':g[1],'S3.12400':g[2],'S3.13800':g[3],'S3.15300':g[4],'S3.15301':g[5],'S3.15500':g[6],'S3.15800':x['ppu'],'S3.LPPG':x['lg'],'S3.LPPL':x['ll'],'S3.16100':x['defer'],'S3.17600':x['t3'],'S3.17800':x['red'],'S3.19200':x['resv'],'S3.19890':x['full'],
     'FW.I5':x['oth12'],'T1.MED':x['med'],'ON479.63100':x['transit'],'T1.40900':x['fdp'],'T1.11700':x['uccb'],
     'T1M.L1':x['d1'],'T1M.L2':3,'T1M.L4':x['ms'],'T1M.TKM':x['mvk'],'T1M.TML':x['mm'],'T1M.LML':x['lm'],'T1M.L14':x['mcap'],'T1M.L25':x['mre'],'T1M.CF':x['mcf'],'T1M.L28':x['mi'],'T1.41300':x['lsvcc'],'T1.46800':x['edu']}
    sl={'T4':[{'boxes':{'14':w,'16':x['b16'],'16A':x['b16a'],'18':x['b18'],'24':w,'26':w}}],'RENT':[{'boxes':{'amt':x['rent']}}],'PTAX':[{'boxes':{'amt':x['pt']}}],'RRSPR':[{'boxes':{'a':x['ra'],'b':x['rb']}}],'T2202':[{'boxes':{'26':x['tui']}}],'DON':[{'boxes':{'amt':x['don']}}],'T5':[{'boxes':{'18':x['t5']}}],
      'T5008':[{'boxes':{'21':5000,'20':P(5000-g[7]) ,'oe':0}}],'T4E':[{'boxes':{'7':30,'14':x['ei'],'15':x['ei']}}],'T4AOAS':[{'boxes':{'18':x['oas'],'21':x['sup'],'20':x['rec']}}],'POL':[{'boxes':{'on':x['onp']}}]}
    cs.append(dict(meta=dict(birthYear=x['by'],hasSpouse=x['sp'],spouse64=x['s64'],spouse70=x['s70'],spouseNetIncome=x['spni'],spouseWorkingIncome=x['spw'],dtc=x['dtc'],spouseDTC=x['sdtc'],onChildren=x['kids'],northern=x['north'],studentRes=x['stu'],family=x['fam'],bizShare=x['share'],moved=True,moveProv=x['prov'],cwbEligible=True),slips=sl,values=v)); X.append(x)
for x,o in zip(X,run(cs)):
    g=lambda k:o[k]; sp=x['sp']; ni=g('T1.23600')
    # T2125
    p=(x['biz']-x['exp']-x['meals']/2-x['mv']*x['kb']/x['kt'])*x['share']/100+x['reb']-x['oth']; hm=x['home']*x['hp']/100+x['hcf']; h=min(hm,P(p))
    chk('T2125','9946',g('T2125.9946'),p-h,x); chk('T2125','carryforward',g('T2125.H12'),hm-h,x); se=p-h
    # T1-M
    m=x['ms']+x['mvk']*KM[x['prov']]/100+23*(x['mm']+x['lm'])+min(5000,x['mcap'])+x['mcf']; nt=P(m-x['mre']); a=min(nt,x['mi']) if x['d1']-3>=40 else 0
    chk('T1-M','21900',g('T1.21900'),a,x); chk('T1-M','carryforward',g('T1M.L30'),nt-a,x)
    # S3
    t=sum(x['cg'][:7])+ (5000-P(5000-x['cg'][7])) +x['ppu']+P(x['lg']-x['ll'])-x['defer']+x['t5']+x['t3']-x['red']+x['resv']
    chk('S3','19700',g('S3.19700'),t,x); chk('S3','12700',g('T1.12700'),P(t/2+x['full']),x)
    # S7
    av=P(x['rrun']+x['ra']+x['rb']-x['hbp']-x['llp']); ded=min(P(x['lim']-x['prpp']),P(av-x['trf']))
    chk('S7','20800',g('T1.20800'),ded+x['trf'],x)
    # S8
    rb,r1,r2_=x['l7']*.0495,x['l7']*.01,x['l4']*.04; ab=x['b16']*495/595; a1=x['b16']-ab
    chk('S8','30800',g('T1.30800'),min(ab,rb),x); chk('S8','22215',g('T1.22215'),min(a1,r1)+min(x['b16a'],r2_),x)
    ov=P(ab-rb)+P(a1-r1)+P(x['b16a']-r2_); chk('S8','44800',g('T1.44800'),ov if ov>=1 else 0,x)
    if se>0:
        tot=se+x['l2']; first=P(min(tot,x['Bx'])-x['E'])-x['l7']; sec=P(min(tot,x['D'])-x['Bx'])-x['l4']
    else: first=sec=0
    chk('S8','42100',g('T1.42100'),first*.119+sec*.08,x); chk('S8','31000',g('T1.31000'),first*.0495,x); chk('S8','22200',g('T1.22200'),first*.0695+sec*.08,x)
    # T2204
    w=min(x['w'],68900); e=x['b18'] if w<=2000 else P(x['b18']-round(w*.0163,2)); chk('T2204','45000',g('T1.45000'),e if e>1 else 0,x); chk('T2204','31200',g('T1.31200'),min(1123.07,x['b18']-e),x)
    # FW benefits repayment
    s=g('T1.23400')-x['uccb']; er=min(.3*P(s-86125),.3*x['ei']); ob=min(P(x['oas']+x['sup']-x['rec']),.15*P(s-er-95323)); chk('FW','23500',g('T1.23500'),er+ob,x)
    ag=P(9208-.15*P(ni-46432)) if x['by']<=1961 else 0; chk('FW','30100',g('T1.30100'),ag,x); chk('FW','30000',g('T1.30000'),16452-1623*max(0,min(1,(ni-181440)/77042)),x)
    chk('FW','34990',g('T1.34990'),.0714*P(g('T1.33500')*.14+min(200,g('S9.L12'))*.14-8193.22),x)
    # S9
    c=x['don']+x['gov']; lim=min(ni,.75*ni+.25*(x['dep']+x['capg'])); q=min(c,lim)+x['cult']; hi=P(q-200); tp=min(hi,P(g('T1.26000')-258482)); chk('S9','34900',g('T1.34900'),.14*min(200,q)+.33*tp+.29*(hi-tp),x)
    # S11
    ct=min(x['tui']/2,x['ctc']); cur=x['tui']-ct+x['fort']; ti=g('T1.26000'); room=P((ti if ti<=58523 else g('T1.L76')/.14)-g('T1.L101')); use=min(x['tcf'],room); now=min(cur,room-use); tr=min(x['trn'],5000,cur-now)
    chk('S11','32300',g('T1.32300'),use+now,x); chk('S11','45350',g('T1.45350'),ct,x); chk('S11','carryforward',g('S11.L25'),cur+x['tcf']-use-now-tr,x)
    # S6
    adj=P(ni-x['uccb']); wk=x['w']+P(se); fw=wk+(x['spw'] if sp else 0); fam=sp or x['fam']; af=P(adj+(x['spni'] if sp else 0)-(min(16714,wk,x['spw']) if sp else 0))
    b=P(min(.27*P(fw-3000),2869 if fam else 1665)-.15*P(af-(31251 if fam else 27392)))
    d=P(min(860,.27*P(wk-1150))-(.075 if sp and x['sdtc'] else .15)*P(af-(50377 if fam else 38495))) if x['dtc'] else 0; chk('S6','45300',g('T1.45300'),b+d,x)
    # LIFT
    afn=adj+(x['spni'] if sp else 0); L=min(P(min(875,.0505*x['w'])-.05*max(P(adj-32500),P(afn-65000) if sp else 0)),g('ON428.L84')); chk('ON428-A','62140',g('ON428.62140'),L,x)
    # ON479
    y=x['onp']; pc=min(1698.08,.75*min(y,509.42)+.5*max(0,min(y,1698.08)-509.42)+P(y-1698.08)/3)
    care=P(.25*min(6000,P(x['med']-.03*ni))-.05*P(afn-35000)) if x['by']<=1956 or x['s70'] else 0; tr=.15*min(3000,x['transit']) if x['by']<=1960 else 0
    chk('ON479','47900',g('T1.47900'),pc+care+tr,x)
    # ON-BEN
    sr=x['by']<=1962 or (sp and (x['s64'] or x['s70'])); fm=sp or x['kids']>0; oc=.2*x['rent']+x['pt']+(25 if x['stu'] else 0); en=min(296,oc-(25 if x['stu'] else 0)+.2*x['ltc']); pp=min(oc,min(593 if sr else 964,.1*oc)+(630 if sr else 75)) if oc else 0
    th={(0,0):29657,(0,1):37071,(1,0):37071,(1,1):44486}[(int(sr),int(fm))]; oe=P(en+pp-.02*P(afn-th)); os=P(386*(1+sp+x['kids'])-.04*P(afn-(37071 if fm else 29657))); no=P((296 if fm else 193)-.01*P(afn-(66728 if fm else 51900))) if x['north'] and (oc or x['ltc']) else 0
    chk('ON-BEN','total',g('ONBEN.L21'),oe+os+no,x)
    # T1 sums and small credits
    q=x['fdp']; chk('T1','41000',g('T1.41000'),0 if 0 else min(650,.75*min(q,400)+.5*max(0,min(q,750)-400)+P(q-750)/3),x); chk('T1','41400',g('T1.41400'),min(750,.15*x['lsvcc']),x); chk('T1','46900',g('T1.46900'),.25*min(1000,x['edu']),x)
    chk('T1','15000',g('T1.15000'),x['w']+x['ei']+x['oas']+x['sup']+x['uccb']+x['oth12']+g('T1.12700')+se,x)
    chk('T1','23400',g('T1.23400'),g('T1.15000')-ded-x['trf']-a-g('T1.22200')-g('T1.22215'),x)
    chk('T1','33200',g('T1.33200'),P(x['med']-min(2890,.03*ni)),x); chk('T1','25700',g('T1.25700'),x['sup'],x)
    chk('T1','43500',g('T1.43500'),P(P(g('T1.L76')-g('T1.35000'))-g('T1.41000')-g('T1.41400'))+g('T1.42100')+g('T1.23500')+g('ON428.42800'),x)
    chk('T1','48500-48400',g('T1.48500')-g('T1.48400'),g('T1.43500')-sum(g('T1.'+k) for k in('44800','45000','45300','45350','46900','47900')),x)
for (f,l),(n,b) in sorted(res.items()): print(f'{f:9}{l:14}{n:6} tests', 'OK' if not b else f'** {len(b)} DIFF ** {b[0][:2]}')
import sys
if '-v' in sys.argv:
    for k,(n,b) in res.items():
        if b: print(k,b[0])
