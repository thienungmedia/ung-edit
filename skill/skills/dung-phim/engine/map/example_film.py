"""Worked example (2026-12-23), run inside an empty project folder:
  python3 $E/outline.py osm "Vinhomes Ocean Park, Gia Lâm" -o zone.json && python3 $E/example_film.py && node $E/map3d.mjs . --draft
The tower and the apartment are made up, so model="tu-dung"."""
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from map3d_film import *; from building import *
o=json.load(open('zone.json')); oc=o['center']; HG=[105.8522,21.0287]
if not os.path.exists('routes.json'): json.dump(dict(guom=road(oc,HG)),open('routes.json','w'))
R=json.load(open('routes.json'))
c=[105.9427,20.9942]; f=rect(c,52,21,-34); X=15.6
B=dict(lot=grow(f,1.3),footprint=f,floors=22,podium_floors=2,cut=dict(t=X+6.4,floor=10),plan=auto_plan(f),cue=dict(line=X+.4,grid=X+1,rise=X+2,done=X+5.2),
 units=[dict(unit=0,t=X+8.4,sign=["CĂN 2 PN","MẪU MINH HỌA"],view=dict(t=X+12.3,end=X+15.2,length=420))])
a,be=aim(B,0); b0=(be+180)%360; K=lambda t,z,p,b,e="io",**k:dict(t=t,zoom=z,pitch=p,bearing=b,ease=e,**k); C=dict(center=c)
cam=[K(0,9.6,0,-18,center=oc),K(4,14,30,0,center=oc),K(8,14.12,44,14,"sine",center=oc),
 dict(t=10,fit=[oc,HG],box=[190,860,890,1300],pitch=44,bearing=12,ease="io"),dict(t=14.2,fit=[oc,HG],box=[170,860,910,1300],pitch=48,bearing=18,ease="sine"),
 K(X+.9,18.1,45,b0-40,**C),K(X+2.2,18.2,48,b0-32,"sine",**C),K(X+5.4,18.45,57,b0,"sine",height=38,**C),K(X+7.5,19.2,50,b0+18,height=30,**C),K(X+9.3,20.7,46,b0+28,**a),K(X+11.4,20.76,49,b0+37,"sine",**a),K(X+12.9,17.5,48,b0+12,**C),K(X+16.4,17.4,52,b0-4,"sine",**C)]
D=X+16.4; json.dump(dict(duration=D,origin=oc,look=dict(dim=.68,water="#0c8a7b",buildings=False),camera=cam,building=B),open('map3d.json','w'))
F=MapFilm('.',D,model="tu-dung")
F.plane(0,3.1,'OCEAN PARK'); F.zone(3.9,9,o['ring'],color='#FFB347',style='net-dut'); F.title(4.6,8.4,'nang-len','Khu đô thị','Ocean Park','Gia Lâm, Hà Nội',size=132)
F.title(9.7,14.4,'luot-ngang','Theo đường bộ','Tới Hồ Gươm','',size=112); F.route(10.1,14.6,R['guom'][0]); F.pin(9.9,14.5,oc,'OCEAN PARK','',icon='home',color='#FFB347',side='down'); F.pin(11.3,14.5,HG,'HỒ GƯƠM','Trung tâm',km(R['guom'][1]))
F.title(X+2.2,X+6.2,'tha-xuong','Từ khu đất','Thành Tòa Tháp','',size=104); F.sfx(X+5.1,'impact-bass-1',.45); F.sfx(X+6.5,'whoosh-low',.4)
F.title(X+7.3,X+11.8,'nhan-tem','Cắt ngang tầng 10','Xem Từng Căn','',size=104); F.sfx(X+8.5,'whoosh',.35); F.sfx(X+9.2,'pop',.4)
F.title(X+12.6,X+16.2,'quet-sang','Đứng ở ban công','Nhìn Về Đâu?','',size=112); F.sfx(X+12.4,'whoosh-low',.35)
F.write(); os.path.exists('hyperframes.json') or open('hyperframes.json','w').write('{}')
