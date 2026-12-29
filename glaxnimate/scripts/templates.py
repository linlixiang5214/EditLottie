"""Original, editable examples for character, UI and indicator motion."""
import math
from draw import Scene, path as P, oval as O, rect as R, star as S
from motion import color

INK = '#122c47'
DEEP = '#0a223b'
STEEL = '#246281'
MINT = '#58e3c2'
ICE = '#c2f4eb'
SNOW = '#fffbed'
GOLD = '#ffb64f'
PEACH = '#ff8657'
WHITE = '#ffffff'


def sky(s):
    s.layer('Dust',O(79,314,4,4,MINT),O(400,90,3,3,PEACH),O(431,113,5,5,ICE),
            O(166,52,4,4,MINT),O(349,431,4,4,PEACH),O(437,343,3,3,ICE),
            O(65,185,3,3,GOLD),O(128,365,3,3,ICE),O(295,48,3,3,ICE))
    for i,(x,y,r,c) in enumerate([(91,134,15,GOLD),(388,376,12,MINT),(360,59,12,GOLD),
                                  (462,192,10,MINT),(101,337,8,PEACH)]):
        idx = s.layer('Glimmer '+str(i+1),S(x,y,r,c),pivot=(x,y))
        phase = i*13+18
        s.track(idx,'s',[(0,66),(phase,120),(phase+27,40),(phase+58,100),(166,66),(180,66)])
        s.track(idx,'r',[(0,0),(phase,14),(phase+42,-10),(150,0),(180,0)])
    planet = s.layer('Ringed moon',
        O(81,242,26,26,PEACH,INK,4),
        P('M60 232 Q76 206 98 228 Q79 223 60 245 Z',GOLD),
        P('M55 242 C15 274 152 223 105 231',None,INK,11),
        P('M55 242 C15 274 152 223 105 231',None,SNOW,5),
        O(74,230,3,3,SNOW),pivot=(81,242))
    s.track(planet,'p',[(0,[-10,16]),(83,[-10,29]),(180,[-10,16])])
    s.track(planet,'r',[(0,-8),(92,12),(180,-8)])


def body(s,root,accent):
    tail = s.layer('Tail',
        P('M203 348 C150 369 163 309 123 306 C83 303 104 383 148 401 Q181 414 225 379 Z',accent,INK,7),
        P('M133 386 C98 353 100 299 129 311 Q146 318 151 337 Q131 333 136 349 Q119 347 133 386 Z',SNOW),
        P('M147 385 Q160 372 159 362 L168 365 Q171 381 159 392 Z',PEACH),pivot=(204,360),parent=root)
    s.track(tail,'r',[(0,0),(27,9),(64,-7),(102,5),(135,-10),(168,2),(180,0)])
    for i,x in enumerate((212,293)):
        leg = s.layer(('West' if not i else 'East')+' boot',
            R(x,394,48,78,22,ICE,INK,7),R(x,419,55,35,16,MINT,INK,7),
            R(x,411,49,24,12,SNOW,INK,5),R(x,392,39,9,4,STEEL),pivot=(x,371),parent=root)
        a = 1 if i else -1
        s.track(leg,'r',[(0,-a*16),(32+i*11,-a*26),(82+i*9,-a*10),(134+i*7,-a*24),(180,-a*16)])
    left = s.layer('Port glove',
        P('M205 281 Q164 282 150 328 Q149 353 174 351 Q201 335 222 310 Z',SNOW,INK,7),
        P('M161 307 L191 327',None,INK,15),P('M161 307 L191 327',None,MINT,7),
        O(157,340,21,23,MINT,INK,6),O(174,332,9,10,MINT,INK,5),
        P('M145 343 Q143 333 151 330',None,ICE,4),pivot=(202,296),parent=root)
    s.track(left,'r',[(0,6),(46,-6),(101,8),(146,-12),(180,6)])
    arm = s.layer('Waving arm',
        P('M312 293 C343 309 368 304 392 275 L425 294 C421 350 349 361 307 331 Z',SNOW,INK,7),
        P('M324 333 Q399 345 418 299 L402 300 Q367 329 324 319 Z',ICE),
        P('M392 283 L418 301',None,INK,20),P('M392 283 L418 301',None,MINT,10),
        pivot=(317,307),parent=root)
    glove = s.layer('Waving glove',
        P('M396 281 Q380 273 380 256 Q380 244 394 248 L404 232 C419 211 448 227 443 247 Q442 268 418 293 Z',MINT,INK,6),
        P('M407 243 Q420 223 430 237',None,ICE,6),
        P('M397 260 L394 248',None,INK,5),O(418,261,7,8,STEEL),
        pivot=(405,284),parent=arm)
    s.track(arm,'r',[(0,29),(45,25),(87,31),(90,29),(101,36),(119,-6),(132,4),(145,-6),(158,6),(174,29),(180,29)])
    s.track(glove,'r',[(0,4),(45,-5),(90,4),(108,14),(119,-34),(132,22),(145,-34),(158,19),(174,4),(180,4)])
    s.layer('Flight suit',
        R(252,336,145,123,53,ICE,INK,7),R(252,327,132,110,48,SNOW),
        R(251,378,114,12,6,STEEL,INK,4),R(250,379,34,18,5,MINT,INK,4),
        R(251,339,78,44,12,INK),R(238,339,33,25,6,STEEL),
        S(238,339,10,GOLD),O(268,334,4,4,PEACH),O(280,334,4,4,MINT),
        R(274,346,20,4,2,ICE),R(251,299,143,22,11,MINT,INK,6),parent=root)


def helmet(s,root,accent):
    head = s.layer('Helmet',
        O(252,187,135,124,ICE,INK,8),
        O(252,179,129,114,SNOW),
        R(125,194,35,63,16,MINT,INK,7),R(379,194,35,63,16,MINT,INK,7),
        R(120,192,8,31,4,ICE),R(384,192,8,31,4,ICE),
        O(252,190,116,103,STEEL,INK,7),O(252,197,111,94,DEEP),
        P('M176 106 Q211 75 250 80',None,WHITE,8),
        P('M333 263 Q303 290 276 291',None,WHITE,6),
        R(252,81,47,15,7,INK),R(252,81,30,5,2,MINT),
        pivot=(252,284),parent=root)
    s.track(head,'r',[(0,-2),(37,2),(72,-3),(90,-2),(101,3),(124,-6),(153,-3),(180,-2)])
    cat = s.layer('Nova',
        P('M161 220 Q160 196 176 177 L181 131 Q183 115 197 124 L227 145 Q250 139 276 145 L305 123 Q318 115 321 131 L327 176 Q345 197 343 222 C341 257 300 277 252 277 C207 277 164 258 161 220 Z',accent,INK,6),
        P('M188 167 L191 137 L213 152 Z',PEACH),
        P('M291 152 L311 136 L316 166 Z',PEACH),
        P('M232 147 Q238 146 242 146 L240 159 Q236 168 232 147 Z',PEACH),
        P('M246 146 L258 146 L254 165 Q251 173 248 165 Z',PEACH),
        P('M263 146 L273 147 Q267 169 265 159 Z',PEACH),
        P('M166 223 Q188 213 210 228 Q226 237 242 219 Q252 210 263 219 Q277 237 295 228 Q317 213 339 223 Q331 270 252 274 Q175 271 166 223 Z',SNOW),
        O(191,222,11,6,PEACH),O(313,222,11,6,PEACH),
        P('M242 217 Q252 213 262 217 Q262 221 252 226 Q242 221 242 217 Z',INK),
        P('M236 229 Q244 239 252 226 Q260 239 268 229',None,INK,4),
        P('M196 182 Q201 177 210 179',None,INK,4),P('M294 179 Q303 177 308 182',None,INK,4),
        pivot=(252,223),parent=head)
    s.track(cat,'p',[(0,[0,0]),(18,[0,0]),(33,[-5,2]),(59,[-5,2]),(72,[0,0]),(90,[0,0]),
                     (118,[5,-3]),(153,[5,-3]),(171,[0,0]),(180,[0,0])])
    eyes = s.layer('Eyes',*[shape for x in (209,295) for shape in
                    (O(x,204,10,14,INK),O(x-3,199,3.7,4,WHITE),O(x+3,209,2,2,STEEL))],
                    pivot=(252,204),parent=cat)
    s.track(eyes,'s',[(0,100),(41,100),(44,[104,8]),(45,[104,8]),(49,100),(106,100),
                      (109,[104,8]),(110,[104,8]),(114,100),(180,100)])
    s.layer('Visor reflections',
        P('M149 178 Q156 132 195 114 Q169 138 162 181 Z',ICE,alpha=42),
        O(155,193,5,6,WHITE,alpha=70),P('M330 138 Q348 156 351 173',None,ICE,6,55),
        S(338,182,8,WHITE),parent=head)


def nova(accent=GOLD):
    s = Scene('Nova · Space walk',frames=180)
    s.marker('float',0,90)
    s.marker('wave',90,90)
    sky(s)
    root = s.layer('Zero gravity',pivot=(252,270))
    s.track(root,'p',[(0,[0,0]),(37,[0,-13]),(90,[0,0]),(127,[0,-13]),(180,[0,0])])
    s.track(root,'r',[(0,0),(37,2.5),(90,0),(127,-3),(180,0)])
    body(s,root,accent)
    helmet(s,root,accent)
    # Wave in front of the visor, keep the sleeve behind the suit.
    layers = s.d['layers']
    layers.insert(0, layers.pop(next(i for i,l in enumerate(layers) if l['nm']=='Waving glove')))
    for layer in layers:
        if layer['nm'] not in ('Ringed moon','Tail','West boot','East boot','Port glove') and not layer['nm'].startswith('Glimmer '):
            continue
        for prop in layer['ks'].values():
            if prop['a']:
                original = prop['k']
                prop['k'] = [dict(k,t=k['t']/2) for k in original[:-1]] + [dict(k,t=90+k['t']/2) for k in original]
    return s.d


def signal(accent=MINT):
    s = Scene('Signal',width=128,height=128,frames=60)
    s.marker('playing',0,60)
    for i,h in enumerate((36,66,88,66,36)):
        x = 20+22*i
        bar = s.layer('Band '+str(i+1),R(x,64,13,h,6.5,accent),pivot=(x,64))
        levels = (58,96,48,78,37,100,49,81)
        s.track(bar,'s',[(j*7.5,[100,levels[(j+3*i)%8]]) for j in range(9)])
    return s.d


def orbit(accent=GOLD):
    s = Scene('Orbit',width=240,height=240,frames=90)
    s.marker('loop',0,90)
    s.layer('Orbit track',O(120,120,88,88,None,STEEL,3,65))
    sun = s.layer('Sun',O(120,120,52,52,accent),O(120,120,45,45,INK),S(120,120,30,accent,aspect=1),pivot=(120,120))
    s.track(sun,'s',[(0,100),(45,87),(90,100)])
    s.track(sun,'r',[(0,0),(90,90)],'linear')
    dots = []
    for i in reversed(range(11)):
        t = i*.148
        dots.append(O(120-88*math.sin(t),120-88*math.cos(t),11-i*.82,11-i*.82,MINT,alpha=100-i*8))
    moon = s.layer('Comet',*dots,pivot=(120,120))
    s.track(moon,'r',[(0,0),(90,360)],'linear')
    return s.d


TEMPLATES = {f.__name__:f for f in (nova,signal,orbit)}


def create(name,accent=None):
    if accent:
        color(accent)
        return TEMPLATES[name](accent)
    return TEMPLATES[name]()
