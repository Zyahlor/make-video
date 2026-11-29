"""Physical story scenes for the lost letter; no presentation graphics."""
from .kit import *
from .props import sleeve


def envelope(c, x, y, s=1, opened=False, address=False, back=False, destination=None):
    c.save(); c.translate(x, y); c.scale(s, s)
    rect(c, -170, -100, 170, 100, '#DCC89B', 5)
    if back or opened:
        line(c,-170,100,0,-12,3,'#AB946C'); line(c,170,100,0,-12,3,'#AB946C')
        poly(c, [(-170, -100), (0, -245 if opened else 20), (170, -100)], '#EADBBA', 4)
    else:
        rect(c,105,-78,147,-23,'#9E5960',2)
        rect(c,110,-73,142,-28,'#D2A28A',1)
        label(c,'1946',126,-39,11,'#512F32',align='center',skew=0)
        if address or not destination:
            label(c,'Gửi người đang đợi tôi',-130,12,19,INK,font=FONT_HAND,skew=0)
            label(c,'ở ngọn hải đăng phía Bắc',-130,43,19,INK,font=FONT_HAND,skew=0)
    if destination:
        label(c,destination,0,68,22,'#51443B',align='center',skew=0)
    c.restore()


def cabinet(c, pull=0):
    """One consistently sized cabinet; the bottom drawer opens in depth."""
    rect(c,1100,480,1640,935,'#78533B',5)
    rect(c,1080,460,1660,490,'#A17C53',5)
    for yy in (510,635):
        rect(c,1130,yy,1610,yy+102,'#9B7350',4)
        circ(c,1370,yy+51,9,'#C7A46A',3)
    rect(c,1130,760,1610,903,'#3C302A',4)
    dx=-105*pull; dy=48*pull
    poly(c,[(1130,765),(1610,765),(1610+dx,765+dy),(1130+dx,765+dy)],'#59412E',4)
    rect(c,1130+dx,795+dy,1610+dx,902+dy,'#AE8154',4)
    circ(c,1190+dx,850+dy,10,'#C7A46A',3)


def workshop(c):
    c.drawPaint(fp('#B7A187'))
    rect(c,-600,825,2600,1600,'#81705A',0)
    for xx in range(-500,2600,180): line(c,xx,825,xx-250,1600,3,'#665744')
    rect(c,100,170,610,590,'#574936',5)
    rect(c,120,190,590,570,'#97A9AD',3)
    line(c,355,190,355,570,5,'#574936')
    # A repair bench establishes the trade through tools and unfinished work.
    rect(c,80,645,770,690,'#795138',5)
    for xx in (115,690): rect(c,xx,690,xx+30,965,'#664934',4)
    rect(c,160,594,400,637,'#73785E',3)
    circ(c,260,585,62,'#C5AD76',4); circ(c,260,585,48,'#F0E4C6',3)
    line(c,260,585,280,561,3)
    for xx in (460,490,520): line(c,xx,615,xx+14,555,6,'#423A32')
    circ(c,620,590,29,'#A5B4AD',4); line(c,643,615,674,640,9,'#514335')
    rect(c,700,270,960,460,'#806B52',4)
    for xx in (750,820,890): line(c,xx,300,xx,410,6,'#D9C7A0')
    cabinet(c)


def shop_exterior(c):
    c.drawPaint(fp('#8E9DAE'))
    # Buildings converge towards the closed end of the street.
    poly(c,[(-500,-500),(560,220),(560,710),(-500,1350)],'#6C7885',5)
    poly(c,[(2500,-500),(1450,220),(1450,710),(2500,1350)],'#8D8177',5)
    poly(c,[(-500,1400),(560,710),(1450,710),(2500,1400)],'#7E7971',0)
    for yy in (820,1000,1290): line(c,-300,yy,2200,yy,3,'#9D9788')
    for x in (680,1000,1320): line(c,x,710,960+(x-960)*3,1400,3,'#66645D')
    rect(c,545,100,1470,715,'#B09B7F',6)
    rect(c,640,410,1140,710,'#564734',5)
    rect(c,670,435,1110,675,'#C8B58E',4)
    rect(c,1190,410,1360,715,'#5B4434',5)
    rect(c,1210,430,1340,615,'#B8A482',3)
    rect(c,600,305,1410,385,'#594638',5)
    label(c,'TIỆM SỬA ĐỒNG HỒ',1005,362,44,'#E9D7AF',align='center',skew=0)
    label(c,'SẮP ĐÓNG CỬA',1275,510,fit_size('SẮP ĐÓNG CỬA',20,112),'#443A31',align='center',skew=0)
    for x,y,s in ((875,560,.4),):
        circ(c,x,y,65*s,'#9B7951',3); circ(c,x,y,50*s,'#E5D5B0',2)
    for xx in (120,290,1610,1800):
        rect(c,xx,200,xx+95,390,'#4D606F',4)


def mailbox(c, x=1390, y=940):
    rect(c, x-72, y-430, x+72, y-30, '#AD3540', 6, r=24)
    rect(c, x-92, y-445, x+92, y-405, '#D55954', 5, r=12)
    rect(c, x-50, y-335, x+50, y-312, '#302831', 4)
    label(c, 'THƯ', x, y-230, 33, CREAM, align='center', skew=0)
    rect(c, x-53, y-176, x+53, y-65, '#8A3039', 4)
    circ(c, x+30, y-120, 7, GOLD, 3)
    rect(c, x-95, y-30, x+95, y, '#5B3D43', 5)


def lighthouse(c, x=1390, y=840, s=1):
    c.save(); c.translate(x,y); c.scale(s,s)
    poly(c, [(-120,0),(-78,-460),(78,-460),(120,0)], '#E4DDC6')
    poly(c, [(-102,-90),(102,-90),(92,-205),(-92,-205)], '#B05F52', 0)
    rect(c,-89,-500,89,-443,'#455568')
    rect(c,-58,-494,58,-450,'#293944',4)
    poly(c,[(-110,-500),(0,-565),(110,-500)],'#743E46')
    rect(c,-26,-90,26,0,'#4E443C',4,r=12)
    for yy in (-350,-280): rect(c,-16,yy,16,yy+40,'#536472',4,r=10)
    line(c,-110,-440,110,-440,8)
    rect(c,90,-125,370,0,'#C6B694',5)
    poly(c,[(65,-125),(230,-210),(395,-125)],'#71464B',5)
    rect(c,250,-92,315,0,'#5B493A',4)
    rect(c,130,-90,190,-40,'#EBCB8E',4)
    c.restore()


def radio(c, x, y):
    rect(c,x-130,y-80,x+130,y+65,'#795841',5,r=15)
    rect(c,x-110,y-60,x+110,y-18,'#D5BC86',4)
    for i in range(8): line(c,x-105+i*18,y,x-105+i*18,y+45,3,'#382D29')
    circ(c,x+75,y+25,21,'#B8A478',4)
    line(c,x+65,y-80,x+125,y-175,4)


def reach(c,x,y,tx,ty,color):
    """Bent arm with a bounded reach and a hand at the physical prop."""
    dx,dy=tx-x,ty-y; d=max(.001,math.hypot(dx,dy)); bone=112
    if d>2*bone:
        tx=x+dx/d*2*bone; ty=y+dy/d*2*bone
        dx,dy=tx-x,ty-y; d=2*bone
    h=math.sqrt(max(0,bone*bone-d*d/4))
    mx=(x+tx)/2-dy/d*h; my=(y+ty)/2+dx/d*h
    for width,col_ in ((38,INK),(25,color)):
        line(c,x,y,mx,my,width,col_); line(c,mx,my,tx,ty,width,col_)
    circ(c,tx,ty,21,'#E5BF8F',4)


def install(Shot, Actor, kinds):
    class LetterScene(Shot):
        kind = 'letter_scene'

        def __init__(self,*args):
            super().__init__(*args)
            self.scene=self.spec['scene']; self.action=self.spec.get('action','')
            self.dark_ok=False; self.setname='void'
            self.actors=[Actor(self,d,d.get('x',700),d.get('y',975),d.get('s',.95),d.get('face',.4)) for d in self.spec.get('chars',[])]
            if self.action in ('drawer','post','receive','handover','repair') and self.actors:
                self.actors[0].look=dict(self.actors[0].look,hide_right_arm=True)

        def light_on(self): return False

        def camera(self,u):
            if self.action=='drawer_drop':
                t=lerp(self.t0,self.t1,u)
                q=ease(K(t,self.cue('cộp')+.05,.85))
                return lerp(1.25,2.8,q),lerp(1280,1110,q),lerp(720,1010,q),0
            return super().camera(u)

        def build_bg(self,c):
            scene=self.scene
            if scene=='exterior': shop_exterior(c)
            elif scene=='workshop': workshop(c)
            elif scene in ('coast','lighthouse','storm','journey'):
                c.drawPaint(fp('#8EABBA' if scene!='storm' else '#435668'))
                circ(c,350,210,65,'#E4C894',0)
                poly(c,[(-500,760),(450,520),(1050,780),(2000,560),(2600,1100),(-500,1200)],'#647B81',0)
                rect(c,-600,620,2600,1200,'#536F81',0)
                for yy in (690,750,830,900): line(c,-500,yy,2500,yy,4,'#9AB1B4')
                poly(c,[(-500,1030),(300,855),(950,900),(1360,755),(2500,820),(2500,1600),(-500,1600)],'#9C9989',0)
                if scene in ('coast','lighthouse'): lighthouse(c,1340,870,.96)
                if scene=='storm':
                    for xx in range(-300,2400,85): line(c,xx,80,xx-240,850,4,'#A2B8BF',160)
                    poly(c,[(0,620),(700,620),(700,660),(0,690)],'#5D463E',6)
                    poly(c,[(820,700),(1500,700),(1500,760),(820,740)],'#5D463E',6)
            elif scene=='station':
                c.drawPaint(fp('#92A0AC'))
                for x,y in ((0,550),(500,420),(1100,520)):
                    poly(c,[(x-400,820),(x,y),(x+500,820)],'#D7DAD6',0)
                rect(c,-600,800,2600,1500,'#7D8790',0)
                for yy in (1020,1070): line(c,-500,yy,2500,yy,9,'#39464F')
                rect(c,-150,260,2070,355,'#465D6C',6)
                for xx in (150,1750): rect(c,xx,350,xx+35,990,'#546875',6)
                rect(c,720,380,1220,475,'#314756',5)
                label(c,'GA TRÊN NÚI',970,445,45,CREAM,align='center',skew=0)
            elif scene in ('mailbox','bakery','street'):
                c.drawPaint(fp('#99BAC9'))
                rect(c,-600,760,2600,1500,'#B0A18C',0)
                for xx,col_ in ((-200,'#B6A387'),(450,'#B9B8A0'),(1300,'#A18F80')):
                    rect(c,xx,140,xx+650,760,col_,5)
                    for dx in (110,340):
                        for yy in (235,440): rect(c,xx+dx,yy,xx+dx+130,yy+145,'#6B8995',5)
                mailbox(c)
                if scene=='bakery':
                    rect(c,380,550,930,640,'#80584C',4)
                    label(c,'QUÁN BÁNH',655,610,43,CREAM,align='center',skew=0)
            else:
                c.drawPaint(fp('#B9A283' if scene=='workshop' else '#A7ADAA'))
                rect(c,-600,800,2600,1500,'#796A59',0)
                for xx in range(-500,2600,130): line(c,xx,805,xx-240,1500,3,'#625747')
                rect(c,1250,170,1770,650,'#65584A',6)
                rect(c,1270,190,1750,630,'#839FAC',0)
                line(c,1510,190,1510,630,8,'#65584A')
                if scene=='post':
                    rect(c,1100,250,1760,570,'#E7D8B4',5)
                    label(c,'BƯU ĐIỆN',1430,340,50,INK,align='center',skew=0)
                    for yy in (400,460): line(c,1170,yy,1690,yy,3,'#897D66')
                if scene in ('desk','letter','post','radio'):
                    rect(c,250,760,1670,820,'#9E7653',6)
                    for xx in (300,1580): rect(c,xx,820,xx+35,1110,'#6A4A37',5)
                if scene=='radio': radio(c,1260,710)
            self.info=dict(floor=980,ambient=None,lights=[],bulbs=[])

        def world(self,c,t):
            self.draw_bg(c)
            u=K(t,self.t0,max(.1,self.t1-self.t0)); p=ease(u)
            for a in self.actors: a.draw(c,t)
            act=self.action
            if act=='write':
                # Overhead insert: paper, wrist and pen share a tabletop plane.
                c.drawPaint(fp('#927052'))
                for yy in range(-100,1300,140): line(c,-600,yy,2600,yy,3,'#78583F')
                rect(c,500,90,1400,1050,'#F4E8CE',5)
                label(c,'Gửi người bạn cũ,',600,260,46,'#51443B',font=FONT_HAND,skew=0)
                for i in range(4): line(c,600,360+i*100,600+480*min(1,max(0,p*5-i)),360+i*100,3,'#645548')
                px=1050+130*p; py=690
                poly(c,[(2500,1400),(2110,1400),(px+25,py+26),(px+100,py-28)],'#D99D36',5)
                oval(c,px-20,py-28,px+80,py+45,'#E5BF8F',4)
                line(c,px+40,py-25,px-30,py+85,9,'#514337')
                return
            if act=='tidy':
                xx=1150+35*math.sin((t-self.t0)*3)
                look=dict(self.cast['an'],hide_right_arm=True)
                draw_char(c,1000,825,.85,look,eyes='dot',mouth='flat',face=.6,tilt=8)
                poly(c,[(xx-45,448),(xx+45,448),(xx+52,461),(xx-48,464)],'#D3C6AC',3)
                reach(c,1048,578,xx,449,'#D99D36')
            elif act=='drawer_drop':
                pull=ease(K(t,self.cue('kéo'),.8))
                cabinet(c,pull)
                fall_start=self.cue('cộp')+.05
                f=K(t,fall_start,.65); slide=ease(K(t,fall_start+.65,.65))
                # Kneeling pose: bent legs grounded on the floor, short arm attached at shoulder.
                look=dict(self.cast['an'],hide_right_arm=True,hide_legs=True)
                for hip,knee,foot in ((958,925,970),(1002,1060,1010)):
                    line(c,hip,978,knee,1003,9,'#4A4650')
                    line(c,knee,1003,foot,1008,9,'#4A4650')
                    rect(c,foot-18,1001,foot+44,1020,'#514437',4,r=9)
                draw_char(c,980,1100,.9,look,face=.65,eyes='wide' if f>0 else 'dot',mouth='o' if f>0 else 'flat',tilt=10*f)
                # Same envelope, same scale and continuous position from trapped ledge to floor.
                ex=1210-40*f-40*slide
                ey=785+195*f*f
                if f>=1: ey=980-8*math.sin(slide*math.pi)
                c.save(); c.translate(ex,ey); c.rotate(-12*math.sin(f*math.pi))
                oval(c,-80,38,85,51,'#62523F',0)
                envelope(c,0,0,.43,back=True); c.restore()
                # Wrist enters from the left edge of the close shot and remains attached to handle.
                hx=1190-105*pull; hy=850+48*pull
                if t<fall_start+.2:
                    reach(c,1030,838,hx,hy,'#D99D36')
                else:
                    reach(c,1030,838,1080,930,'#D99D36')
            elif act=='drawer':
                dx=240*ease(K(t,self.cue('kéo'),1.1))
                rect(c,1050-dx,810,1710-dx,935,'#B18758',6)
                rect(c,1070-dx,820,1690-dx,867,'#493A2F',4)
                circ(c,1380-dx,900,12,'#D9B56B',4)
                envelope(c,1300-dx,840,.45)
                reach(c,950,745,1050-dx,890,'#D99D36')
            elif act=='fall':
                q=ease(K(t,self.cue('rơi'),1.2)); envelope(c,lerp(1300,900,q),lerp(730,945,q),.65)
            elif act in ('address','stamp','return','mountain','write','photo','open','read'):
                if act=='photo':
                    rect(c,660,220,1230,850,'#EDE3CD',5)
                    rect(c,690,250,1200,750,'#95B3C2',4)
                    lighthouse(c,920,710,.7)
                elif act=='read':
                    rect(c,550,150,1360,940,'#F3E6C8',5)
                    lines=self.spec.get('letter_lines',[])
                    for i,txt in enumerate(lines): label(c,txt,630,280+i*90,38,'#51443B',font=FONT_HAND,skew=0)
                else:
                    envelope(c,960,590,2.15,opened=act=='open',address=act in ('address','stamp'),back=act in ('mountain','return') or bool(self.spec.get('destination')),destination=self.spec.get('destination'))
                    if act=='return':
                        poly(c,[(760,655),(910,655),(880,692),(790,692)],'#6C7A85',4)
                        rect(c,810,615,855,653,'#6C7A85',4)
                        line(c,835,590,835,615,4,'#6C7A85')
                    if act=='stamp':
                        circ(c,1110,465,65,'#D7BE92',4,v='#614F43')
                        label(c,'TUẦN TRƯỚC',1110,470,15,'#614F43',align='center',skew=0)
                    if act=='mountain': poly(c,[(780,630),(830,560),(880,630)],'#657B89',4)
                    if act=='write':
                        rect(c,585,260,1325,875,'#F4E8CE',5)
                        label(c,'Gửi người bạn cũ,',650,370,42,'#51443B',font=FONT_HAND,skew=0)
                        for i in range(4): line(c,650,440+i*75,650+350*min(1,max(0,p*5-i)),440+i*75,3,'#645548')
                        reach(c,1510,920,1100-160*p,650,'#D99D36')
                        line(c,1100-160*p,650,1070-160*p,700,8,'#514337')
            elif act in ('post','receive'):
                q=ease(K(t,self.cue(self.spec.get('motion_at','bỏ')),1.2))
                x=lerp(1210,1390,q); y=lerp(700,617,q)
                if q<.98: envelope(c,x,y,lerp(.7,.24,q))
                a=self.actors[0]
                reach(c,a.x+56*a.s,a.y-291*a.s,min(x-50,1350),y+20,'#D99D36')
            elif act=='handover':
                envelope(c,lerp(1020,1160,p),715,.58)
                a=self.actors[0]
                reach(c,a.x+56*a.s,a.y-291*a.s,lerp(980,1090,p),750,'#D99D36')
            elif act=='vanish':
                if u<.35: envelope(c,1120,710,.8)
            elif act=='repair':
                a=self.actors[0]
                reach(c,a.x+56*a.s,a.y-291*a.s,1190,700+10*math.sin(t*5),'#346A70')
                line(c,1200,660,1220,720,8,'#C9C5B6')
            elif act=='train':
                xx=lerp(-1300,2500,u)
                rect(c,xx,460,xx+950,850,'#54778A',6,r=24)
                for dx in (80,300,520,740): rect(c,xx+dx,510,xx+dx+155,655,'#E8CF95',5)
                for dx in (160,760): circ(c,xx+dx,865,66,'#37414B',6)
            elif act=='storm':
                envelope(c,lerp(850,1500,p),760+40*math.sin(t*3),.5)
            elif act=='reply':
                envelope(c,1180,708,.5)
            if self.scene=='coast':
                for i in range(3): line(c,130+i*440,670+10*math.sin(t+i),350+i*440,670+10*math.sin(t+i),3,'#BCD1CE')

    kinds['letter_scene']=LetterScene
