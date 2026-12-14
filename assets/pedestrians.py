"""Two daytime residents, in metres, facing -Y. Build in Blender 4.3+."""
from pathlib import Path
# Use the same procedural mesh primitives and rig naming as the other actors.
source = Path(__file__).with_name('actors.py').read_text()
exec(source.split('# 01 Alley courier.')[0])
origins={'clerk':-.53, 'local':.53}
pivots=dict.fromkeys(origins,.91)
suit=mat('Midnight wool','2f3f55')
lapel=mat('Worsted lapel','40506b')
tie=mat('Wine red silk','953035')
leather=mat('Mahogany leather','472c28',False,0,.28)
linen=mat('Natural linen','fff5de')
denim=mat('Washed indigo','405775')
jacket=mat('Saffron twill','c27536')
rib=mat('Tan cuff','99532d')
canvas=mat('Field canvas','415b46')
face=mat('Skin','dd9e79')
lips=mat('Lip','924b3c')
coffee=mat('Chestnut','432b27')
ink=mat('Black hair','1e1c20')

def fold(m,*v):
    geom(list(v),[tuple(range(len(v))),tuple(reversed(range(len(v))))],m)

for actor in origins:
    change(actor)
    clerk=actor=='clerk'
    top=suit if clerk else jacket
    h=1.63 if clerk else 1.553
    sh=h-.202
    for s,label in ((1,'legL'),(-1,'legR')):
        target(label)
        x=s*.092
        # Shoe welt, outsole and upper.
        shell([(x,-.044,.004,.059,.132),(x,-.044,.036,.06,.135)],rubber if clerk else linen,chamfer=.41)
        shell([(x,-.044,.035,.059,.132),(x,-.046,.068,.058,.126),
               (x,.002,.115,.048,.068),(x,.002,.155,.044,.056)],leather if clerk else tie,8)
        if not clerk:
            for j in range(2):
                fold(linen,*[(x+dx,-.116+.022*j+dy,.082+.011*j+dy*.5) for dx,dy in [(-.032,-.004),(.032,-.004),(.032,.004),(-.032,.004)]])
        shell([(x,0,.117,.068,.081),(x,-.004,.16,.074,.081),
               (x,.007,.284,.068,.077),(x,-.015,.444,.064,.074),
               (x,-.024,.497,.072,.078),(x,.015,.802,.088,.124),
               (x,.011,.949,.09,.109)],suit if clerk else denim,8)
        if not clerk:
            shell([(x,0,.13,.075,.084),(x,0,.174,.077,.086)],tip,6)
    target()
    # Hip and torso. Shoulder cap tapers into the neck.
    shell([(0,.016,.847,.168,.122),(0,.009,.975,.175,.122),
           (0,.01,1.044,.163,.105)],suit if clerk else denim,10)
    hem=.867 if clerk else .997
    shell([(0,0,hem,.195,.139),(0,.004,1.087,.169,.117),(0,-.008,sh-.089,.194,.134),
           (0,.0,sh-.013,.219,.124),(0,0,sh+.032,.126,.102),(0,-.006,sh+.043,.069,.084)],top,12)
    beam((0,-.008,sh+.013),(0,-.009,h-.051),.065,.058,face,8)
    # Tailoring over the chest.
    fold(linen,(-.088,-.115,sh+.04),(.088,-.115,sh+.04),
         (.012,-.15,sh-.232),(-.012,-.15,sh-.232))
    if clerk:
        fold(tie,(-.027,-.13,sh+.011),(.027,-.13,sh+.011),(.014,-.146,sh-.026),
             (.025,-.162,sh-.164),(0,-.163,sh-.212),(-.025,-.162,sh-.164),(-.014,-.146,sh-.026))
        for s in [-1,1]:
            fold(lapel,(s*.071,-.119,sh+.044),(s*.141,-.106,sh-.007),
                 (s*.116,-.141,sh-.026),(s*.138,-.14,sh-.06),(0,-.144,sh-.304))
            fold(white,(0,-.139,sh+.021),(s*.067,-.119,sh+.044),(s*.058,-.15,sh-.049))
            panel(s*.117,-.099,1.022,.09,.02,.022,lapel)
        fold(white,(.068,-.141,sh-.121),(.134,-.114,sh-.112),(.112,-.122,sh-.095))
    else:
        fold(linen,(-.048,-.148,sh-.068),(.047,-.148,sh-.068),(.06,-.143,.996),(-.039,-.143,.996))
        shell([(0,-.008,sh+.009,.105,.107),(0,-.017,sh+.079,.103,.094)],ivory,8)
        panel(0,.171,1.205,.257,.152,.343,canvas,.34)
        panel(0,.252,1.143,.218,.057,.142,leather,.35)
        panel(0,.282,1.167,.205,.011,.023,rib)
        for s in [-1,1]:
            pipe([(s*.114,.17,sh-.059),(s*.124,.014,sh+.038),
                  (s*.127,-.116,sh-.089),(s*.156,-.074,1.086)],.016,canvas,4)
    for s in [-1,1]:
        # Asymmetric arms to suggest gait. Commuter carries a satchel.
        x=.228*s
        wrist=.896 if clerk else .907
        y=.019 if s==1 else -.139
        shell([(x*1.16,y,wrist,.042,.051),(x*1.14,y*.75,wrist+.103,.057,.062),
               (x*1.1,y*.63+.039,sh-.281,.057,.063),(x*.922,0,sh-.057,.075,.086),
               (x*.834,.0,sh,.044,.071)],top,8)
        beam((x*1.16,y,wrist-.013),(x*1.16,y,wrist+.023),.046,.047,linen if clerk else rib,7)
        ball((x*1.16,y,wrist-.058),(.035,.042,.071),face,7,4)
    if clerk:
        panel(.279,.019,.633,.088,.358,.244,leather)
        panel(.321,.019,.687,.015,.354,.104,hoof)
        pipe([(.278,-.058,.737),(.278,-.044,.828),(.278,.082,.828),(.278,.096,.737)],.011,hoof,5)
        panel(.335,.019,.648,.012,.044,.029,silver)
    # Profile, ears, brows and simple asymmetrical hairline.
    shell([(0,-.056,h-.102,.038,.049),(0,-.041,h-.075,.069,.076),
           (0,-.021,h-.003,.084,.103),(0,-.013,h+.063,.078,.092),
           (0,0,h+.102,.056,.057)],face,10)
    fold(face,(-.014,-.119,h-.015),(0,-.144,h-.033),(.014,-.119,h-.015),(0,-.114,h+.014))
    fold(lips,(-.024,-.118,h-.058),(0,-.121,h-.065),(.024,-.118,h-.058))
    for s in [-1,1]:
        ball((s*.079,-.005,h-.018),(.015,.018,.029),face,6,3)
        fold(ink,(s*.014,-.123,h+.008),(s*.055,-.108,h+.007),(s*.04,-.116,h-.001))
        fold(coffee,(s*.012,-.119,h+.024),(s*.058,-.108,h+.027),(s*.043,-.116,h+.032))
    brow=ink if clerk else coffee
    shell([(0,.038,h-(.066 if clerk else .196),.075 if clerk else .105,.065),
           (0,.033,h-.017,.092,.079),(0,-.011,h+.054,.097,.111),
           (0,-.013,h+.095,.088,.104),(0,-.005,h+.129,.038,.056)],brow,10)
    for s in [-1,1]:
        fold(brow,(s*.063,-.098,h+.082),(-.026,-.127,h+.091),
             (s*.066,-.113,h+.021),(s*.082,-.066,h-.032))
        if not clerk:
            shell([(s*.089,-.035,h-.185,.013,.036),(s*.085,-.028,h-.062,.024,.053),
                   (s*.072,-.056,h+.047,.021,.056)],coffee,6)
exec(source[source.index('# One mesh per animation channel'):])
