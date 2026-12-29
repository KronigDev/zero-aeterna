"""Writes game/art/effects/effects.json"""
import json
F=lambda **k:k
flame=lambda sheet,size,n=1,bright=1.75,from_=None,**k:F(sheet=sheet,steady=n,size=size,upright=True,bright=bright,glow=.55,soft=.25,**({"from":from_} if from_ else {}),**k)
embers=lambda rate,size=(.04,.075),up=(1.6,3.2),life=(1.0,2.4),wide=.2:F(sheet=4,cell=15,rate=rate,life=life,size=size,**{"from":[[-wide,wide],[.3,.9],[-wide,wide]]},speed=[[-.5,.5],up,[-.5,.5]],sway=.5,wind=.6,bright=6.0,glow=.9,colours=[[1,.55,.18],[1,.75,.35]],rise=.05,fall=.6,soft=0)
smoke=lambda rate,life,size,grow,alpha,dark=(.22,.20,.19),light=(.42,.40,.38),up=(1.8,2.6),height=0.,wind=.8,wide=.15,rise=.12,fall=.75:F(sheet=0,rate=rate,life=life,size=size,grow=grow,alpha=alpha,colours=[dark,light],**{"from":[[-wide,wide],[height,height+.2],[-wide,wide]]},speed=[[-.2,.2],up,[-.2,.2]],force=[0,-.03,0],turn=[-3.1,3.1],spin=[-.35,.35],wind=wind,sway=.35,rise=rise,fall=fall,soft=.8)
K={}
fire_light=lambda e,r,h:F(colour=[1,.55,.22],energy=e,range=r,height=h)
# Fires that belong to buildings; size 1 is a brazier.
K["fire.small"]=F(sprays=[flame(3,[.42,.50],2,**{"from_":[[-.05,.05],[0,.02],[-.05,.05]]}),embers(1.2),smoke(1.1,[3,4.5],[.25,.35],.22,.22,height=1.0,rise=.25)],light=fire_light(1.5,9,.9),heard=.35,far=230)
K["fire.torch"]=F(sprays=[flame(2,[.30,.34],1),embers(.7,(.03,.06))],light=fire_light(1.2,8,.6),heard=.2,far=200)
K["fire.camp"]=F(sprays=[flame(3,[.80,.95],2,**{"from_":[[-.15,.15],[0,.05],[-.15,.15]]}),flame(2,[.45,.55],2,**{"from_":[[-.4,.4],[0,.05],[-.4,.4]]}),embers(2.4,wide=.3),smoke(1.6,[5,7.5],[.42,.6],.28,.26,height=1.6,rise=.25)],light=fire_light(2.2,15,1.2),heard=.7,far=260)
K["fire.large"]=F(sprays=[flame(3,[1.5,1.9],3,**{"from_":[[-.5,.5],[0,.1],[-.5,.5]]}),flame(2,[.9,1.2],3,**{"from_":[[-1.1,1.1],[0,.1],[-1.1,1.1]]}),embers(9,(.07,.14),(2.5,5),wide=.9),smoke(4,[6,9],[1.1,1.5],.45,.5,(.10,.09,.09),(.25,.23,.22),(2.6,3.6),3.0,rise=.2)],light=fire_light(3.2,24,2),heard=1.0,far=320)
K["fire.pig"]=F(sprays=[flame(3,[.7,.9],2,**{"from_":[[-.1,.1],[-.1,.1],[-.6,.6]]}),flame(2,[.5,.6],2,**{"from_":[[-.1,.1],[-.1,.1],[-.8,.8]]})],light=fire_light(2.0,12,1),heard=.5,far=260)
# Smoke of hearths and smithies; size 1 is a chimney.
K["smoke.hearth"]=F(sprays=[smoke(1.5,[7,10],[.40,.55],.17,.34,(.48,.46,.44),(.66,.64,.62),(1.1,1.6))],far=300)
K["smoke.thatch"]=F(sprays=[smoke(1.3,[6,9],[.55,.8],.20,.24,(.55,.54,.52),(.72,.70,.68),(.8,1.2),wide=.4,rise=.3)],far=280)
K["smoke.forge"]=F(sprays=[smoke(3.2,[7,10],[.55,.75],.26,.50,(.16,.15,.15),(.34,.32,.31),(1.9,2.7)),embers(1.6,(.04,.08),(2.2,3.6))],far=320)
# Damage.
K["damage.smoke"]=F(sprays=[smoke(2.4,[4.5,7.5],[.7,1.05],.34,.55,(.045,.045,.048),(.15,.145,.14),(2.0,3.0),.6,rise=.18)],far=340)
K["damage.fire"]=F(sprays=[flame(3,[.95,1.35],2,**{"from_":[[-.4,.4],[-.35,-.2],[-.4,.4]]}),flame(2,[.6,.9],2,**{"from_":[[-.9,.9],[-.45,-.2],[-.9,.9]]}),embers(3.5,wide=.7)],light=fire_light(2.0,14,1),heard=.8,far=340)
# On people and animals, and on the decks of ships and engines.
K["burning"]=F(sprays=[flame(3,[.75,1.05],3,**{"from_":[[-.6,.6],[.7,2.4],[-.6,.6]]}),flame(2,[.5,.7],2,**{"from_":[[-.7,.7],[.3,1.6],[-.7,.7]]}),embers(3,(.04,.08)),smoke(1.8,[1.6,2.8],[.4,.6],.3,.38,(.10,.09,.09),(.26,.24,.23),height=2.6)],light=fire_light(1.3,8,1.6),heard=.3,far=260)
K["burning.deck"]=F(sprays=[flame(3,[1.3,1.9],3,**{"from_":[[-.8,.8],[-.2,.2],[-.8,.8]]}),flame(2,[.7,1.1],3,**{"from_":[[-1.3,1.3],[-.2,.1],[-1.3,1.3]]}),embers(5,(.05,.10),(2.2,4.2),wide=.9),smoke(2.6,[4,7],[.8,1.2],.38,.5,(.06,.055,.055),(.18,.17,.16),(2.2,3.2),1.6,wide=.5,rise=.16)],light=fire_light(2.2,16,1.5),heard=.7,far=340)
# Building and falling down. The boxes are measured in halves of the plan.
earth=[[.56,.50,.42],[.74,.68,.58]]
K["construction"]=F(wide=True,sprays=[F(sheet=1,rate=2.6,life=[2.5,4.5],size=[.8,1.3],grow=.45,alpha=.26,colours=earth,earth=.45,**{"from":[[-.95,.95],[.2,1.2],[-.95,.95]]},speed=[[-.4,.4],[.5,1.2],[-.4,.4]],force=[0,-.15,0],turn=[-3.1,3.1],spin=[-.3,.3],wind=.4,rise=.15,fall=.7,soft=1.0),
 F(sheet=4,cell=9,cells=2,rate=1.2,life=[.5,.9],size=[.05,.10],**{"from":[[-.9,.9],[1.5,4],[-.9,.9]]},speed=[[-1.5,1.5],[1,2.5],[-1.5,1.5]],force=[0,-12,0],turn=[-3,3],spin=[-9,9],rise=0,fall=.1,soft=0)],far=240)
K["collapse"]=F(wide=True,sprays=[F(sheet=1,rate=15,life=[2.8,5.5],size=[1.3,2.3],grow=.55,alpha=.52,colours=[[.46,.41,.34],[.66,.60,.51]],earth=.4,**{"from":[[-1,1],[.2,2.5],[-1,1]]},speed=[[-.8,.8],[.6,3.2],[-.8,.8]],out=[1.5,4.5],drag=.9,turn=[-3.1,3.1],spin=[-.5,.5],wind=.35,rise=.06,fall=.7,soft=1.6),
 F(sheet=4,cell=9,cells=2,rate=22,life=[.9,1.8],size=[.12,.36],**{"from":[[-.9,.9],[2,7],[-.9,.9]]},speed=[[-3.5,3.5],[2,7],[-3.5,3.5]],force=[0,-14,0],turn=[-3,3],spin=[-10,10],rise=0,fall=.1,soft=0),
 F(sheet=4,cell=23,rate=9,life=[.9,1.8],size=[.2,.5],**{"from":[[-.9,.9],[2,7],[-.9,.9]]},speed=[[-3.5,3.5],[2,7],[-3.5,3.5]],force=[0,-14,0],turn=[-3,3],spin=[-8,8],rise=0,fall=.1,soft=0)],far=420)
K["collapse.after"]=F(wide=True,sprays=[F(sheet=0,rate=2.6,life=[5,9],size=[1.3,2.0],grow=.45,alpha=.26,colours=[[.34,.31,.28],[.52,.49,.44]],earth=.2,**{"from":[[-.8,.8],[.3,1.5],[-.8,.8]]},speed=[[-.3,.3],[.8,1.8],[-.3,.3]],turn=[-3.1,3.1],spin=[-.3,.3],wind=.7,rise=.15,fall=.7,soft=1.5)],far=360)
K["rubble"]=F(wide=True,sprays=[smoke(1.2,[6,9],[.9,1.4],.35,.34,(.20,.19,.18),(.42,.40,.37),(1.2,2.0),.4,wide=.6,rise=.2)],far=300)
# What hits.
clods=lambda n,size,up,out:F(sheet=4,cell=20,cells=2,burst=n,life=[.6,1.3],size=size,**{"from":[[-.2,.2],[.1,.3],[-.2,.2]]},speed=[[0,0],up,[0,0]],out=out,force=[0,-16,0],turn=[-3,3],spin=[-12,12],rise=0,fall=.1,soft=0)
puff=lambda n,life,size,grow,alpha,out,up=(.4,1.8):F(sheet=1,burst=n,life=life,size=size,grow=grow,alpha=alpha,colours=earth,earth=.7,**{"from":[[-.3,.3],[.1,.4],[-.3,.3]]},speed=[[0,0],up,[0,0]],out=out,drag=2.2,turn=[-3.1,3.1],spin=[-.6,.6],wind=.3,rise=.05,fall=.75,soft=.8)
K["impact"]=F(sprays=[puff(9,[1.2,2.6],[.5,.9],.7,.6,[1,4],(.8,3.5)),clods(14,[.07,.22],[3,8],[1,4])])
K["impact.small"]=F(sprays=[puff(3,[.7,1.3],[.2,.35],.5,.45,[.5,1.8]),clods(4,[.04,.09],[2,4],[.5,2])])
K["impact.fire"]=F(sprays=[F(sheet=4,cell=15,burst=6,life=[.4,1.1],size=[.05,.11],speed=[[0,0],[1.5,4],[0,0]],out=[.5,2.2],force=[0,-7,0],bright=6,glow=.9,colours=[[1,.5,.15],[1,.75,.35]],rise=0,fall=.6,soft=0),puff(2,[.6,1.1],[.2,.3],.4,.3,[.3,1])])
drops=lambda n,size,up,out:F(sheet=4,cell=0,burst=n,life=[.5,1.1],size=size,**{"from":[[-.2,.2],[0,.1],[-.2,.2]]},speed=[[0,0],up,[0,0]],out=out,force=[0,-14,0],colours=[[.80,.90,.95],[1,1,1]],bright=1.5,alpha=.8,stretch=.02,rise=0,fall=.4,soft=0)
foam=lambda n,life,size,grow,alpha,out=(0,.6):F(sheet=1,burst=n,life=life,size=size,grow=grow,alpha=alpha,colours=[[.86,.92,.95],[1,1,1]],**{"from":[[-.3,.3],[0,.1],[-.3,.3]]},speed=[[0,0],[.1,.5],[0,0]],out=out,drag=1.5,turn=[-3.1,3.1],spin=[-.4,.4],rise=.08,fall=.8,soft=.25)
K["splash"]=F(sprays=[drops(6,[.06,.12],[2,4],[.3,1.3]),foam(2,[.5,.9],[.2,.35],.6,.5)])
K["splash.large"]=F(sprays=[drops(26,[.10,.24],[4,10],[.6,3.2]),foam(7,[.8,1.6],[.5,.9],1.2,.7,(.5,2.5))])
K["splash.feet"]=F(sprays=[drops(3,[.04,.08],[1,2],[.3,1]),foam(1,[.5,.8],[.18,.28],.5,.4)])
K["wake.bow"]=F(sprays=[foam(2,[.7,1.3],[.35,.6],.7,.45,(.6,1.8))])
K["wake.stern"]=F(sprays=[foam(2,[1.6,3.0],[.45,.8],.55,.34,(.1,.7))])
K["dust.hooves"]=F(sprays=[F(sheet=1,burst=1,life=[.9,1.9],size=[.25,.45],grow=.75,alpha=.34,colours=earth,earth=.8,**{"from":[[-.4,.4],[.1,.3],[-.6,.2]]},speed=[[-.4,.4],[.3,1.0],[-.2,.6]],drag=1.2,turn=[-3.1,3.1],spin=[-.6,.6],wind=.4,rise=.12,fall=.75,soft=.6)])
# Nature.
leaf=lambda cell,rate:F(sheet=4,cell=cell,rate=rate,life=[5,7.5],size=[.16,.24],**{"from":[[-4,4],[6,10],[-4,4]]},speed=[[-.3,.3],[-1.3,-.9],[-.3,.3]],turn=[-3.1,3.1],spin=[-2.2,2.2],wind=.5,sway=1.1,rise=.05,fall=.12,soft=0)
K["leaves.dry"]=F(sprays=[leaf(6,.55)],far=130)
K["leaves.green"]=F(sprays=[leaf(7,.35)],far=130)
K["leaves.blossom"]=F(sprays=[leaf(8,1.8)],far=150)
# The crown of a felled tree strikes the ground.
K["tree.lands"]=F(sprays=[puff(9,[1.4,2.8],[.8,1.4],.6,.42,[1,3.5],(.4,1.6)),F(sheet=4,cell=7,burst=26,life=[1.4,3.0],size=[.16,.34],**{"from":[[-2.6,2.6],[.4,2.2],[-4,4]]},speed=[[-2,2],[2,5],[-2,2]],drag=1.6,force=[0,-3.2,0],turn=[-3.1,3.1],spin=[-5,5],sway=.6,rise=0,fall=.25,soft=0),clods(6,[.05,.14],[2,4],[.5,2])],far=260)
K["glint"]=F(sprays=[F(sheet=4,cell=2,rate=1.1,life=[.6,1.0],size=[.45,.8],**{"from":[[-2.6,2.6],[.8,3.4],[-2.6,2.6]]},turn=[-.4,.4],spin=[-1,1],bright=2.2,glow=1,alpha=.75,colours=[[1,.88,.55],[1,.97,.85]],rise=.4,fall=.5,soft=.3)],far=170)
K["glint.small"]=F(sprays=[dict(K["glint"]["sprays"][0],rate=.6,**{"from":[[-1.4,1.4],[.4,1.6],[-1.4,1.4]]})],far=150)
veil=lambda cell,rate,size,alpha,colours,box,height,up=(0,0):F(sheet=4,cell=cell,cells=4,rate=rate,life=[14,22],size=size,alpha=alpha,colours=colours,**{"from":[[-box,box],height,[-box,box]]},speed=[[1.5,3.5],up,[.4,1.2]],turn=[-.25,.25],spin=[-.01,.01],rise=.3,fall=.35,soft=5)
sand=[[.86,.70,.46],[.94,.80,.58]]; red=[[.74,.42,.26],[.82,.50,.32]]
# Bright and dusky clouds, so that they stand out from ground of the same colour.
blown=[[.62,.46,.28],[1,.93,.76]]; blown_red=[[.52,.28,.17],[.98,.72,.52]]
K["veil.sand"]=F(sprays=[veil(32,.22,[8,15],.50,[[.72,.56,.36],[1,.90,.70]],6,[2,5])],far=420)
K["veil.snow"]=F(sprays=[veil(32,.2,[8,15],.42,[[.92,.95,1],[1,1,1]],14,[.5,3])],far=420)
K["storm.sand"]=F(sprays=[veil(32,1.5,[10,18],.62,blown,46,[2,8]),veil(36,.5,[14,24],.46,blown,46,[6,16])],far=480)
K["storm.red"]=F(sprays=[veil(32,1.5,[10,18],.62,blown_red,46,[2,8]),veil(36,.5,[14,24],.46,blown_red,46,[6,16])],far=480)
K["cloud"]=F(sprays=[F(sheet=0,rate=.05,life=[60,90],size=[10,20],grow=.10,alpha=.42,colours=[[.92,.94,.98],[1,1,1]],**{"from":[[-5,5],[118,128],[-5,5]]},speed=[[.7,1.1],[-.05,.05],[.2,.5]],turn=[-3.1,3.1],spin=[-.02,.02],rise=.2,fall=.3,soft=6)],far=700)
K["smoke.volcano"]=F(sprays=[smoke(1.6,[26,38],[5,8],.55,.62,(.16,.15,.15),(.36,.34,.33),(3.4,5.0),2,1.2,2.5)],far=900)
K["smoke.column"]=F(sprays=[smoke(2.2,[12,17],[1.0,1.5],.38,.42,(.42,.40,.39),(.66,.64,.62),(1.8,2.6),.5,1.0)],far=520)
K["spray.fall"]=F(sprays=[F(sheet=1,rate=9,life=[1.4,2.8],size=[.9,1.6],grow=.8,alpha=.42,colours=[[.88,.94,.97],[1,1,1]],**{"from":[[-2.6,2.6],[0,.6],[-1,1]]},speed=[[-.5,.5],[.8,2.4],[.2,1.4]],turn=[-3.1,3.1],spin=[-.5,.5],rise=.12,fall=.75,soft=.8)],far=360)
K["firework"]=F(sprays=[F(sheet=4,cell=0,burst=70,life=[1.0,1.9],size=[.10,.20],speed=[[-7,7],[-5,8],[-7,7]],drag=1.6,force=[0,-2.5,0],bright=7,glow=1,colours=[[1,.55,.2],[1,.85,.5]],rise=0,fall=.6,soft=0)])
json.dump(K,open("game/art/effects/effects.json","w",newline="\n"),indent=1); print(len(K),"effects")
