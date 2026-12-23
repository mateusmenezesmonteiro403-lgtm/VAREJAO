dias=[("QUI","24/12","VÉSPERA DE NATAL","ABERTO",True),("SEX","25/12","NATAL","FECHADO",False),("SÁB","26/12","","FECHADO",False),
("QUI","31/12","VÉSPERA DE ANO NOVO","ABERTO",True),("SEX","01/01","ANO NOVO","FECHADO",False),("SÁB","02/01","","FECHADO",False)]
def linha(d,dt,obs,st,ab,h):
    cor='#1E9E4A' if ab else '#111'
    sub=f'<div style="font-family:Inter;font-weight:800;font-size:{int(h*.22)}px;color:#5a4a00;margin-top:2px">{obs}</div>' if obs else ''
    return f'''<div style="display:flex;align-items:center;justify-content:space-between;background:#fff;border:6px solid #111;border-radius:22px;padding:0 30px;height:{h}px;box-shadow:0 10px 0 #111;margin-bottom:16px">
<div style="display:flex;align-items:center;gap:24px"><div style="font-family:Anton;font-size:{int(h*.5)}px;color:#111;width:{int(h*1.6)}px">{dt}</div>
<div><div style="font-family:Anton;font-size:{int(h*.34)}px;color:#111;line-height:1">{d}{' · '+'' if False else ''}</div>{sub}</div></div>
<div style="background:{cor};color:{'#fff' if ab else '#FCD106'};font-family:Anton;font-size:{int(h*.36)}px;padding:8px 26px;border-radius:14px">{st}</div></div>'''
def pag(W,H,h,pt,pb,logo):
    rows=''.join(linha(*x,h) for x in dias)
    return f'''<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="../../design-kit/marca.css"><style>:root{{--w:{W}px;--h:{H}px}}
.peca{{background:radial-gradient(ellipse at 50% 25%,#FFE14A 0%,#FCD106 45%,#E6B800 100%)}}</style></head><body><div class="peca grao">
<div style="position:absolute;left:70px;right:70px;top:{pt}px;bottom:{pb}px;display:flex;flex-direction:column;justify-content:space-between">
<div style="text-align:center"><img src="../../marca/logo-livre.png" style="height:{logo}px"><br>
<div style="display:inline-block;background:#111;color:#FCD106;font-family:Anton;font-size:38px;padding:6px 26px;transform:rotate(-2deg);margin-top:6px">FIM DE ANO NO VAREJÃO</div>
<div class="anton" style="font-size:96px;color:#111;line-height:1;margin-top:12px">HORÁRIO DA LOJA</div></div>
<div>{rows}</div>
<div style="text-align:center"><div style="font-family:Anton;font-size:42px;color:#111">NOS OUTROS DIAS: <span style="background:#111;color:#FCD106;padding:0 14px">NORMAL</span></div>
<div style="font-family:Inter;font-weight:800;font-size:27px;color:#111;margin-top:8px">SEG A SEX 7H30 ÀS 11H30 E 13H ÀS 18H · VOLTA DIA 04/01</div>
<div style="font-family:Anton;font-size:40px;color:#111;margin-top:14px">BOAS FESTAS! WHATSAPP (38) 99956-9604</div></div>
</div><div class="xadrez" style="position:absolute;left:0;right:0;bottom:0;height:24px"></div></div></body></html>'''
open('feed.html','w').write(pag(1080,1350,84,30,60,120))
open('story.html','w').write(pag(1080,1920,118,250,360,150))
