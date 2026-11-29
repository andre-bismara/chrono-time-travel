#!/usr/bin/env python3
"""Gera gráficos, mapas e textos do jogo em src/data.inc."""
import textwrap
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import audio

out = []
# Append labelled bytes to the assembly output.
def emit(label, data):
    out.append(f"{label}:")
    for i in range(0, len(data), 16):
        out.append("  .byte " + ",".join(f"${b:02X}" for b in data[i:i+16]))

# ---------- fonte 8x8 com acentos ----------
# Split a pixel-art string into rows.
def g(rows): return rows.split()
UP = {
'A':'.###. #...# #...# ##### #...# #...# #...#','B':'####. #...# #...# ####. #...# #...# ####.',
'C':'.###. #...# #.... #.... #.... #...# .###.','D':'####. #...# #...# #...# #...# #...# ####.',
'E':'##### #.... #.... ####. #.... #.... #####','F':'##### #.... #.... ####. #.... #.... #....',
'G':'.###. #...# #.... #.### #...# #...# .###.','H':'#...# #...# #...# ##### #...# #...# #...#',
'I':'.###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.','J':'..### ...#. ...#. ...#. ...#. #..#. .##..',
'K':'#...# #..#. #.#.. ##... #.#.. #..#. #...#','L':'#.... #.... #.... #.... #.... #.... #####',
'M':'#...# ##.## #.#.# #.#.# #...# #...# #...#','N':'#...# ##..# #.#.# #..## #...# #...# #...#',
'O':'.###. #...# #...# #...# #...# #...# .###.','P':'####. #...# #...# ####. #.... #.... #....',
'Q':'.###. #...# #...# #...# #.#.# #..#. .##.#','R':'####. #...# #...# ####. #.#.. #..#. #...#',
'S':'.#### #.... #.... .###. ....# ....# ####.','T':'##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..',
'U':'#...# #...# #...# #...# #...# #...# .###.','V':'#...# #...# #...# #...# #...# .#.#. ..#..',
'W':'#...# #...# #...# #.#.# #.#.# #.#.# .#.#.','X':'#...# #...# .#.#. ..#.. .#.#. #...# #...#',
'Y':'#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..','Z':'##### ....# ...#. ..#.. .#... #.... #####',
'0':'.###. #...# #..## #.#.# ##..# #...# .###.','1':'..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.',
'2':'.###. #...# ....# ...#. ..#.. .#... #####','3':'##### ...#. ..#.. ...#. ....# #...# .###.',
'4':'...#. ..##. .#.#. #..#. ##### ...#. ...#.','5':'##### #.... ####. ....# ....# #...# .###.',
'6':'..##. .#... #.... ####. #...# #...# .###.','7':'##### ....# ...#. ..#.. .#... .#... .#...',
'8':'.###. #...# #...# .###. #...# #...# .###.','9':'.###. #...# #...# .#### ....# ...#. .##..',
'b':'#.... #.... ####. #...# #...# #...# ####.','d':'....# ....# .#### #...# #...# #...# .####',
'f':'..##. .#... .#... ###.. .#... .#... .#...','h':'#.... #.... ####. #...# #...# #...# #...#',
'k':'#.... #.... #..#. #.#.. ##... #.#.. #..#.','l':'.##.. ..#.. ..#.. ..#.. ..#.. ..#.. .###.',
't':'.#... .#... ###.. .#... .#... .#..# ..##.',
' ':'..... ..... ..... ..... ..... ..... .....','.':'..... ..... ..... ..... ..... .##.. .##..',
',':'..... ..... ..... ..... .##.. ..#.. .#...','!':'..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..',
'?':'.###. #...# ....# ...#. ..#.. ..... ..#..',':':'..... .##.. .##.. ..... .##.. .##.. .....',
'-':'..... ..... ..... ##### ..... ..... .....',"'":'..#.. ..#.. ..... ..... ..... ..... .....',
'"':'.#.#. .#.#. ..... ..... ..... ..... .....','/':'....# ...#. ...#. ..#.. .#... .#... #....',
'>':'.#... ..#.. ...#. ....# ...#. ..#.. .#...','(':'...#. ..#.. .#... .#... .#... ..#.. ...#.',
')':'.#... ..#.. ...#. ...#. ...#. ..#.. .#...','+':'..... ..#.. ..#.. ##### ..#.. ..#.. .....',
}
# minúsculas baixas: 5 linhas (as 2 de cima ficam livres para o acento)
LOW = {
'a':'.###. ....# .#### #...# .####','c':'.###. #.... #.... #...# .###.','e':'.###. #...# ##### #.... .###.',
'g':'.#### #...# .#### ....# .###.','i':'.##.. ..#.. ..#.. ..#.. .###.','j':'...#. ...#. ...#. #..#. .##..',
'm':'##.#. #.#.# #.#.# #.#.# #.#.#','n':'####. #...# #...# #...# #...#','o':'.###. #...# #...# #...# .###.',
'p':'####. #...# ####. #.... #....','q':'.#### #...# .#### ....# ....#','r':'#.##. ##..# #.... #.... #....',
's':'.#### #.... .###. ....# ####.','u':'#...# #...# #...# #..## .##.#','v':'#...# #...# #...# .#.#. ..#..',
'w':'#...# #...# #.#.# #.#.# .#.#.','x':'#...# .#.#. ..#.. .#.#. #...#','y':'#...# #...# .#### ....# .###.',
'z':'##### ...#. ..#.. .#... #####',
}
ACC = {'acute':['...#.','..#..'],'grave':['.#...','..#..'],'circ':['..#..','.#.#.'],'tilde':['.##.#','#.##.']}
glyphs = {k: g(v) for k, v in UP.items()}
for k, v in LOW.items():
    glyphs[k] = ['.....', '.....'] + g(v)
glyphs['i'] = g('..#.. ..... .##.. ..#.. ..#.. ..#.. .###.')
glyphs['j'] = g('...#. ..... ...#. ...#. ...#. #..#. .##..')
for ch, base, a in [(c,b,a) for a,pairs in {'acute':'áaéeíióoúu','grave':'àa','circ':'âaêeôo','tilde':'ãaõo'}.items()
                    for c,b in zip(pairs[::2], pairs[1::2])]:
    low = g(LOW[base])
    glyphs[ch] = ACC[a] + low
    U = g(UP[base.upper()])
    glyphs[ch.upper()] = ACC[a] + [U[0],U[1],U[3],U[4],U[6]]
glyphs['ç'] = ['.....','.....'] + g(LOW['c'])[:4] + ['.###.']
glyphs['ç'] = g('..... ..... .###. #.... #...# .###. ..#..') + ['.##..']
glyphs['Ç'] = g('.###. #...# #.... #.... #...# .###. ..#.. .##..')

# letras com perna e ajustes
for k, v in {'p':'####. #...# #...# ####. #.... #....', 'q':'.#### #...# #...# .#### ....# ....#',
             'g':'.#### #...# #...# .#### ....# .###.', 'y':'#...# #...# #...# .#### ....# .###.'}.items():
    glyphs[k] = ['.....', '.....'] + g(v)
glyphs['Í'] = g('...#. ..#.. ..... .###. ..#.. ..#.. .###.')

# Encode an 8x8 tile in 2-bit planar format.
def tile2(rows):  # rows: 8 listas de 8 índices 0..3 -> 16 bytes
    b = []
    for r in rows:
        b.append(sum(((r[x] & 1) << (7-x)) for x in range(8)))
        b.append(sum((((r[x] >> 1) & 1) << (7-x)) for x in range(8)))
    return b

CODE = {}
font = [0]*16                                   # 0 = transparente
for ch, rows in glyphs.items():
    CODE[ch] = len(font)//16
    px = [[2]*8 for _ in range(8)]
    for y, r in enumerate(rows[:8]):
        for x, c in enumerate(r):
            if c == '#': px[y][x+1] = 1
    font += tile2(px)
# Add a procedurally drawn symbol to the font.
def special(name, fn):
    global font
    CODE[name] = len(font)//16
    font += tile2([[fn(x,y) for x in range(8)] for y in range(8)])
edge = lambda d: 3 if d in (2,3) else (0 if d < 2 else 2)
special('BOX_TL', lambda x,y: edge(min(x,y))); special('BOX_T', lambda x,y: edge(y))
special('BOX_TR', lambda x,y: edge(min(7-x,y))); special('BOX_L', lambda x,y: edge(x))
special('BOX_R', lambda x,y: edge(7-x)); special('BOX_BL', lambda x,y: edge(min(x,7-y)))
special('BOX_B', lambda x,y: edge(7-y)); special('BOX_BR', lambda x,y: edge(min(7-x,7-y)))
assert len(font)//16 < 200
emit("font", font)

# Encode text with the game's character codes.
def enc(s):
    return [0xFE if c == '\n' else CODE[c] for c in s] + [0]

# ---------- cenários (metatiles 16x16, 3 cores) ----------
# Deterministic noise for textures.
def noise(x,y,s): return (x*7 + y*13 + x*y*3 + s) % 17
# Ground texture.
def m_ground(x,y): return 2 if noise(x,y,0)==0 else 1
# Path texture.
def m_path(x,y): return 3 if noise(x,y,5)==0 else 1
# Tree block.
def m_tree(x,y):
    if (x-7.5)**2 + (y-6)**2 < 40: return 3 if noise(x,y,2)<4 else 2
    if 6<=x<=9 and y>=11: return 3
    return 1
# Brick wall block.
def m_wall(x,y): return 3 if y%5==0 or (x+(y//5)*8)%16==0 else 2
# House block.
def m_house(x,y):
    if y < 8: return 3 if abs(x-7.5) <= y+1 else 1
    if 6<=x<=9 and y>=11: return 3
    return 2 if 1<=x<=14 else 1
# Water block.
def m_water(x,y): return 3 if (y%6==2 and (x+y)%8<4) else 2
META = [m_ground, m_tree, m_wall, m_house, m_water, m_path]
SOLID = [0,1,1,1,1,0]
bg = []
for fn in META:
    for qy in (0,8):
        for qx in (0,8):
            bg += tile2([[fn(qx+x,qy+y) for x in range(8)] for y in range(8)])
emit("bgtiles", bg)

# Hex colour to SNES 15-bit bytes.
def rgb(h):
    r,gg,b = (int(h[i:i+2],16)>>3 for i in (0,2,4))
    v = r | gg<<5 | b<<10
    return [v & 255, v >> 8]

MAPS = [
 # vila
 ["################","#T..T..TT..T..T#","#.HH........HH.#","#..............#","#..............#","#.....,,,,.....#",
  "#T....,,,,....T#","#.....,,,,.....#","#..............#","#.WW........HH.#","#.WW...........#","#T............T#","#..T..T..T..T..#","################"],
 # passado
 ["TTTTTTTTTTTTTTTT","T..TT......TT..T","TT............TT","T..............T","T..............T","T.....,,,,.....T",
  "TT....,,,,....TT","T.....,,,,.....T","T..............T","T...........WW.T","T...........WW.T","TT............TT","T..TT..TT..TT..T","TTTTTTTTTTTTTTTT"],
 # futuro
 ["################","#.##........##.#","#.#..........#.#","#..............#","#..............#","#.....,,,,.....#",
  "#W....,,,,....W#","#.....,,,,.....#","#..............#","#.##...........#","#.#............#","#..............#","#..##..##..##..#","################"],
 # torre
 ["################","#.W..........W.#","#.W..........W.#","#..............#","#..............#","#..#..,,,,..#..#",
  "#.....,,,,.....#","#..#..,,,,..#..#","#..............#","#..#........#..#","#.....,,,,.....#","#.W...,,,,...W.#","#.W..........W.#","################"],
 # arena (batalha)
 ["................"]*3 + ["................"]*4 + [",,,,,,,,,,,,,,,,"] + ["................"]*6,
]
PALS = [("102040","58a048","78c060","205828"), ("081810","386830","508840","103818"),
        ("181018","686070","888090","c05828"), ("080818","302858","483878","8868c8"),
        ("000010","101030","302860","6050a0")]
CHARS = {'.':0,'T':1,'#':2,'H':3,'W':4,',':5}
for i,(m,p) in enumerate(zip(MAPS,PALS)):
    assert len(m)==14 and all(len(r)==16 for r in m), i
    tm = [0]*2048
    for cy in range(14):
        for cx in range(16):
            n = CHARS[m[cy][cx]]
            for q,(dx,dy) in enumerate([(0,0),(1,0),(0,1),(1,1)]):
                o = ((cy*2+dy)*32 + cx*2+dx)*2
                tm[o] = n*4+q
    emit(f"map{i}", tm)
    emit(f"col{i}", [SOLID[CHARS[c]] for r in m for c in r])
    emit(f"pal{i}", sum((rgb(c) for c in p), []))

# ---------- sprites 16x16 (4bpp) ----------
COL = {'.':0,'k':1,'w':2,'s':3,'r':4,'b':5,'h':6,'g':7,'y':8,'p':9,'c':10,'n':11,'G':12}
objpal = ["000000","101018","f8f8f8","f0b888","d83838","3860d0","804820","48a048","f8d030","9048c0","50d8e8","888898","505060"]
emit("objpal", sum((rgb(c) for c in objpal+["000000"]*3), []))
# Build a 16x16 sprite, mirroring half-width rows.
def S(*rows):
    rows = list(rows)
    # meia largura: espelha as 8 colunas da esquerda
    rows = [r + r[::-1] if len(r)==8 else r for r in rows]
    assert len(rows)==16 and all(len(r)==16 for r in rows), rows
    return rows
SPR = {}
SPR['lia_down'] = S('........','....kkkk','...krrrr','..krrrrr','..krssss','..krsksb'.replace('b','s'),'..krssss','...kssss',
                    '....kbbb','..kkbbbb','..kskbbb','..kskbbb','...kkkkk','....knnk','....khhk','....kkk.')
SPR['lia_up'] = S('........','....kkkk','...krrrr','..krrrrr','..krrrrr','..krrrrr','..krrrrr','...krrrr',
                    '....kbrr','..kkbbbb','..kskbbb','..kskbbb','...kkkkk','....knnk','....khhk','....kkk.')
SPR['lia_side'] = S('................','.....kkkkk......','....krrrrrk.....','...krrrrrrrk....','...krrrrsssk....','...krrrsskskk...','..krrrrssssk....','..krr.ksssk.....',
                    '.....kbbbbk.....','....kbbbbbbk....','....kbbsbbbk....','....kbbsbbk.....','.....kkkkkk.....','.....knnnk......','.....khhhhk.....','.....kkkkk......')
SPR['bento'] = S('......kk','....kkww','...kwwww','..kwwsss','..kwssks','..kwssss','...kswww','....kswk',
                    '...kwwww','..kwwwbw','..kwkwww','..kskwww','...kkwww','....knnk','....khhk','....kkk.')
SPR['rosa'] = S('........','.....kkk','...kkhhh','..khhhhh','..khssss','..khsksk','..khssss','...khsss',
                    '....kppp','...kpppp','..kspppw','..kkppww','...kppww','..kppppw','..kppppp','..kkkkkk')
SPR['iara'] = S('........','....kkkk','...kGGGG','..kGGGGG','..kGssss','..kGsksk','..kGssss','...kGsss',
                    '....kggg','...kgggg','..ksgggg','..kkgyyy','...kgggg','..kggggg','..kggggg','..kkkkkk')
SPR['zeca'] = S('.......y','.......k','...kkkkk','...knnnn','...kncck','...kncck','...knnnn','...kkkkk',
                    '..kGGGGG','.kkGnyyn','.knkGnnn','.kk.kGGG','....kkkk','....knk.','...knnk.','...kkkk.')
SPR['portal'] = S('.....ccc','...ccbbb','..cbbppp','.cbppccc','.cbpcwww','cbpcwwcc','cbpcwcbb','cbpcwcbw',
                    'cbpcwcbw','cbpcwcbb','cbpcwwcc','.cbpcwww','.cbppccc','..cbbppp','...ccbbb','.....ccc')
SPR['lobo'] = S('..k.....','.knk....','.knnk...','.knnnkkk','.knnnnnn','.knykknn','.knyyknn','.knnnnnn',
                    '..knnnnk','..knwknk','...kwwkk','..knnkkk','.knnnnnn','.knnknnn','.knk.knk','.kk...kk')
SPR['drone'] = S('.......r','.......k','....kkkk','..kkGGGG','.kGGGGGG','kGGkkkkk','kGkrrrrr','kGkrwwrr',
                    'kGkrrrrr','kGGkkkkk','.kGGGGGG','..kkGGGG','...yk.kk','..y.....','.y......','........')
SPR['boss1'] = S('y.......','yy......','.yy...kk','..yykkpp','...kpppp','..kppppp','.kpprrpp','.kprwwrp',
                    'kpprrrrp','kppprrpp','kppppppp','kpkwkwkw','kpkkkkkk','kpkkkkkk','kpkwkwkw','kppppppp')
SPR['boss2'] = S('.kpppppp','..kppyyy','.kkpywwy','kpkpywky','kpkpywwy','kp.kpyyy','kk.kpppp','...kpppp',
                    '..kppppp','..kpkppp','.kppkpkk','.kpk.kpk','kppk.kpk','kpk..kpk','kyk..kyk','kk...kk.')
SPR['engr'] = S('......kk','......ky','..kk..ky','..kykkyy','...kyyyy','...kyyyk','kkkyykk.','kyyyk...',
                    'kyyyk...','kkkyykk.','...kyyyk','...kyyyy','..kykkyy','..kk..ky','......ky','......kk')
names = list(SPR)
sheet = [[0]*128 for _ in range(64)]
IDX = {}
for i,n in enumerate(names):
    r, c = i//8, i%8
    IDX[n] = r*32 + c*2
    for y in range(16):
        for x in range(16):
            sheet[r*16+y][c*16+x] = COL[SPR[n][y][x]]
obj = []
for ty in range(0,64,8):
    for tx in range(0,128,8):
        planes = [[], []]
        for y in range(8):
            row = sheet[ty+y][tx:tx+8]
            for p in range(4):
                planes[p//2].append(sum((((row[x]>>p)&1) << (7-x)) for x in range(8)))
        obj += planes[0] + planes[1]
emit("objtiles", obj)
for n,v in IDX.items(): out.append(f"SPR_{n.upper()} = {v}")

# ---------- textos e roteiro ----------
strings = {}
# Assembly label of a string, adding it if new.
def label(text):
    if text not in strings: strings[text] = f"str{len(strings)}"
    return strings[text]
# Split dialogue into pages.
def say(speaker, text):
    first = f"{speaker}:\n" if speaker else ""
    pages, lines = [], textwrap.wrap(text, 28)
    while lines:
        n = 2 if first else 3
        pages.append(first + "\n".join(lines[:n])); lines = lines[n:]
    return "\f".join(pages)

F = dict(NONE=0, QUEST=1, WOLF=2, DRONE=3, BOSS=4, TOWER=5)
scripts = {
'bento_talk': [('ifset','TOWER','b_go'),('ifset','WOLF','b_has1'),('ifset','QUEST','b_wait'),
  ('say','PROF. BENTO','Lia! O relógio da praça parou. O Devorador de Horas está roubando o nosso tempo!'),
  ('say','PROF. BENTO','Minha máquina precisa de duas Engrenagens do Tempo. Uma está no passado e outra no futuro.'),
  ('say','LIA','Deixa comigo, professor. Eu vou buscar as duas!'),
  ('set','QUEST'),('say','','Dois portais se abriram na vila! Chegue perto e aperte A.'),('end',)],
 'b_has1': [('ifset','DRONE','b_both'),('jump','b_wait')],
 'b_both': [('say','PROF. BENTO','Você conseguiu as duas engrenagens! A máquina está pronta.'),
  ('say','PROF. BENTO','O portal do centro leva à Torre do Tempo. Fale com a Dona Rosa antes de entrar. Boa sorte!'),
  ('set','TOWER'),('heal',),('end',)],
 'b_wait': [('say','PROF. BENTO','Precisamos das duas engrenagens. O portal da esquerda leva ao passado. O da direita, ao futuro.'),('end',)],
 'b_go': [('say','PROF. BENTO','A Torre do Tempo espera por você. Acabe com o Devorador de Horas!'),('end',)],
'rosa_talk': [('say','DONA ROSA','Você parece cansada, menina. Tome um chá e leve umas poções.'),('heal',),('potion',),
  ('say','','PV e PM restaurados! Você agora tem 3 poções.'),('end',)],
'iara_talk': [('say','EREMITA IARA','Viajante de outra era... Um lobo de pedra guarda a engrenagem desta floresta.'),
  ('say','EREMITA IARA','Use o Pulso do Tempo quando precisar de força. Leve estas ervas.'),('heal',),('potion',),('end',)],
'zeca_talk': [('say','ROBÔ ZECA','Bip! Ano 2999. Sem o tempo, a cidade virou ruína.'),
  ('say','ROBÔ ZECA','A Sentinela guarda a engrenagem. Cure-se antes de lutar. Bip bip!'),('heal',),('end',)],
'wolf_fight': [('say','LOBO DE PEDRA','GRRRR! Ninguém toca na engrenagem!'),('battle',0),('set','WOLF'),
  ('say','','Você conseguiu a Engrenagem do Passado!'),('end',)],
'drone_fight': [('say','SENTINELA','Intrusa detectada. Iniciando defesa.'),('battle',1),('set','DRONE'),
  ('say','','Você conseguiu a Engrenagem do Futuro!'),('end',)],
'boss_fight': [('say','DEVORADOR','Cada segundo desta terra me pertence. Os seus também!'),
  ('say','LIA','O tempo é de quem vive nele. Devolva!'),('battle',2),('set','BOSS'),('ending',),('end',)],
'go_past': [('map',1,2,8),('end',)], 'go_future': [('map',2,13,8),('end',)],
'go_home1': [('map',0,3,7),('end',)], 'go_home2': [('map',0,12,7),('end',)],
'go_tower': [('map',3,7,11),('end',)], 'go_home3': [('map',0,7,8),('end',)],
}
OPS = dict(end=0, say=1, set=2, ifset=3, battle=4, map=5, heal=6, potion=7, ending=8, jump=9)
for name, ops in scripts.items():
    out.append(f"{name}:")
    for op in ops:
        k = op[0]
        out.append(f"  .byte {OPS[k]}")
        if k=='say': out.append(f"  .word {label(say(op[1],op[2]))}")
        elif k=='set': out.append(f"  .byte {F[op[1]]}")
        elif k=='ifset': out += [f"  .byte {F[op[1]]}", f"  .word {op[2]}"]
        elif k=='jump': out.append(f"  .word {op[1]}")
        elif k in ('battle','map'): out.append("  .byte " + ",".join(map(str,op[1:])))

# entidades: sprite, x, y (células), exige flag, some com flag, roteiro
ENT = [
 [('bento',7,3,0,0,'bento_talk'),('rosa',11,8,0,0,'rosa_talk'),('portal',3,4,'QUEST',0,'go_past'),
  ('portal',12,4,'QUEST',0,'go_future'),('portal',7,11,'TOWER',0,'go_tower')],
 [('portal',2,11,0,0,'go_home1'),('iara',12,7,0,0,'iara_talk'),('lobo',7,3,0,'WOLF','wolf_fight'),('engr',7,1,'WOLF',0,'go_home1')],
 [('portal',13,11,0,0,'go_home2'),('zeca',3,7,0,0,'zeca_talk'),('drone',7,3,0,'DRONE','drone_fight')],
 [('portal',12,11,0,0,'go_home3'),('boss1',7,3,0,'BOSS','boss_fight')],
]
for i,es in enumerate(ENT):
    out.append(f"ent{i}:")
    for s,x,y,need,hide,sc in es:
        out += [f"  .byte SPR_{s.upper()},{x*16},{y*16},{F[need] if need else 0},{F[hide] if hide else 0}", f"  .word {sc}"]
    out.append("  .byte $FF")
for tbl,pre in [("tbl_map","map"),("tbl_col","col"),("tbl_pal","pal"),("tbl_ent","ent")]:
    out.append(f"{tbl}: .word " + ",".join(f"{pre}{i}" for i in range(5 if pre!='ent' else 4)))
names_ = ["VILA AURORA - ANO 512","FLORESTA ANTIGA - ANO 12","CIDADE EM RUÍNAS - ANO 2999","TORRE DO TEMPO"]
out.append("tbl_name: .word " + ",".join(label(n) for n in names_))

# inimigos: sprite, PV, ataque, nome
EN = [('lobo',30,5,'LOBO DE PEDRA'),('drone',44,7,'SENTINELA'),('boss1',95,11,'DEVORADOR DE HORAS')]
out.append("en_spr: .byte " + ",".join(f"SPR_{e[0].upper()}" for e in EN))
out.append("en_hp:  .byte " + ",".join(str(e[1]) for e in EN))
out.append("en_atk: .byte " + ",".join(str(e[2]) for e in EN))
out.append("en_name: .word " + ",".join(label(e[3]) for e in EN))

UI = dict(title="ECOS DO TEMPO", sub="Uma aventura no tempo", press="Aperte START",
  keys="Setas: andar   A: falar", pv="PV", pm="PM", enemy="PV do inimigo:", bar="/", lv="Nível",
  c0="Atacar", c1="Pulso do Tempo (4 PM)", c2="Poção (+30 PV)  x", cursor=">", blank=" ",
  dmg="Lia atacou! Dano:", pulse="Pulso do Tempo! Dano:", drink="Lia bebeu a poção. PV +30",
  nopm="PM insuficiente!", nopot="Você não tem poções!", edmg="O inimigo atacou! Dano:",
  win="Vitória! Lia subiu de nível!\nPV e PM restaurados.", lose="Lia caiu... mas o tempo\nvoltou atrás. Tente de novo!",
  end1="O tempo voltou a correr!", end2="O relógio de Aurora bateu\n  de novo, e Lia voltou\n        para casa.",
  fim="FIM", thanks="Obrigado por jogar!", again="Aperte START", empty="", by="Criado e programado por", author="André Bismara")
for k,v in UI.items(): out.append(f"t_{k} = {label(v)}")

for text,l in strings.items():
    b = []
    for c in text:
        b.append(0xFE if c=='\n' else 0xFD if c=='\f' else CODE[c])
    emit(l, b+[0])
for n in ['TL','T','TR','L','R','BL','B','BR']: out.append(f"CH_{n} = {CODE['BOX_'+n]}")
out.append(f"CH_SPACE = {CODE[' ']}\nCH_0 = {CODE['0']}\nCH_ARROW = {CODE['>']}")
spc = audio.build()
emit("spc", spc)
out.append(f"SPC_SIZE = {len(spc)}")
for n, i in audio.SONG_ID.items(): out.append(f"MUS_{n.upper()} = {i + 0x20}")
for n, i in audio.SFX_ID.items(): out.append(f"SFX_{n.upper()} = {i}")
Path(__file__).parent.parent.joinpath("src/data.inc").write_text("\n".join(out)+"\n")
print("textos:", len(strings), "glifos:", len(CODE))
