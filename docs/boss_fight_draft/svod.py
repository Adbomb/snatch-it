import re
s=open('../boj5/zvuk.py',encoding='utf-8').read()
def r(a,b,n=1):
    global s
    c=s.count(a); assert c==n,(c,a[:80]); s=s.replace(a,b)
r("import muzyka\n","sys.path.insert(0,'../boj5'); import muzyka\nK4=2**(-4/12); K1=2**(-1/12)   # звуки сцены — в тональность трека владельца: соль-диез минор / си мажор\nHERE_OUT=os.path.dirname(os.path.abspath(__file__))\n")
r("HERE = os.path.dirname(os.path.abspath(__file__));","HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../boj5'));")
r("os.path.join(HERE, 'snd.wav')","os.path.join(HERE_OUT, 'snd.wav')",s.count("os.path.join(HERE, 'snd.wav')"))
r("os.path.join(HERE, '_stems.npz')","os.path.join(HERE_OUT, '_stems.npz')")
r("os.path.join(HERE, 'fight_dog","os.path.join(HERE_OUT, 'fight_dog",s.count("os.path.join(HERE, 'fight_dog"))
s=re.sub(r"os\.path\.join\(HERE, 'zvuk_spisok\.json'\)","os.path.join(HERE_OUT, 'zvuk_spisok.json')",s)
# тоны
r("[36, 43, 48]","[32, 39, 44]",s.count("[36, 43, 48]")); r("[67, 72, 79]","[63, 68, 75]"); r("[67, 72]","[63, 68]"); r("[63, 70, 75]","[59, 66, 71]")
r("x = voice(D, f, A, O, gr=.22)","x = voice(D, tuple((a, b * K4) for a, b in f), A, O, gr=.22)")
r("for f, p, r, a in ((49, 0,","for f, p, r, a in ((49 / K4 * K4 * K4, 0,"); r("(65.4, 1, .23, .8), (98.4, 2, .41, .5), (131.5, .4, .17, .28), (196.6, 1.4, .29, .14)","(65.4 * K4, 1, .23, .8), (98.4 * K4, 2, .41, .5), (131.5 * K4, .4, .17, .28), (196.6 * K4, 1.4, .29, .14)")
r("((65.4, 0, 1, .21), (69.3, 1, .45, .33), (98.1, 2, .5, .27), (131, 3, .22, .19))","((65.4 * K4, 0, 1, .21), (69.3 * K4, 1, .45, .33), (98.1 * K4, 2, .5, .27), (131 * K4, 3, .22, .19))")
r("f = 65.4 * 2 ** (2.6","f = 65.4 * K4 * 2 ** (2.6")
r("clip('StingCaught_v1', .8,","clip('StingCaught_v1', .8 * K1,"); r("clip('StingCaught_v1', b=max(","clip('StingCaught_v1', K1, b=max("); r("clip('Caught_v1', 1.)","clip('Caught_v1', K1)")
r("clip('DingR_v3', .75)","clip('DingR_v3', .75 * K1)"); r("clip('DingR_v3', .5)","clip('DingR_v3', .5 * K1)"); r("[.5, .5612, .63, .749, .841, 1][i]","[.5, .5612, .63, .749, .841, 1][i] * K1")
# победные джинглы — тише и в си мажоре, как развязка трека
r("clip('BossTaDaR_v4', b=.62, lo=200, out=.2), vic, -16,","clip('BossTaDaR_v4', K1, b=.62, lo=200, out=.2), vic, -60,"); r("clip('TaDaGoldR_v1', b=.75, out=.15), fc, -14.5,","clip('TaDaGoldR_v1', K1, b=.75, out=.15), fc, -16.5,")
r("    muzyka.score(types.SimpleNamespace(**globals()))\n","")
# музыка владельца
r("    parts = dict(W=W, bed=bed, X=X, H=H, J=J, S=S, O=O, P=P);","""    TR = np.load(os.path.join(HERE_OUT, 'music.npy')).astype(float)[:M]; TR = np.pad(TR, ((0, M - len(TR)), (0, 0)))
    ta = db(lin([(0, -2.), (4.5, -1.), (6.2, 0), (r0, 0), (r0 + .08, -3), (r1 - .2, -3), (r1 + .1, 0), (h, 0), (z2 - .9, -1.5), (z2 - .03, 0), (z2, 1.), (hw, .5), (hw + .15, -2.), (st - .2, -1.5), (st, .5), (q, 1.), (i1, 0), (ih - .01, 0), (ih, 1.5), (fl, 1.5), (fl + .02, 0), (v - .01, 0), (v, 1.), (D3, 1.)]))[:, None]
    TR = TR * db(TRACK) * ta * db(-dk * .5)[:, None] * dip([t(b) for b in ('slam1', 'slam2', 'crash')], .05, 5) * dip([z2, c], .06, 9) * dip([ih], .05, 6) * dip([fl], .045, 14)
    parts = dict(W=W, bed=bed, X=X, H=H, J=J, TR=TR);""")
r("MASTER = -4.1 ","TRACK = -3.5; MASTER = -4.1 ")
open('zvuk_trek.py','w',encoding='utf-8').write(s)
s=open('zvuk_trek.py',encoding='utf-8').read()
r("TRACK = -3.5; MASTER = -4.1 ","TRACK = -1.7; MASTER = -5.5 ")
r("(z2, 1.), (hw, .5), (hw + .15, -2.), (st - .2, -1.5), (st, .5), (q, 1.)","(z2, 1.2), (hw, 1.), (hw + .15, -.3), (st - .2, 0.), (st, 1.2), (q, 1.2)")
r("(z2 - .9, -1.5), (z2 - .03, 0)","(z2 - .95, -5), (z2 - .4, -2.5), (z2 - .03, -.5)")
r("(ih, 1.5), (fl, 1.5)","(ih, .5), (ih + .3, 1.8), (fl, 1.2)")
r("(z2 + .1, -1.5), (hw, -3.5), (lo - .1, -3.5), (lo, -1), (c - .1, -1), (c, 0), (c + .3, -1), (c + .6, -2.5), (q, -1.5)","(z2 + .1, -1.5), (hw, -5.5), (lo - .1, -5.5), (lo, -2), (c - .1, -2), (c, .5), (c + .3, -2.5), (c + .6, -4.5), (q, -3)")
r("put('J', smash(.3, 20, 180, 5000, 'fin'), fc, -14.5, 'финал: акцент')","put('J', smash(.35, 16, 150, 5000, 'fin'), fc, -9.5, 'финал: акцент'); put('J', boom(.5, 120, 45, s='fin'), fc, -10.5, 'финал: низ')")
r("put('X', clip('kenney_16_land', .72, hi=1000), ih, -9.5,","put('X', smash(.35, 14, 200, 4200, 'bam'), ih, -7.5, 'УДАР комикса: хлопок'); put('X', clip('kenney_16_land', .72, hi=1000), ih, -9.5,")
open('zvuk_trek.py','w',encoding='utf-8').write(s)
